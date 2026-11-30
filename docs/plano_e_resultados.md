# Plano do experimento e resultados

Pergunta: a reclamação registrada serve para comparar a qualidade do atendimento entre distribuidoras de energia?

Janela: 2023 a 2025, porque antes de 2023 a base de reclamações não traz o município.

## Plano

| | Questão 1: o que explica a reclamação | Questão 2: perfis de distribuidora |
|---|---|---|
| Unidade | município (5.546) | distribuidora (38 com dado de ligações, das 39 com 10 municípios ou mais e mais de 1.000 reclamações) |
| Alvo ou variáveis | alvo: log das reclamações de qualidade por mil consumidores por ano | no agrupamento: log das ligações atendidas por consumidor por ano e log das reclamações de qualidade por mil ligações, em z-score |
| Explicativas ou teste externo | qualidade (log DEC, log FEC); distribuidora (categórica); perfil (log da renda mediana, alfabetização, ensino médio, internet, % urbana, log da densidade, idade mediana, log dos consumidores) | IASC, que fica fora do agrupamento e testa os grupos depois |
| Pré-processamento | log; distribuidora em colunas 0/1 | resumo por distribuidora; junção com IASC e ligações pelo CNPJ; log e z-score; canal "Outros" tratado como ausente |
| Mineração | regressão linear por blocos de variáveis; gradient boosting (400 árvores, taxa 0,05) | k-means (50 inícios, semente 42) e hierárquico de Ward, k de 2 a 6 |
| Avaliação | R² em validação cruzada de 5 partes (semente 42), por conjunto de explicativas | silhueta; concordância k-means × Ward (ARI); estabilidade (ARI médio em 100 reamostragens de 80% das empresas); Kruskal-Wallis do IASC entre os grupos |

O agrupamento não tem rótulo de "tipo de distribuidora": os grupos saem dos dados, sem corte definido antes. Antes de chegar às duas variáveis finais, outros 13 conjuntos de variáveis foram testados (canal, procedência, escalada, prazo e combinações) e descartados por silhueta baixa, instabilidade ou por produzir grupos que não diferiam na reclamação.

## Resultados da Questão 1

R² em validação cruzada de 5 partes, gerado por `scripts/04_q1_r2_validacao_cruzada.py` (arquivo `resultados/q1_r2_validacao_cruzada.csv`):

| Variáveis explicativas | Regressão linear | Gradient boosting |
|---|---|---|
| Só DEC e FEC | 16% | 24% |
| Distribuidora, DEC e FEC | 43% | 47% |
| DEC, FEC e perfil | 53% | 63% |
| Distribuidora e perfil | 69% | 74% |
| Todas | 74% | 77% |

DEC e FEC sozinhos explicam até 24% da diferença de reclamação entre municípios. A distribuidora e o perfil da população levam a explicação a 77%.

O workflow do KNIME roda a mesma Q1 com nós nativos, com duas diferenças: as cinco regressões lineares são avaliadas na própria base (R² de 16,5% só com DEC e FEC, 37,4% só com a distribuidora, 39,2% só com o perfil, 45,3% com distribuidora, DEC e FEC e 74,8% com tudo), e o gradient boosting usa todas as variáveis em validação cruzada de 5 partes (R² de 58,6%).

## Resultados da Questão 2

Validação do número de grupos (saída 1 do nó Python Script do workflow):

| k | Silhueta | k-means × Ward | Estabilidade | Menor grupo |
|---|---|---|---|---|
| 2 | 0,38 | 0,32 | 0,65 | 16 |
| 3 | 0,44 | 0,93 | 0,81 | 11 |
| 4 | 0,42 | 0,85 | 0,63 | 3 |
| 5 | 0,38 | 0,82 | 0,78 | 3 |
| 6 | 0,39 | 0,81 | 0,76 | 1 |

Escolha: k = 3. Acima de 3 aparecem grupos de 1 a 3 empresas.

Os três grupos (medianas):

| Grupo | Distribuidoras | Ligações por 100 consumidores por ano | Reclamações por mil ligações | DEC (h) | IASC |
|---|---|---|---|---|---|
| Liga pouco, registra pouco | 11 (Coelba, Cosern, CPFL Paulista, Celesc, Sulgipe e outras) | 54 | 324 | 8,5 | 65,4 |
| Registra muito | 14 (Cemig, Copel, Light, Equatorial MA, PA, PI e AL e outras) | 57 | 821 | 12,4 | 60,3 |
| Liga muito, registra pouco | 13 (Enel SP, Enel RJ, Enel CE, CEA, CEEE e outras) | 110 | 394 | 9,4 | 53,6 |

O IASC, que não entrou no agrupamento, difere entre os grupos (Kruskal-Wallis, p = 0,005; ε² = 0,24). A reclamação por consumidor é o produto das duas variáveis: ligações por consumidor (comportamento do consumidor) vezes reclamações por ligação (regra de registro da empresa). O IASC acompanha a primeira: quem liga mais está menos satisfeito.
