r"""Gera e executa notebooks/segmentacao.ipynb: os segmentos do K-Means na base de 30/09/2026 (frente C).

Os segmentos saem só do comportamento, sem a saída, o valor ou o plano. A leitura de saída e de valor de
cada segmento é da frente D. O K-Means da semana 5 (src/build_kmeans.py) fica até a frente E reescrever o
relatório, que ainda lê os números dele.

Rodar a partir da raiz do repositório: .venv/bin/python src/build_segmentacao.py
(Windows: .venv\Scripts\python src\build_segmentacao.py). Saídas: notebooks/segmentacao.ipynb executado,
dados/processados/segmentos_30set.parquet, gráficos em saidas/graficos_segmentacao/ e os números em
saidas/graficos_segmentacao/segmentacao.json.
"""
import os

import nbformat as nbf
from nbclient import NotebookClient

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Vitaliza · Segmentos dos assinantes (K-Means, entrega final)

**Pergunta:** em que grupos de comportamento os 14.753 assinantes de 30/09/2026 se dividem?

**Como:** K-Means sobre três variáveis de comportamento, escolhidas e transformadas na exploração
(`docs/exploracao.md`, seção 4). Código em `src/vitaliza/segmentacao.py`.

**O que fica fora, e por quê:**
- **a saída e o valor**: os grupos se formam sem saber quem saiu nem quanto paga. A leitura de saída de
  cada grupo vem depois, na frente D;
- **o plano e a renovação**: dizem *quando* agir, não *quem* é a pessoa. Voltam como gatilho na frente D;
- **a demografia, a aquisição e o objetivo**: descrevem os grupos depois de formados.

**Quem não treinou no trimestre (737)** forma um segmento à parte, antes do K-Means: para ele, as
variáveis de treino não existem.

Seções: 1 · as variáveis · 2 · a escolha do k · 3 · os segmentos · 4 · conferências (plano, calendário)
· 5 · o que vai para a frente D.
""")

code("""
import json, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
sys.path.insert(0, str(Path.cwd().parent / "src"))
import numpy as np, pandas as pd
import matplotlib, matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from vitaliza.base import load_eventos, load_assinaturas, spells
from vitaliza.features import load_all
from vitaliza.base_descritiva import base_descritiva
from vitaliza.segmentacao import VARIAVEIS, K, ORDEM, SEM_TREINO, variaveis, avaliar_k, ajustar, aplicar
from vitaliza.config import SAIDAS, RAIZ
G = SAIDAS / "graficos_segmentacao"; G.mkdir(parents=True, exist_ok=True)
N = {}  # números citados no texto e no docs/segmentacao.md

TXT, TXT2, GRADE, EIXO = "#191919", "#666666", "#e6e6e6", "#bdbdbd"
S1, S2, CTX = "#257de0", "#f47230", "#b5b5b5"
# uma cor por segmento, na ordem fixa da paleta de referência; quem não treinou em cinza (contexto)
COR = dict(zip(ORDEM, ["#257de0", "#f47230", "#00b894", "#ee7fac"][:len(ORDEM) - 1] + [CTX]))
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 9, "text.color": TXT,
    "axes.edgecolor": EIXO, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRADE,
    "grid.linewidth": .6, "axes.axisbelow": True, "figure.dpi": 110, "svg.fonttype": "none"})
br = lambda v, d=1: f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")

def salvar(fig, arq):
    fig.savefig(G / f"{arq}.svg", bbox_inches="tight"); fig.savefig(G / f"{arq}.png", bbox_inches="tight", dpi=160)
    plt.show()
