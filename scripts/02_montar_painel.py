"""Monta o painel município × mês (jan/2023 a jul/2026) e a tabela município × ano.

Uso (na raiz do repositório): python scripts/02_montar_painel.py dados

Entradas (relativas à pasta dados/):
  01_processados/continuidade/*.parquet        DEC, FEC, NumCon por conjunto × mês
  01_processados/manifestacoes/*.parquet       manifestações N1/N2 agregadas (ATENÇÃO: linhas duplicadas na fonte, ver nota)
  01_processados/ouvidoria_aneel_2014_2026.parquet
  00_brutos/aneel_conjuntos/indqual-municipio.csv              conjunto × município
  00_brutos/aneel_conjuntos/indicadores-continuidade-coletivos-limite.csv
  00_brutos/ibge_censo2022/censo2022_municipios.csv

Saídas em 01_processados/:
  painel_municipio_mes.parquet, painel_municipio_ano.parquet, censo2022_municipios.parquet

Nota sobre a fonte: o CSV de manifestações (versão gerada em 31/10/2026) traz cada linha
exatamente duas vezes (todas as combinações aparecem em número par; conferido com uniq -c).
Por isso todas as contagens de manifestações são divididas por 2.
"""
import duckdb, os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + "/.."
os.chdir(ROOT)
con = duckdb.connect()
P = "01_processados"; B = "00_brutos"
num = lambda c: f"TRY_CAST(REPLACE(REPLACE({c},'.',''),',','.') AS DOUBLE)"

# Tipologias de qualidade do fornecimento (códigos até 2023 e hierárquicos desde 2024)
QUAL = ("'111','112','113','114','115','1','2','110',"
        "'1020901','1020902','1020903','1020904','1020999','10209'")
FALTA = "'111','1020901','112','1020902'"   # falta de energia e interrupção frequente
DIGITAL = "'Aplicativo','Agência Virtual','Redes Sociais','E-mail','SMS','Consumidor.GOV'"

