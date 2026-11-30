# Dados

Todas as bases são públicas. As do KNIME estão no repositório; os brutos da ANEEL ficam fora porque vários arquivos passam de 100 MB, e os links estão abaixo.

## O que está no repositório

| Arquivo | Origem | Uso |
|---|---|---|
| `dados/entrada_municipios_v3.csv` | gerado por `scripts/03_entrada_municipios.py` | base da Q1 e ponto de partida da Q2 |
| `dados/aneel_iasc_telefonico/iasc.csv` | ANEEL, arquivo `indice-aneel-satisfacao-consumidor.csv` | IASC por distribuidora e ano (teste externo da Q2) |
| `dados/aneel_iasc_telefonico/tel.csv` | ANEEL, arquivo `indicador-atendimento-telefonico.csv` | ligações atendidas por distribuidora e mês (Q2) |
| `dados/aneel_iasc_telefonico/distribuidora_cnpj.csv` | montado à mão | chave entre a sigla da distribuidora e o CNPJ |
| `dados/00_brutos/ibge_censo2022/censo2022_municipios.csv` | IBGE, Censo 2022 pela API do SIDRA | 13 indicadores por município |

Os separadores são `;` e o decimal é `.` nos arquivos gerados. Os CSV da ANEEL vêm como foram baixados (decimal com vírgula).

## Brutos da ANEEL (baixar para refazer do zero)

Portal de Dados Abertos da ANEEL. Salve cada arquivo na pasta indicada, com o nome original.

| Base | Página | Arquivos | Pasta |
|---|---|---|---|
| Manifestações no 1º e 2º nível da distribuidora | https://dadosabertos.aneel.gov.br/dataset/manifestacoes-no-1o-e-2o-niveis-da-distribuidora | `manifestacoes-1-2-niveis-distribuidora-*.zip` (2010-2022 a 2026) | `dados/00_brutos/aneel_manifestacoes_distribuidoras/` |
| Ouvidoria Setorial ANEEL | https://dadosabertos.aneel.gov.br/dataset/ouvidoria-setorial-aneel | `ouvidoria-aneel-2014.csv` a `ouvidoria-aneel-2026.csv` | `dados/00_brutos/aneel_ouvidoria/` |
| Indicadores coletivos de continuidade (DEC e FEC) | https://dadosabertos.aneel.gov.br/dataset/indicadores-coletivos-de-continuidade-dec-e-fec | `indicadores-continuidade-coletivos-2010-2019.zip`, `indicadores-continuidade-coletivos-2020-2029.zip` | `dados/00_brutos/aneel_continuidade/` |
| Limites de DEC e FEC | mesma página | `indicadores-continuidade-coletivos-limite.csv` | `dados/00_brutos/aneel_conjuntos/` |
| IndQual Município | https://dadosabertos.aneel.gov.br/dataset/indqual-municipio | `indqual-municipio.csv` | `dados/00_brutos/aneel_conjuntos/` |
| IASC | https://dadosabertos.aneel.gov.br/dataset/indice-aneel-de-satisfacao-do-consumidor-iasc | `indice-aneel-satisfacao-consumidor.csv` | já incluído como `iasc.csv` |
| Atendimento telefônico | https://dadosabertos.aneel.gov.br/dataset/indicadores-de-qualidade-do-atendimento-telefonico | `indicador-atendimento-telefonico.csv` | já incluído como `tel.csv` |

Versões usadas: manifestações, Ouvidoria, continuidade e IndQual acessadas em outubro de 2026 (o CSV de manifestações é a versão gerada pela ANEEL em 31/10/2026); IASC e atendimento telefônico em 09/11/2026. A ANEEL regera os arquivos, então um download novo pode ter meses a mais.

## Cuidados com as fontes

1. O CSV de manifestações gerado pela ANEEL em 31/10/2026 traz cada linha duas vezes. O script 02 divide as contagens por 2.
2. Antes de 2023 a base de manifestações não tem o código do município. Por isso a janela é 2023 a 2025.
3. O IndQual Município tem pares conjunto × município errados. O painel só mantém os pares em que a distribuidora dona do conjunto registrou manifestações no município (19,1 mil pares; 143 descartados).
4. O DEC é medido por conjunto elétrico. O município recebe a média dos conjuntos que o atendem, ponderada pela parte da população do conjunto que mora nele (Censo 2022).
5. Os códigos de tipologia mudaram em 2024. Qualidade do fornecimento é 111 a 115 até 2023 e 1020901 a 1020999 desde 2024.
6. Cerca de 18% das reclamações de qualidade vêm com forma de contato "Outros", que é registro sem canal. As partes por canal usam só as reclamações com canal informado.

## Dicionário da base de entrada (`entrada_municipios_v3.csv`)

Uma linha por município, média ou soma de 2023 a 2025. Ficam só os 5.546 municípios com os três anos e com consumidores, DEC, FEC e reclamações positivos.

| Coluna | Descrição |
|---|---|
| `cod_mun`, `nom_mun`, `cod_uf`, `regiao` | município (código IBGE), UF e região |
| `distribuidora` | distribuidora principal do município (a mais frequente de 2023 a 2025) |
| `consumidores` | unidades consumidoras, média anual |
| `dec_h`, `fec` | DEC (horas) e FEC (vezes) por ano |
| `limite_dec`, `dec_limite` | limite regulatório de DEC e a razão apurado ÷ limite |
| `reclamacoes` | reclamações de qualidade no 1º nível, soma dos três anos |
| `reclamacoes_mil` | reclamações de qualidade por mil consumidores por ano (alvo da Q1, em log) |
| `reclamacoes_n2`, `ouvidoria` | reclamações de qualidade no 2º nível e na Ouvidoria da ANEEL |
| `rec_digital`, `rec_telefone`, `rec_presencial` | reclamações de qualidade por canal |
| `procedentes`, `improcedentes` | reclamações julgadas procedentes ou não |
| `pop`, `densidade`, `pop_urbana_pct` | população, habitantes por km² e % urbana (Censo 2022) |
| `idade_mediana`, `indice_envelhec` | idade mediana e índice de envelhecimento |
| `alfab_15mais`, `anos_estudo_25mais`, `pct_18mais_medio_compl`, `pct_18mais_sem_instr` | escolaridade |
| `pct_dom_internet` | % de domicílios com internet |
| `renda_pc_media`, `renda_pc_mediana` | renda domiciliar per capita (R$) |
| `dom_ocupados` | domicílios ocupados |