""")

md("## 1 · As variáveis")
code("""
b = pd.read_parquet(RAIZ / "dados" / "processados" / "base_30set.parquet").set_index("user_id")
assert len(b) == 14753 and not {"y", "valor_mes"} & set(b.columns)
v = variaveis(b)
print(f"assinantes em 30/09: {len(b):,}")
print(f"  sem treino no trimestre (segmento à parte): {len(b) - len(v):,}")
print(f"  entram no K-Means: {len(v):,}")
N.update(assinantes=len(b), sem_treino=len(b) - len(v), no_kmeans=len(v))
Z = StandardScaler().fit_transform(v)
v.rename(columns=VARIAVEIS).describe().round(2)
""")
md("""
| Variável | Transformação | Por quê (frente B) |
| --- | --- | --- |
| Treinos por mês (jul–set, todas as origens) | raiz quadrada | deixa a distribuição simétrica (assimetria 1,02 → −0,08) |
| % dos treinos ao ar livre | nenhuma | já vai de 0 a 1, com dois picos (vídeo e rua) |
| Meses de casa | log(1 + x) | tira a cauda de quem assina há anos (2,13 → −0,13) |

As três são padronizadas (média 0, desvio 1) antes do K-Means, para nenhuma pesar mais pela unidade.
""")

md("""
## 2 · A escolha do k

Três lentes, para k de 2 a 8:
- **inércia**: quanto os grupos ficam compactos; sempre cai com k, o que importa é onde a queda perde força;
- **silhueta**: quanto cada assinante está mais perto do próprio grupo do que do vizinho (de −1 a 1);
- **estabilidade**: se o K-Means encontra os mesmos grupos em subamostras de 80% (ARI, de 0 a 1).
""")
code("""
av = avaliar_k(Z, range(2, 9))
av["queda_inercia_pct"] = (100 * av.inercia.pct_change()).round(1)
av.to_csv(G / "avaliacao_k.csv", index=False)
fig, ax = plt.subplots(1, 3, figsize=(11, 2.9))
for a_, col, tit in [(ax[0], "inercia", "Inércia: o ganho perde força a partir de 4"),
                     (ax[1], "silhueta", "Silhueta: perto de 0,33 em todos os k"),
                     (ax[2], "estabilidade_ari", "Estabilidade: alta de 3 a 5, oscila depois")]:
    a_.plot(av.k, av[col], color=S1, marker="o", ms=5, lw=2)
    a_.plot(K, av.set_index("k").loc[K, col], marker="o", ms=10, mfc="none", mec=TXT, mew=1.4)
    a_.set_title(tit); a_.set_xlabel("k"); a_.set_xticks(av.k); a_.grid(axis="x", visible=False)
ax[1].set_ylim(0, .5); ax[2].set_ylim(0, 1.05)
ax[2].fill_between(av.k, av.ari_min, av.estabilidade_ari, color=S1, alpha=.15, lw=0)
ax[0].annotate("k escolhido", (K, av.set_index("k").loc[K, "inercia"]), xytext=(10, 8), textcoords="offset points", fontsize=8)
fig.tight_layout(); salvar(fig, "01_escolha_k")
N["avaliacao_k"] = av.to_dict("records")
av
""")
md("""
**Leitura.** As três lentes, em ordem:

1. **Estabilidade define a faixa possível: k de 3 a 5.** Nessa faixa, até a pior subamostra repete os
   grupos (ARI acima de 0,96). Com k = 2, ou com 6 ou mais, há amostras em que o K-Means divide a base de
   outro jeito (a faixa clara mostra o pior caso).
2. **Silhueta: dentro da faixa, o k = 4 tem a maior** (0,334, contra 0,327 no 3 e 0,331 no 5). A diferença
   é pequena; em todos os k a silhueta fica perto de 0,33, o que quer dizer grupos distintos, mas com
   fronteiras que se tocam, o esperado em comportamento contínuo.
3. **Inércia: o ganho perde força a partir do 4.** A queda é de 25% de 2 para 3 e de 19% de 3 para 4; dali
   em diante fica entre 11% e 17% a cada grupo a mais. O cotovelo é suave, não nítido.

**k = 4**: está na faixa estável, tem a melhor silhueta dessa faixa e cada grupo pede uma ação diferente
(seção 3). A seção 2.1 mostra o que muda com k = 3 e k = 5.
""")

md("""
### 2.1 O que muda com k = 3 e k = 5