con.execute(f"""
CREATE TABLE censo AS
SELECT LPAD(CAST(cod_mun AS VARCHAR),7,'0') cod_mun, nom_mun, * EXCLUDE (cod_mun, nom_mun)
FROM read_csv('{B}/ibge_censo2022/censo2022_municipios.csv', delim=';', header=true);
COPY censo TO '{P}/censo2022_municipios.parquet' (FORMAT parquet);

CREATE TABLE cobertura AS
SELECT DISTINCT CAST(IdeConjUnidConsumidoras AS VARCHAR) id_conj, CodMunicipio cod_mun
FROM read_csv('{B}/aneel_conjuntos/indqual-municipio.csv', delim=';', all_varchar=true, encoding='latin-1');

-- O IndQual traz pares inconsistentes (ex.: Santa Luzia-MA ligada ao conjunto "Patos" da EPB/PB).
-- Mantemos só os pares em que a distribuidora dona do conjunto (CNPJ) registrou manifestações
-- naquele município entre 2023 e 2026.
CREATE TABLE pares_ok AS
  SELECT DISTINCT cj.id_conj, am.cod_mun
  FROM (SELECT id_conj, ANY_VALUE(cnpj) cnpj FROM '{P}/continuidade/*.parquet' WHERE ano >= 2023 GROUP BY 1) cj
  JOIN (SELECT DISTINCT cnpj, cod_mun FROM '{P}/manifestacoes/*.parquet' WHERE ano >= 2023) am USING (cnpj);
CREATE OR REPLACE TABLE cobertura AS SELECT * FROM cobertura SEMI JOIN pares_ok USING (id_conj, cod_mun);

-- peso w_mc: parcela da população do conjunto c (soma dos municípios que ele cobre) que mora em m
CREATE TABLE peso AS
SELECT c.id_conj, c.cod_mun, s.pop / SUM(s.pop) OVER (PARTITION BY c.id_conj) w
FROM cobertura c JOIN censo s USING (cod_mun);

CREATE TABLE cont AS
SELECT id_conj, ANY_VALUE(agente) agente, ano, periodo mes,
       MAX(CASE WHEN indicador='DEC' THEN valor END) dec,
       MAX(CASE WHEN indicador='FEC' THEN valor END) fec,
       MAX(CASE WHEN indicador='NumCon' THEN valor END) numcon
FROM '{P}/continuidade/*.parquet'
WHERE indicador IN ('DEC','FEC','NumCon') AND ano >= 2014 AND periodo BETWEEN 1 AND 12
GROUP BY id_conj, ano, periodo;

CREATE TABLE limite AS
SELECT CAST(IdeConjUndConsumidoras AS VARCHAR) id_conj, CAST(AnoLimiteQualidade AS INT) ano,
       MAX(CASE WHEN SigIndicador='DEC' THEN {num('VlrLimite')} END) lim_dec,
       MAX(CASE WHEN SigIndicador='FEC' THEN {num('VlrLimite')} END) lim_fec
FROM read_csv('{B}/aneel_conjuntos/indicadores-continuidade-coletivos-limite.csv', delim=';', all_varchar=true)
GROUP BY 1,2;

-- DEC/FEC mensal do município: média dos conjuntos ponderada por NumCon_c * w_mc
CREATE TABLE cont_mun AS
SELECT p.cod_mun, k.ano, k.mes,
       SUM(k.dec*k.numcon*p.w)/NULLIF(SUM(k.numcon*p.w),0) dec_mun,
       SUM(k.fec*k.numcon*p.w)/NULLIF(SUM(k.numcon*p.w),0) fec_mun,
       SUM(k.numcon*p.w) cons,
       COUNT(*) n_conj,
       ARG_MAX(k.agente, k.numcon*p.w) agente_princ
FROM cont k JOIN peso p USING (id_conj)
WHERE k.dec IS NOT NULL AND k.numcon > 0
GROUP BY 1,2,3;

-- limite anual do município, mesma ponderação (usa NumCon médio do ano)
CREATE TABLE lim_mun AS
SELECT p.cod_mun, l.ano,
       SUM(l.lim_dec*n.nc*p.w)/NULLIF(SUM(n.nc*p.w),0) lim_dec_mun,
       SUM(l.lim_fec*n.nc*p.w)/NULLIF(SUM(n.nc*p.w),0) lim_fec_mun
FROM limite l JOIN peso p USING (id_conj)
JOIN (SELECT id_conj, ano, AVG(numcon) nc FROM cont GROUP BY 1,2) n USING (id_conj, ano)
GROUP BY 1,2;

CREATE TABLE manif AS
SELECT cod_mun, ano, mes,
  SUM(CASE WHEN cod_tipo IN ({QUAL}) AND nivel='Nível 1' THEN recebidas END)/2 rec_qual_n1,
  SUM(CASE WHEN cod_tipo IN ({QUAL}) AND nivel='Nível 2' THEN recebidas END)/2 rec_qual_n2,
  SUM(CASE WHEN cod_tipo IN ({QUAL}) THEN procedentes END)/2 proc_qual,
  SUM(CASE WHEN cod_tipo IN ({QUAL}) THEN improcedentes END)/2 improc_qual,
  SUM(CASE WHEN cod_tipo IN ({FALTA}) THEN recebidas END)/2 rec_falta,
  SUM(CASE WHEN cod_tipo IN ({QUAL}) AND forma_contato IN ({DIGITAL}) THEN recebidas END)/2 rec_qual_digital,
  SUM(CASE WHEN cod_tipo IN ({QUAL}) AND forma_contato = 'Telefônico' THEN recebidas END)/2 rec_qual_tel,
  SUM(CASE WHEN cod_tipo IN ({QUAL}) AND forma_contato = 'Presencial' THEN recebidas END)/2 rec_qual_presencial,
  SUM(CASE WHEN cod_tipo IN ({QUAL}) THEN prazo_x_proc END)/2 prazo_x_proc_qual,
  SUM(CASE WHEN dsc_tipo ILIKE 'Reclama%' OR cod_tipo LIKE '102%' THEN recebidas END)/2 rec_total_reclam,
  SUM(recebidas)/2 manif_total
FROM '{P}/manifestacoes/*.parquet'
WHERE ano >= 2023 AND length(cod_mun)=7
GROUP BY 1,2,3;

CREATE TABLE ouv AS
SELECT cod_mun, year(dt) ano, month(dt) mes,
  SUM(CASE WHEN categoria='Reclamações' AND subcategoria='Qualidade do Fornecimento' THEN qtd END) ouv_qual,
  SUM(CASE WHEN categoria='Reclamações' AND subcategoria='Qualidade do Fornecimento' AND decisao='Procedente' THEN qtd END) ouv_qual_proc,
  SUM(CASE WHEN categoria='Reclamações' THEN qtd END) ouv_reclam_total,
  SUM(qtd) ouv_total
FROM '{P}/ouvidoria_aneel_2014_2026.parquet'
GROUP BY 1,2,3;

CREATE TABLE painel AS
SELECT c.cod_mun, s.nom_mun, substr(c.cod_mun,1,2) cod_uf, c.ano, c.mes, c.agente_princ, c.n_conj,
       c.cons, c.dec_mun, c.fec_mun,
       COALESCE(m.rec_qual_n1,0) rec_qual_n1, COALESCE(m.rec_qual_n2,0) rec_qual_n2,
       COALESCE(m.proc_qual,0) proc_qual, COALESCE(m.improc_qual,0) improc_qual,
       COALESCE(m.rec_falta,0) rec_falta, COALESCE(m.rec_qual_digital,0) rec_qual_digital,
       COALESCE(m.rec_qual_tel,0) rec_qual_tel, COALESCE(m.rec_qual_presencial,0) rec_qual_presencial,
       m.prazo_x_proc_qual, COALESCE(m.rec_total_reclam,0) rec_total_reclam, COALESCE(m.manif_total,0) manif_total,
       (m.cod_mun IS NOT NULL) tem_manif,
       COALESCE(o.ouv_qual,0) ouv_qual, COALESCE(o.ouv_qual_proc,0) ouv_qual_proc,
       COALESCE(o.ouv_reclam_total,0) ouv_reclam_total, COALESCE(o.ouv_total,0) ouv_total
FROM cont_mun c JOIN censo s USING (cod_mun)
LEFT JOIN manif m USING (cod_mun, ano, mes)
LEFT JOIN ouv o USING (cod_mun, ano, mes)
WHERE c.ano >= 2014;
""")
con.execute(f"COPY (SELECT * FROM painel WHERE (ano > 2022) AND (ano < 2026 OR mes <= 7)) TO '{P}/painel_municipio_mes.parquet' (FORMAT parquet)")

