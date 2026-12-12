"""Segmentação dos assinantes pelo K-Means (frente C da entrega final).

Os segmentos saem só do comportamento: quanto treina, onde treina e há quanto tempo assina. Ficam fora
a saída (rótulo), o valor, o plano e a renovação (gatilho de quando agir) e a demografia (descreve os
grupos depois). Quem não treinou no trimestre forma um segmento à parte, antes do K-Means, porque para
ele as variáveis de treino não existem (docs/exploracao.md, seção 2).

As escolhas de variáveis e transformações vêm da frente B (docs/exploracao.md, seção 4) e estão no
decisoes.md.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

SEMENTE = 42
K = 4
VARIAVEIS = {"raiz_treinos_mes": "treinos por mês (raiz)", "pct_ar_livre": "% ao ar livre",
             "log_meses_casa": "meses de casa (log)"}
SEM_TREINO = "Sem treino no trimestre"
# ordem fixa dos segmentos em tabelas e gráficos (do mais ativo ao parado)
ORDEM = ["Rua · constante", "Vídeo · constante", "Chegando", "Rua · quase parou", SEM_TREINO]


def variaveis(b: pd.DataFrame) -> pd.DataFrame:
    """Variáveis do K-Means, só para quem treinou no trimestre (sem padronizar)."""
    t = b[b["treinou_no_periodo"] == 1]
    return pd.DataFrame({"raiz_treinos_mes": np.sqrt(t["treinos_mes"]), "pct_ar_livre": t["pct_ar_livre"],
                         "log_meses_casa": np.log1p(t["meses_casa"].clip(lower=0))}, index=t.index)


def avaliar_k(Z, ks, semente=SEMENTE, amostra=6000, n_estab=10):
    """Por k: inércia, silhueta (amostra) e estabilidade (ARI entre o ajuste completo e ajustes em
    subamostras de 80%, comparados em todos os assinantes)."""
    rng = np.random.default_rng(semente)
    linhas = []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=10, random_state=semente).fit(Z)
        idx = rng.choice(len(Z), size=min(amostra, len(Z)), replace=False)
        aris = []
        for s in range(n_estab):
            sub = rng.choice(len(Z), size=int(0.8 * len(Z)), replace=False)
            outro = KMeans(n_clusters=k, n_init=5, random_state=semente + 1 + s).fit(Z[sub])
            aris.append(adjusted_rand_score(km.labels_, outro.predict(Z)))
        linhas.append({"k": k, "inercia": round(km.inertia_), "silhueta": round(silhouette_score(Z[idx], km.labels_[idx]), 3),
                       "estabilidade_ari": round(float(np.mean(aris)), 3), "ari_min": round(float(np.min(aris)), 3)})
    return pd.DataFrame(linhas)


def nome_do_grupo(treinos_mes, pct_ar_livre, meses_casa):
    """Nome pelo perfil mediano do grupo, não pelo número do cluster (que muda com a semente).

    "quase parou": mediana abaixo de 3 treinos/mês; "Chegando": mediana abaixo de 6 meses de casa (o
    grupo mistura rua e vídeo, por isso não leva o ambiente); os demais, pelo ambiente, com "constante"
    = treina com regularidade."""
    amb = "Rua" if pct_ar_livre >= 0.5 else "Vídeo"
    if treinos_mes < 3:
        return f"{amb} · quase parou"
    if meses_casa < 6:
        return "Chegando"
    return f"{amb} · constante"


def ajustar(b: pd.DataFrame, k=K, semente=SEMENTE):
    """Ajusta o K-Means em quem treinou. Devolve (segmento de cada assinante, escala, modelo, nomes)."""
    v = variaveis(b)
    escala = StandardScaler().fit(v)
    km = KMeans(n_clusters=k, n_init=10, random_state=semente).fit(escala.transform(v))
    perfil = b.loc[v.index, ["treinos_mes", "pct_ar_livre", "meses_casa"]].assign(c=km.labels_).groupby("c").median()
    nomes = {c: nome_do_grupo(r.treinos_mes, r.pct_ar_livre, r.meses_casa) for c, r in perfil.iterrows()}
    assert len(set(nomes.values())) == k, f"nomes repetidos: {nomes}"
    seg = pd.Series(SEM_TREINO, index=b.index, name="segmento")
    seg.loc[v.index] = pd.Series(km.labels_, index=v.index).map(nomes)
    return seg, escala, km, nomes


def aplicar(b: pd.DataFrame, escala, km, nomes) -> pd.Series:
    """Aplica um modelo já ajustado a outra base (ex.: a de 31/07), sem reajustar."""
    v = variaveis(b)
    seg = pd.Series(SEM_TREINO, index=b.index, name="segmento")
    seg.loc[v.index] = pd.Series(km.predict(escala.transform(v)), index=v.index).map(nomes)
    return seg
