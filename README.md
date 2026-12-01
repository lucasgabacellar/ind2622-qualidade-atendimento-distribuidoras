# Como aferir a qualidade do atendimento das distribuidoras de energia?

Projeto final de IND2622 Ciência de Dados para Processos de Negócios (PUC-Rio, 2026.2, profa. Fernanda Baião).
Autores: Lucas Bacellar e Fernanda Thompson.

## Objetivo

A ANEEL vai usar o IASC, um índice de satisfação medido em pesquisa, no componente Xs do Fator X a partir de 2027. A reclamação registrada nas distribuidoras, o dado mais abundante, ficou de fora. O projeto testa se a reclamação serve para comparar a qualidade do atendimento entre distribuidoras, com dados públicos da ANEEL e do IBGE de 2023 a 2025:

- Questão 1: quanto da diferença de reclamação entre municípios vem da qualidade do fornecimento (DEC e FEC), da distribuidora e do perfil da população? Regressão linear por blocos e gradient boosting em 5.546 municípios.
- Questão 2: que perfis existem entre as distribuidoras na forma como a reclamação é registrada, e eles acompanham o IASC? Agrupamento k-means e Ward de 38 distribuidoras, com o IASC como teste externo.

O plano do experimento e os resultados estão em [`docs/plano_e_resultados.md`](docs/plano_e_resultados.md).

## Estrutura

```
knime/
  Etapa_2_distribuidoras.knwf       workflow do experimento (Q1 e Q2), já executado e com os dados embutidos
dados/
  entrada_municipios_v3.csv         base de municípios, entrada do KNIME
  aneel_iasc_telefonico/            IASC, ligações atendidas e chave distribuidora × CNPJ, entradas do KNIME
  00_brutos/                        Censo 2022 incluído; brutos da ANEEL a baixar (ver docs/dados.md)
scripts/
  01_converter_brutos.py            brutos da ANEEL (CSV e ZIP) para Parquet
  02_montar_painel.py               integra as bases e gera o painel município × ano
  03_entrada_municipios.py          gera dados/entrada_municipios_v3.csv
  04_q1_r2_validacao_cruzada.py     R² da Q1 em validação cruzada, por conjunto de variáveis
resultados/
  q1_r2_validacao_cruzada.csv       saída do script 04
docs/
  plano_e_resultados.md             plano do experimento e resultados
  dados.md                          fontes, links, cuidados com os dados e dicionário da base
```

## Como reproduzir o experimento no KNIME

1. Instale o KNIME Analytics Platform 5.12 ou mais novo, com a extensão KNIME Python Integration.
2. File > Import KNIME Workflow e escolha `knime/Etapa_2_distribuidoras.knwf`.
3. O workflow abre executado, com os resultados nos nós. Para rodar de novo, clique em Reset e depois em Execute All.

Os quatro CSV Reader leem os arquivos da pasta `data` do próprio workflow (Current Workflow Data Area), cópias idênticas dos arquivos em `dados/`. Não é preciso reapontar caminho. O nó Python (validação do agrupamento) usa scikit-learn, scipy e threadpoolctl no ambiente Python configurado no KNIME.

O workflow tem quatro partes: (1) leitura da base de municípios; (2) Q2, que resume por distribuidora, junta IASC e ligações, calcula as duas variáveis, padroniza e agrupa; (3) preparação da Q1, com log e distribuidora em colunas 0/1; (4) Q1, com cinco regressões lineares e o gradient boosting em validação cruzada.

A Q2 roda inteira no KNIME, sem script à parte: os resultados ficam nos nós do workflow e em [`docs/plano_e_resultados.md`](docs/plano_e_resultados.md).

## Como gerar o R² da Questão 1 em validação cruzada

O gráfico de R² por conjunto de variáveis (regressão linear e gradient boosting, validação cruzada de 5 partes) sai de um script Python. Testado com Python 3.13. Na raiz do repositório:

```
pip install -r requirements.txt
python scripts/04_q1_r2_validacao_cruzada.py dados/entrada_municipios_v3.csv resultados/q1_r2_validacao_cruzada.csv
```

## Como reproduzir o projeto a partir dos dados brutos

Baixe os brutos da ANEEL nas pastas indicadas em [`docs/dados.md`](docs/dados.md) e rode, na raiz:

```
python3 scripts/01_converter_brutos.py manif
python3 scripts/01_converter_brutos.py ouv
python3 scripts/01_converter_brutos.py cont
python scripts/02_montar_painel.py dados
python scripts/03_entrada_municipios.py dados
```

O último passo grava `dados/entrada_municipios_v3.csv`, a base que o KNIME lê. O script 01 lê os ZIPs sem descompactar em disco e por isso precisa de Linux, macOS ou WSL. A conversão das manifestações leva alguns minutos por ano.