# tabela anual (anos completos): soma DEC/FEC mensais = indicador anual aproximado
con.execute(f"""
COPY (
SELECT p.cod_mun, ANY_VALUE(p.nom_mun) nom_mun, ANY_VALUE(p.cod_uf) cod_uf, p.ano,
       ARG_MAX(p.agente_princ, p.cons) agente_princ, AVG(p.cons) cons,
       SUM(p.dec_mun) dec_ano, SUM(p.fec_mun) fec_ano, COUNT(*) n_meses,
       l.lim_dec_mun, l.lim_fec_mun,
       SUM(p.dec_mun)/NULLIF(l.lim_dec_mun,0) dec_rel, SUM(p.fec_mun)/NULLIF(l.lim_fec_mun,0) fec_rel,
       SUM(rec_qual_n1) rec_qual_n1, SUM(rec_qual_n2) rec_qual_n2, SUM(proc_qual) proc_qual,
       SUM(improc_qual) improc_qual, SUM(rec_falta) rec_falta,
       SUM(rec_qual_digital) rec_qual_digital, SUM(rec_qual_tel) rec_qual_tel, SUM(rec_qual_presencial) rec_qual_presencial,
       SUM(prazo_x_proc_qual) prazo_x_proc_qual, SUM(rec_total_reclam) rec_total_reclam, SUM(manif_total) manif_total,
       BOOL_OR(tem_manif) tem_manif,
       SUM(ouv_qual) ouv_qual, SUM(ouv_qual_proc) ouv_qual_proc, SUM(ouv_reclam_total) ouv_reclam_total, SUM(ouv_total) ouv_total
FROM painel p LEFT JOIN lim_mun l USING (cod_mun, ano)
WHERE p.ano <= 2025
GROUP BY p.cod_mun, p.ano, l.lim_dec_mun, l.lim_fec_mun
HAVING COUNT(*) = 12
) TO '{P}/painel_municipio_ano.parquet' (FORMAT parquet)""")

for t in ["painel_municipio_mes", "painel_municipio_ano"]:
    print(t, con.execute(f"select count(*), count(distinct cod_mun), min(ano), max(ano) from '{P}/{t}.parquet'").fetchall())
print("cobertura: municípios do censo sem conjunto:",
      con.execute("select count(*) from censo where cod_mun not in (select cod_mun from peso)").fetchall())
print("conjuntos da continuidade (2024) sem município:",
      con.execute("select count(distinct id_conj) from cont where ano=2024 and id_conj not in (select id_conj from peso)").fetchall())