Perfil mediano dos grupos em cada k. O k = 3 junta quem quase parou com quem acabou de chegar; o k = 5
separa, dentro de quem chega, a rua do vídeo.
""")
code("""
comp = []
for k_ in (3, 4, 5):
    lab = KMeans(n_clusters=k_, n_init=10, random_state=42).fit_predict(Z)
    pf = b.loc[v.index, ["treinos_mes", "pct_ar_livre", "meses_casa"]].assign(grupo=lab).groupby("grupo").agg(
        assinantes=("treinos_mes", "size"), treinos_mes=("treinos_mes", "median"),
        pct_ar_livre=("pct_ar_livre", "median"), meses_casa=("meses_casa", "median"))
    comp.append(pf.sort_values("treinos_mes", ascending=False).assign(k=k_).reset_index(drop=True))
comp = pd.concat(comp).set_index(["k", pd.Index(np.r_[1:4, 1:5, 1:6], name="grupo")]).round(2)
N["comparacao_k"] = comp.reset_index().to_dict("records")
comp
""")
md("""
**Leitura.**
- **k = 3:** quem quase parou (cerca de 1 treino por mês, há quase um ano) fica no mesmo grupo de quem
  acabou de chegar. São pessoas em momentos opostos: uma está desistindo, a outra começando. A frente D
  não conseguiria dar uma ação para esse grupo.
- **k = 5:** o grupo de quem chega se divide em rua e vídeo. A separação é estável, mas os dois grupos
  novos pedem quase a mesma ação (acolher no começo), só com conteúdo diferente, e o ambiente já aparece
  dentro do grupo "Chegando" (seção 3).
""")

md("### 2.2 Variáveis testadas e deixadas de fora")
code("""
dm = b.loc[v.index, "duracao_mediana_min"]; lo, hi = dm.quantile([.01, .99])
extra = {"duração mediana (p1–p99)": dm.clip(lo, hi), "seguidores (log)": np.log1p(b.loc[v.index, "seguidores"])}
linhas = [{"variáveis": "as três", **av.set_index("k").loc[K, ["silhueta", "estabilidade_ari"]].to_dict()}]
for nome_, s in extra.items():
    Z2 = StandardScaler().fit_transform(v.assign(x=s.values))
    r = avaliar_k(Z2, [K], n_estab=5).iloc[0]
    linhas.append({"variáveis": f"as três + {nome_}", "silhueta": r.silhueta, "estabilidade_ari": r.estabilidade_ari})
tv = pd.DataFrame(linhas); N["variaveis_testadas"] = tv.to_dict("records"); tv
""")
md("""
**Leitura.** Somar a duração ou os seguidores baixa a silhueta: os grupos ficam menos separados. As duas
variáveis variam pouco entre os assinantes (frente B, seção 2.3) e acrescentam ruído à distância. Ficam
fora do K-Means e voltam para descrever os grupos na frente D.
""")

md("## 3 · Os segmentos")
code("""
seg, escala, km, nomes = ajustar(b)
b["segmento"] = pd.Categorical(seg, categories=ORDEM, ordered=True)
tam = b.segmento.value_counts().reindex(ORDEM)
perfil = b.groupby("segmento", observed=True).agg(
    assinantes=("segmento", "size"), treinos_mes=("treinos_mes", "median"),
    pct_ar_livre=("pct_ar_livre", "median"), meses_casa=("meses_casa", "median"))
perfil["pct_base"] = (100 * perfil.assinantes / len(b)).round(1)
N["segmentos"] = perfil.round(2).reset_index().to_dict("records")
perfil.round(2)
""")
code("""
fig = plt.figure(figsize=(11.5, 3.6))
gs = fig.add_gridspec(1, 4, width_ratios=[1.15, 1, 1, 1], wspace=.35)
a0 = fig.add_subplot(gs[0]); p = (100 * tam / tam.sum())[::-1]
a0.barh(p.index, p.values, color=[COR[s] for s in p.index], height=.62)
for y, (s, val) in enumerate(p.items()):
    a0.text(val + .6, y, f"{br(val, 0)}% · {br(tam[s], 0)}", va="center", fontsize=8, color=TXT2)
