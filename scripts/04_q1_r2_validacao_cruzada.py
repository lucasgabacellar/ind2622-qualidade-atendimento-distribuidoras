# Questão 1: R² em validação cruzada de 5 partes, por conjunto de variáveis explicativas,
# na regressão linear e no gradient boosting (400 árvores, taxa 0,05).
# Uso (na raiz do repositório):
#   python scripts/04_q1_r2_validacao_cruzada.py dados/entrada_municipios_v3.csv resultados/q1_r2_validacao_cruzada.csv
import sys
import numpy as np, pandas as pd
from threadpoolctl import threadpool_limits
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

threadpool_limits(1)   # com muitas threads o scikit-learn trava em algumas máquinas Windows
D = pd.read_csv(sys.argv[1], sep=";")
D = D[(D.reclamacoes_mil > 0) & (D.dec_h > 0) & (D.fec > 0)].reset_index(drop=True)
y = np.log(D.reclamacoes_mil)
D["log_dec"], D["log_fec"] = np.log(D.dec_h), np.log(D.fec)
D["log_renda"], D["log_dens"], D["log_cons"] = np.log(D.renda_pc_mediana), np.log(D.densidade), np.log(D.consumidores)
D["dist_cod"] = D.distribuidora.astype("category").cat.codes

QUAL = ["log_dec", "log_fec"]
PERFIL = ["log_renda", "alfab_15mais", "pct_18mais_medio_compl", "pct_dom_internet",
          "pop_urbana_pct", "log_dens", "idade_mediana", "log_cons"]
CONJ = {"Só DEC e FEC": QUAL, "Distribuidora e DEC e FEC": QUAL + ["distribuidora"],
        "DEC e FEC e perfil": QUAL + PERFIL, "Distribuidora e perfil": ["distribuidora"] + PERFIL,
        "Todas as variáveis": QUAL + ["distribuidora"] + PERFIL}
cv = KFold(5, shuffle=True, random_state=42)

linhas = []
for nome, cols in CONJ.items():
    cat = [c for c in cols if c == "distribuidora"]
    lin = make_pipeline(ColumnTransformer([("d", OneHotEncoder(handle_unknown="ignore"), cat)], remainder="passthrough"),
                        LinearRegression())
    gcols = [("dist_cod" if c == "distribuidora" else c) for c in cols]
    gb = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, random_state=42,
                                       categorical_features=[c == "dist_cod" for c in gcols])
    linhas.append({"variaveis": nome,
                   "r2_linear": cross_val_score(lin, D[cols], y, cv=cv, scoring="r2").mean(),
                   "r2_gradient_boosting": cross_val_score(gb, D[gcols], y, cv=cv, scoring="r2").mean()})
R = pd.DataFrame(linhas)
R.to_csv(sys.argv[2], index=False)
print(R.round(3).to_string(index=False))
