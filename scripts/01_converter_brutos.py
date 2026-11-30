"""Converte as bases brutas da ANEEL (CSV/ZIP) em Parquet tipado em 01_processados/.
Uso (na raiz do repositório): python3 scripts/01_converter_brutos.py manif|ouv|cont
Lê os ZIPs em streaming (unzip -p), sem descompactar em disco; por isso precisa de Linux, macOS ou WSL (mkfifo)."""
import duckdb, subprocess, sys, os, glob
os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/../dados")
con = duckdb.connect(); con.execute("SET memory_limit='1500MB'; SET threads=2; SET preserve_insertion_order=false")
num = lambda c: f"TRY_CAST(REPLACE(REPLACE({c},'.',''),',','.') AS DOUBLE)"

def stream(zipf):
    fifo = "/tmp/_fifo.csv"
    if os.path.exists(fifo): os.remove(fifo)
    os.mkfifo(fifo)
    p = subprocess.Popen(f'unzip -p "{zipf}" > {fifo}', shell=True)
    return fifo, p

what = sys.argv[1]
if what == "manif":
    # agrega para município × mês × distribuidora × nível × forma de contato × tipologia
    for z in sorted(glob.glob("00_brutos/aneel_manifestacoes_distribuidoras/*.zip")):
        out = "01_processados/manifestacoes/" + os.path.basename(z).replace(".zip", ".parquet")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out) and os.path.getsize(out) > 0: continue
        f, p = stream(z)
        con.execute(f"""COPY (
          SELECT CAST(AnoCompetencia AS INT) ano, CAST(MesCompetencia AS INT) mes,
                 TRIM(SigAgente) agente, NumCPFCNPJ cnpj, NULLIF(CodMunicipio,'') cod_mun, SigUF uf, SigRegiao regiao,
                 NomCanalManifestacao nivel, DscFormaContato forma_contato,
                 CodTipoManifestacao cod_tipo, DscManifestacao dsc_tipo,
                 SUM(TRY_CAST(QtdManifestacoesRecebidas AS BIGINT)) recebidas,
                 SUM(TRY_CAST(QtdManifestacoesProcedentes AS BIGINT)) procedentes,
                 SUM(TRY_CAST(QtdManifestacoesImprocedentes AS BIGINT)) improcedentes,
                 SUM({num('NumPrazoMedioSolucao')} * TRY_CAST(QtdManifestacoesProcedentes AS BIGINT)) prazo_x_proc,
                 COUNT(*) n_linhas
          FROM read_csv('{f}', delim=';', quote='"', header=true, all_varchar=true)
          GROUP BY ALL) TO '{out}' (FORMAT parquet, COMPRESSION zstd)""")
        p.wait(); print("ok", out, flush=True)
elif what == "ouv":
    out = "01_processados/ouvidoria_aneel_2014_2026.parquet"
    con.execute(f"""COPY (
      SELECT TRIM(SigAgente) agente, NumCPFCNPJAgente cnpj, SigUF uf, CodigoMunicipio cod_mun, NomMunicipio nom_mun,
             NomCategoria categoria, NomSubCategoria subcategoria, NomTipologia tipologia,
             NomDecisao decisao, DscSituacao situacao, TRY_CAST(DtCriacao AS DATE) dt,
             CAST(NumQtdReclamacoesDia AS INT) qtd
      FROM read_csv('00_brutos/aneel_ouvidoria/*.csv', delim=';', quote='"', header=true, all_varchar=true, union_by_name=true)
    ) TO '{out}' (FORMAT parquet, COMPRESSION zstd)""")
    print(con.execute(f"select count(*), sum(qtd), min(dt), max(dt) from '{out}'").fetchall())
elif what == "cont":
    for z in sorted(glob.glob("00_brutos/aneel_continuidade/*.zip")):
        out = "01_processados/continuidade/" + os.path.basename(z).replace(".zip", ".parquet")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out) and os.path.getsize(out) > 0: continue
        f, p = stream(z)
        con.execute(f"""COPY (
          SELECT TRIM(SigAgente) agente, NumCNPJ cnpj, IdeConjUndConsumidoras id_conj, DscConjUndConsumidoras nom_conj,
                 TRIM(SigIndicador) indicador, CAST(AnoIndice AS INT) ano, CAST(NumPeriodoIndice AS INT) periodo,
                 {num('VlrIndiceEnviado')} valor
          FROM read_csv('{f}', delim=';', quote='"', header=true, all_varchar=true)
        ) TO '{out}' (FORMAT parquet, COMPRESSION zstd)""")
        p.wait(); print("ok", out, flush=True)