a0.set_xlim(0, p.max() * 1.55); a0.set_xticks([]); a0.spines["bottom"].set_visible(False); a0.grid(False); a0.set_ylim(-.5, len(p) - .5)
a0.set_title("Tamanho de cada segmento"); a0.tick_params(axis="y", length=0)
seg_km = [s for s in ORDEM if s != SEM_TREINO][::-1]
for i, (col, tit, f) in enumerate([("treinos_mes", "Treinos por mês", lambda x: x),
                                    ("pct_ar_livre", "% ao ar livre", lambda x: 100 * x),
                                    ("meses_casa", "Meses de casa", lambda x: x)]):
    a_ = fig.add_subplot(gs[i + 1], sharey=None)
    dados = [f(b.loc[b.segmento == s, col]).values for s in seg_km]
    bp = a_.boxplot(dados, positions=range(1, len(seg_km) + 1), vert=False, widths=.55, showfliers=False, patch_artist=True,
                    medianprops=dict(color=TXT, lw=1.4), whiskerprops=dict(color=EIXO), capprops=dict(color=EIXO))
    for patch, s in zip(bp["boxes"], seg_km):
        patch.set(facecolor=COR[s], edgecolor="white", alpha=.9)
    a_.set_yticks([]); a_.set_ylim(-.5, len(seg_km) + .5)  # mesmas linhas do painel de tamanho; sem treino fica vazio
    a_.spines["left"].set_visible(False)
    a_.set_title(tit); a_.grid(axis="y", visible=False); a_.tick_params(axis="y", length=0)
    if col == "meses_casa": a_.set_xscale("log"); a_.set_xticks([1, 3, 12, 60], ["1", "3", "12", "60"]); a_.minorticks_off(); a_.set_xlabel("escala log")
fig.suptitle("Quatro jeitos de usar a Vitaliza, mais quem não treinou no trimestre", x=.01, ha="left",
             fontweight="bold", fontsize=10.5, y=1.02)
salvar(fig, "02_segmentos")
""")
md("""
**Leitura.** Cada segmento se explica por três perguntas: treina com regularidade ou quase parou? Na rua
ou em vídeo? Acabou de chegar ou já está há tempo?

| Segmento | Quem é (pelas três variáveis) |
| --- | --- |
| Rua · constante | treina com regularidade (cerca de 3 vezes por semana), quase tudo ao ar livre (corrida, caminhada, pedal) |
| Vídeo · constante | treina com regularidade, quase tudo em vídeo (funcional/HIIT, força, yoga); aqui também estão os que treinam pouco em vídeo |
| Chegando | está nos primeiros meses (mediana de pouco mais de 1 mês) e ainda treina pouco; dois terços na rua, um terço em vídeo |
| Rua · quase parou | treina ao ar livre, mas quase parou: cerca de 1 a 2 treinos por mês; assina há quase um ano |
| Sem treino no trimestre | nenhum treino de julho a setembro; fora do K-Means |

"Constante" quer dizer que a pessoa treina com regularidade, não que está há muito tempo: os grupos
"constante" também têm recém-chegados que já treinam bem (tabela abaixo).

Os nomes saem do perfil mediano de cada grupo (`nome_do_grupo` em `src/vitaliza/segmentacao.py`), não do
número do cluster. Os limites (menos de 3 treinos por mês = "quase parou"; menos de 6 meses de casa =
"Chegando"; 50% ao ar livre = "Rua") só **nomeiam** os grupos; quem forma os grupos é o K-Means.
""")

code("""
ch = b[b.treinou_no_periodo == 1]
comp_g = pd.crosstab(ch.segmento, [np.where(ch.pct_ar_livre >= .5, "rua", "vídeo"), np.where(ch.meses_casa < 6, "menos de 6 meses", "6 meses ou mais")]).reindex([s for s in ORDEM if s != SEM_TREINO])
N["composicao_por_segmento"] = {s: {" · ".join(c): int(x) for c, x in r.items()} for s, r in comp_g.iterrows()}
comp_g
""")

md("""
### 3.1 Onde ficam os que treinam pouco

