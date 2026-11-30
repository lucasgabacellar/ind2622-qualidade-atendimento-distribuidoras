"""Base de entrada do KNIME: uma linha por município, média de 2023 a 2025.

Entrada: o painel município × ano do projeto (já integrado pelo script 02 do projeto, que rateia o DEC
do conjunto para o município) e o Censo 2022.
Saída:   dados/entrada_municipios_v3.csv  (separador ';', decimal '.')

Uso (na raiz do repositório): python scripts/03_entrada_municipios.py dados
"""
import sys, os
import pandas as pd

PROJ = sys.argv[1]
AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

ano = pd.read_parquet(os.path.join(PROJ, "01_processados", "painel_municipio_ano.parquet"))
censo = pd.read_csv(os.path.join(PROJ, "00_brutos", "ibge_censo2022", "censo2022_municipios.csv"), sep=";")
censo["cod_mun"] = censo.cod_mun.astype(str).str.zfill(7)

A = ano[ano.ano.between(2023, 2025)]
X = A.groupby("cod_mun").agg(
    nom_mun=("nom_mun", "first"), cod_uf=("cod_uf", "first"),
    distribuidora=("agente_princ", lambda s: s.mode().iat[0]), anos=("ano", "nunique"),
    consumidores=("cons", "mean"), dec_h=("dec_ano", "mean"), fec=("fec_ano", "mean"),
    limite_dec=("lim_dec_mun", "mean"), reclamacoes=("rec_qual_n1", "sum"),
    ouvidoria=("ouv_qual", "sum"),                 # reclamações de qualidade que chegaram à Ouvidoria da ANEEL
    reclamacoes_n2=("rec_qual_n2", "sum"),         # 2º nível (ouvidoria da própria distribuidora)
    rec_digital=("rec_qual_digital", "sum"), rec_telefone=("rec_qual_tel", "sum"),
    rec_presencial=("rec_qual_presencial", "sum"),
    procedentes=("proc_qual", "sum"), improcedentes=("improc_qual", "sum")).reset_index()

# fica só quem tem os três anos e dado positivo (o log exige)
X = X[(X.anos == 3) & (X.consumidores > 0) & (X.dec_h > 0) & (X.fec > 0) & (X.reclamacoes > 0)].drop(columns="anos")
X["reclamacoes_mil"] = 1000 * X.reclamacoes / X.consumidores / 3   # reclamações de qualidade por mil consumidores por ano
X["dec_limite"] = X.dec_h / X.limite_dec
X["regiao"] = X.cod_uf.str[0].map({"1": "N", "2": "NE", "3": "SE", "4": "S", "5": "CO"})

X = X.merge(censo.drop(columns="nom_mun"), on="cod_mun", how="left")
assert X.cod_mun.is_unique and X.renda_pc_mediana.notna().all()
os.makedirs(os.path.join(AQUI, "dados"), exist_ok=True)
X.to_csv(os.path.join(AQUI, "dados", "entrada_municipios_v3.csv"), sep=";", index=False)
print(f"{len(X)} municípios, {X.distribuidora.nunique()} distribuidoras, {X.consumidores.sum()/1e6:.1f} mi consumidores")
print(f"acima do limite de DEC: {(X.dec_limite > 1).mean():.1%}")