O K-Means agrupa por distância, não por regra. Então nem todo mundo que treina pouco está em "Rua · quase
parou". A tabela mostra onde estão os assinantes com menos de 3 treinos por mês.
""")
code("""
pouco = b[(b.treinou_no_periodo == 1) & (b.treinos_mes < 3)]
amb = np.where(pouco.pct_ar_livre >= .5, "rua", "vídeo")
t = pd.crosstab(pouco.segmento, amb).reindex([s for s in ORDEM if s != SEM_TREINO]).fillna(0).astype(int)
N["pouco_uso_por_segmento"] = {s: r.to_dict() for s, r in t.iterrows()}
N["pouco_uso_video_veteranos"] = int(((pouco.pct_ar_livre < .5) & (pouco.meses_casa >= 6)).sum())
t
""")
md("""
**Leitura.** Quem treina pouco **na rua** e já assina há tempo fica em "Rua · quase parou"; quem treina
pouco e acabou de chegar fica em "Chegando", na rua ou em vídeo. Quem treina pouco **em vídeo** e já
assina há tempo não forma um grupo próprio: fica em "Vídeo · constante" (409 pessoas com menos de 3 treinos
por mês). Para a frente D: dentro de "Vídeo · constante" e de "Chegando" há quem esteja parando, e a
caracterização precisa separar essas pessoas pela frequência.
""")

md("## 4 · Conferências")
md("### 4.1 Os grupos não se dividem só por plano")
code("""
pl = (pd.crosstab(b.segmento, b.plano, normalize="index") * 100).reindex(ORDEM)
N["pct_anual_por_segmento"] = pl["anual"].round(1).to_dict(); N["pct_anual_base"] = round(100 * b.plano.eq("anual").mean(), 1)
fig, ax = plt.subplots(figsize=(8, 3.2)); s_ = pl.index[::-1]
ax.barh(s_, pl.loc[s_, "anual"], color=S2, height=.62, label="anual")
ax.barh(s_, pl.loc[s_, "mensal"], left=pl.loc[s_, "anual"], color=S1, height=.62, label="mensal")
for y, s in enumerate(s_):
    ax.text(pl.loc[s, "anual"] - 1.5, y, f"{br(pl.loc[s, 'anual'], 0)}%", ha="right", va="center", fontsize=8, color="white")
ax.axvline(N["pct_anual_base"], color=TXT, ls="--", lw=1)
ax.text(N["pct_anual_base"], len(s_) - .35, f" base: {br(N['pct_anual_base'])}% anual", fontsize=8)
ax.set_xlim(0, 100); ax.set_xlabel("% dos assinantes do segmento"); ax.grid(axis="y", visible=False)
ax.legend(frameon=False, ncol=2, loc="lower right", bbox_to_anchor=(1, 1.02), fontsize=8); ax.tick_params(axis="y", length=0)
ax.set_title("Os quatro grupos do K-Means têm os dois planos", pad=18)
fig.tight_layout(); salvar(fig, "03_plano")
pl.round(1)
""")
md("""
**Leitura.** Os quatro grupos do K-Means têm anuais e mensais. Na semana 5, os grupos saíram divididos
exatamente por plano, porque o plano entrava como 0/1 (correção, 3.3). Agora o plano fica fora, e a
diferença que aparece vem do comportamento. "Rua · quase parou" e "Sem treino no trimestre" são quase todos
anuais por um motivo real: no mensal, quem para de treinar cancela; no anual, continua pagando até a
renovação (frente B, seção 2.5). "Chegando" tem mais mensais porque o anual tende a vir depois.
""")

md("""
### 4.2 Os segmentos não mudam com o calendário

O modelo ajustado em 30/09 é aplicado, sem reajuste, à base de 31/07 (as mesmas variáveis, calculadas com
os três meses anteriores a 31/07). Quem estava ativo nas duas datas deveria, na maioria, cair no mesmo
segmento. A correção pediu segmentos que não dependam da data (3.4): na semana 5, os segmentos de
"momento" mudavam conforme a renovação se aproximava.
""")
code("""
e = load_eventos(); a = load_assinaturas(); sp = spells(e, a); X = load_all()
b7 = base_descritiva(sp, e, a, X, ref="2026-08-01", verbose=False)
s7 = aplicar(b7, escala, km, nomes)
ambos = s7.index.intersection(b.index)
print(f"ativos em 31/07: {len(b7):,} · ativos nas duas datas: {len(ambos):,}")
tr = pd.crosstab(pd.Categorical(s7[ambos], ORDEM), pd.Categorical(b.loc[ambos, "segmento"].astype(str), ORDEM),
                 normalize="index", dropna=False) * 100
tr.index.name, tr.columns.name = "segmento em 31/07", "segmento em 30/09"
igual = (s7[ambos].values == b.loc[ambos, "segmento"].astype(str).values).mean() * 100
cheg = s7[ambos].eq("Chegando") & b.loc[ambos, "segmento"].astype(str).str.endswith("constante")
N["calendario"] = {"ativos_31jul": len(b7), "ativos_nas_duas": len(ambos), "mesmo_segmento_pct": round(igual, 1),
                   "chegando_para_constante_pct": round(100 * cheg.mean(), 1),
                   "diagonal_pct": {s: round(tr.loc[s, s], 1) for s in ORDEM}}
n_ = len(ORDEM); fig, ax = plt.subplots(figsize=(7, 4.6))
seq = matplotlib.colors.LinearSegmentedColormap.from_list("seq", ["#f2f6fc", S1])
ax.imshow(tr.values, cmap=seq, vmin=0, vmax=100)
ax.set_xticks(range(n_), ORDEM, rotation=30, ha="right"); ax.set_yticks(range(n_), ORDEM)
for i in range(n_):
    for j in range(n_):
        val = tr.values[i, j]
        if val >= 1: ax.text(j, i, f"{br(val, 0)}%", ha="center", va="center", fontsize=8, color="white" if val > 55 else TXT)
ax.set_xlabel("segmento em 30/09"); ax.set_ylabel("segmento em 31/07"); ax.grid(False); ax.tick_params(length=0)
ax.set_title(f"De 31/07 para 30/09, {br(igual, 0)}% ficam no mesmo segmento")
fig.tight_layout(); salvar(fig, "04_calendario")
tr.round(1)
""")
md("""
**Leitura.** Cada linha soma 100%: para onde foi quem estava em cada segmento em 31/07. A diagonal mostra
quem ficou. As mudanças são, na maior parte, de dois tipos que fazem sentido:
- **de "Chegando" para um grupo "constante"**: a pessoa passou dos primeiros meses e firmou o hábito;
- **entre treinar e quase parar** (nos dois sentidos): mudança real de comportamento, que é justamente o que
  a frente D e o modelo de churn precisam acompanhar.

Os grupos "constante" quase não mudam (86% e 96% ficam). "Chegando" é uma fase, não um perfil: em dois
meses, só 28% continuam nele, e a maioria passa para um dos grupos "constante". Mudar de rua para vídeo, ou
o contrário, é raro: o jeito de treinar é o traço mais estável.
""")

md("## 5 · O que vai para a frente D")
code("""
out = RAIZ / "dados" / "processados" / "segmentos_30set.parquet"
b[["segmento"]].assign(segmento=lambda d: d.segmento.astype(str)).reset_index().to_parquet(out, index=False)
print(f"gravado: {out.relative_to(RAIZ)} ({len(b):,} linhas)")
N["k"] = K
json.dump(N, open(G / "segmentacao.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print("gráficos:", sorted(p.name for p in G.glob("*.svg")))
""")
md("""
- `dados/processados/segmentos_30set.parquet`: o segmento de cada um dos 14.753 assinantes (`user_id`,
  `segmento`). A frente D junta com a base de 30/09 pelo `user_id`.
- A frente D descreve cada segmento pelas pessoas (idade, sexo, região, aquisição, objetivo, nível,
  modalidade, horário, relógio, plano), depois lê a saída e o valor de cada um, e usa a renovação como
  gatilho.
- Pontos para a frente D: separar, dentro de "Chegando" e de "Vídeo · constante", quem está treinando de quem
  está parando (seção 3.1); e lembrar que "Rua · quase parou" e "Sem treino no trimestre" são quase todos anuais.
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=1800, kernel_name=os.environ.get("VITALIZA_KERNEL", "python3"),
               resources={"metadata": {"path": "notebooks"}}).execute()
nbf.write(nb, "notebooks/segmentacao.ipynb")
print("notebook ok: notebooks/segmentacao.ipynb")
