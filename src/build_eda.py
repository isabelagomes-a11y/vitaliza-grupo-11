r"""Gera e executa notebooks/eda.ipynb: a exploração dos assinantes de 30/09/2026 (frente B).

Descreve quem são os assinantes e prepara as variáveis do K-Means. Não usa a saída nem o valor:
nenhum gráfico aqui mostra taxa de churn (correção da semana 5, 3.2). A leitura de saída da semana 5
está em src/build_leitura_saida_semana5.py.

Rodar a partir da raiz do repositório: .venv/bin/python src/build_eda.py
(Windows: .venv\Scripts\python src\build_eda.py). Saídas: notebooks/eda.ipynb executado, gráficos SVG
e PNG em saidas/graficos_eda/ e os números citados no texto em saidas/graficos_eda/numeros_eda.json.
"""
import os

import nbformat as nbf
from nbclient import NotebookClient

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Vitaliza · Quem são os assinantes (exploração, entrega final)

**Pergunta:** quem são os 14.753 assinantes pagantes da Vitaliza em 30/09/2026, e quais variáveis
descrevem bem as diferenças entre eles para formar os segmentos com o K-Means?

**Base:** `base_descritiva` (`src/vitaliza/base_descritiva.py`), uma linha por pagante ativo no fim de
30/09/2026. Como ela foi montada está em `docs/preparacao.md`; cada escolha de limpeza está no `decisoes.md`.

**O que não está aqui, de propósito:** a saída e o valor. Nenhum gráfico deste notebook mostra taxa de
churn. Eles entram depois dos segmentos, como leitura de cada grupo (frente D).

Seções: 1 · o retrato da base · 2 · as candidatas ao K-Means · 3 · cruzamentos descritivos ·
4 · o que levar para o K-Means.
""")

code("""
import json, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
sys.path.insert(0, str(Path.cwd().parent / "src"))
import numpy as np, pandas as pd
import matplotlib, matplotlib.pyplot as plt
from IPython.display import Markdown, display
from vitaliza.base import load_eventos, load_assinaturas, spells
from vitaliza.features import load_all
from vitaliza.base_descritiva import base_descritiva, GRUPOS
from vitaliza.config import SAIDAS
G = SAIDAS / "graficos_eda"; G.mkdir(parents=True, exist_ok=True)
N = {}  # números citados no texto e no docs/exploracao.md

# paleta de referência (skill dataviz): texto, grade, série única, plano e contexto
TXT, TXT2, GRADE, EIXO = "#191919", "#666666", "#e6e6e6", "#bdbdbd"
S1, S2, CTX = "#257de0", "#f47230", "#b5b5b5"   # série única / anual / vazio-contexto
PLANO = {"mensal": S1, "anual": S2}
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 9, "text.color": TXT,
    "axes.edgecolor": EIXO, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRADE,
    "grid.linewidth": .6, "axes.axisbelow": True, "figure.dpi": 110, "svg.fonttype": "none"})
br = lambda v, d=1: f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
NOMES = {"organico": "orgânico", "influenciador": "influenciador", "meta_ads": "Meta Ads", "indicacao": "indicação",
         "google_ads": "Google Ads", "parceria_corporativa": "parceria corporativa", "app_store": "App Store",
         "google_play": "Google Play", "web_cartao": "site · cartão", "web_pix": "site · Pix",
         "saude": "saúde", "evento_com_data": "evento com data", "social": "social", "estetica": "estética",
         "performance": "performance", "outro": "outro", "vazio": "sem objetivo útil",
         "intermediario": "intermediário", "iniciante": "iniciante", "avancado": "avançado",
         "forca": "força", "funcional/hiit": "funcional/HIIT", "apple_watch": "Apple Watch", "garmin": "Garmin",
         "nenhum": "sem relógio", "F": "feminino", "M": "masculino"}
nome = lambda v: NOMES.get(v, v)

def salvar(fig, arq):
    fig.savefig(G / f"{arq}.svg", bbox_inches="tight"); fig.savefig(G / f"{arq}.png", bbox_inches="tight", dpi=160)
    plt.show()

def barras(ax, s, titulo, vazio="não informado", ordem=None, cor=S1, como_vazio=(), cores=None):
    \"\"\"Participação de cada categoria (%), de cima para baixo: da maior para a menor, ou na `ordem` dada.
    O vazio (e os valores em `como_vazio`) vai por último, em cinza. `cores` dá uma cor por categoria.\"\"\"
    p = s.replace({v: np.nan for v in como_vazio}).fillna("__vazio__").value_counts(normalize=True) * 100
    if ordem is not None:
        p = p.reindex([o for o in ordem if o in p.index] + [i for i in p.index if i not in ordem]).iloc[::-1]
        p = pd.concat([p[p.index == "__vazio__"], p[p.index != "__vazio__"]])
    else:
        p = p.drop("__vazio__", errors="ignore").sort_values().pipe(lambda x: pd.concat([p[p.index == "__vazio__"], x]))
    rot = [vazio if i == "__vazio__" else nome(i) for i in p.index]
    cores = [CTX if i == "__vazio__" else (cores or {}).get(i, cor) for i in p.index]
    ax.barh(rot, p.values, color=cores, height=.62)
    for y, v in enumerate(p.values):
        ax.text(v + p.max() * .02, y, f"{br(v, 0)}%", va="center", fontsize=8, color=TXT2)
    ax.set_xlim(0, p.max() * 1.18); ax.grid(axis="y", visible=False); ax.set_xticks([])
    ax.spines["bottom"].set_visible(False); ax.set_title(titulo); ax.tick_params(axis="y", length=0)

def hist(ax, s, titulo, xlabel, bins=40, cor=S1, mediana=True):
    s = s.dropna()
    ax.hist(s, bins=bins, color=cor, edgecolor="white", linewidth=.4)
    if mediana:
        m = s.median(); ax.axvline(m, color=TXT, lw=1, ls="--")
        ax.text(m, ax.get_ylim()[1] * .97, f" mediana {br(m)}", fontsize=8, va="top", color=TXT)
    ax.set_title(titulo); ax.set_xlabel(xlabel); ax.set_ylabel("assinantes"); ax.grid(axis="x", visible=False)
""")

md("## 0 · A base")
code("""
e = load_eventos(); a = load_assinaturas(); sp = spells(e, a); X = load_all()
b = base_descritiva(sp, e, a, X)
assert len(b) == 14753 and not {"y", "valor_mes"} & set(b.columns)
N["assinantes"] = len(b)
for grupo, cols in GRUPOS.items():
    print(f"{grupo}: {', '.join(cols)}")
""")

md("""
## 1 · O retrato da base

Um gráfico por grupo de variáveis, mostrando a distribuição de cada uma. É a referência para dizer,
depois, se um segmento é diferente da média.
""")

md("### 1.1 Quem é")
code("""
fig, ax = plt.subplots(1, 3, figsize=(11, 3.1), gridspec_kw={"width_ratios": [1.5, 1, 1]})
hist(ax[0], b.idade, "Idade: mediana de 47 anos, de 19 a 74", "idade (anos)", bins=28)
ax[0].text(.99, .82, f"{br(b.idade.isna().sum(), 0)} sem idade válida\\n(vazio ou impossível)", transform=ax[0].transAxes,
           ha="right", fontsize=7.5, color=TXT2)
barras(ax[1], b.sexo, "Sexo: metade mulheres")
barras(ax[2], b.regiao, "Região: dois terços no Sudeste")
fig.tight_layout(); salvar(fig, "01_quem_e")
N["idade_mediana"] = round(b.idade.median(), 1); N["idade_vazia"] = int(b.idade.isna().sum())
N["sexo_pct"] = (b.sexo.value_counts(normalize=True, dropna=False) * 100).round(1).to_dict()
N["regiao_pct"] = (b.regiao.value_counts(normalize=True) * 100).round(1).to_dict()
N["uf_sp_pct"] = round(100 * b.uf.eq("SP").mean(), 1)
""")
md("""
**Leitura.** A base é adulta (metade tem mais de 47 anos, e quase ninguém tem menos de 30), dividida por
igual entre homens e mulheres e concentrada no Sudeste, com metade só em São Paulo. A idade não tem
cauda nem extremos depois de tirar os 133 nascimentos-padrão (`docs/preparacao.md`, seção 2).
""")

md("### 1.2 Como chegou")
code("""
fig, ax = plt.subplots(1, 3, figsize=(11, 3.1), gridspec_kw={"width_ratios": [1, 1, 1.4]})
barras(ax[0], b.canal_aquisicao, "Aquisição: 1 em cada 3 chegou sozinho")
barras(ax[1], b.canal_cobranca, "Cobrança: 7 em cada 10 pagam pela loja")
hist(ax[2], b.meses_casa, "Tempo de casa: metade tem menos de 9 meses", "meses como assinante", bins=36)
fig.tight_layout(); salvar(fig, "02_como_chegou")
N["aquisicao_pct"] = (b.canal_aquisicao.value_counts(normalize=True) * 100).round(1).to_dict()
N["loja_pct"] = round(100 * b.canal_cobranca.isin(["app_store", "google_play"]).mean(), 1)
N["meses_casa_mediana"] = round(b.meses_casa.median(), 1)
N["meses_casa_p95"] = round(b.meses_casa.quantile(.95), 1)
""")
md("""
**Leitura.** O orgânico é o maior canal, e os canais pagos e a indicação somam o resto em partes
parecidas. O tempo de casa tem cauda longa: a maioria é recente, mas há assinantes desde o lançamento
(5 a 6 anos). Essa assimetria pede uma transformação antes do K-Means (seção 2).
""")

md("### 1.3 O que declarou ao entrar")
code("""
fig, ax = plt.subplots(1, 3, figsize=(11, 3.1))
barras(ax[0], b.objetivo, "Objetivo: saúde e evento com data lideram", vazio="sem objetivo útil", como_vazio=["vazio"])
barras(ax[1], b.nivel, "Nível declarado", ordem=["iniciante", "intermediario", "avancado", "__vazio__"])
d = b.dias_meta.map(lambda v: "não informado" if pd.isna(v) else f"{int(v)}")
barras(ax[2], d.replace("não informado", np.nan), "Dias por semana que pretende treinar",
       ordem=[str(i) for i in range(1, 8)] + ["__vazio__"])
fig.tight_layout(); salvar(fig, "03_o_que_declarou")
N["objetivo_pct"] = (b.objetivo.value_counts(normalize=True) * 100).round(1).to_dict()
N["nivel_pct"] = (b.nivel.value_counts(normalize=True, dropna=False) * 100).round(1).to_dict()
""")
md("""
**Leitura.** Três em cada dez escreveram algo que não diz o objetivo ("ok", "nada", vazio). Entre quem
disse, saúde e um evento com data (prova, viagem, casamento) são os motivos mais comuns, à frente de
estética e performance. A maioria se declara iniciante ou intermediária e pretende treinar 2 a 4 dias por
semana.
""")

md("### 1.4 Como treina (julho a setembro, todas as origens)")
code("""
fig, ax = plt.subplots(2, 2, figsize=(11, 6))
hist(ax[0, 0], b.treinos_mes, "Treinos por mês: mediana de 7,7, cauda até 50+", "treinos por mês (jul–set)", bins=45)
barras(ax[0, 1], b.modalidade_principal, "Modalidade principal: corrida à frente", vazio="não treinou no período")
barras(ax[1, 0], b.periodo_principal, "Horário: manhã ou noite, quase nunca à tarde", vazio="não treinou no período",
       ordem=["manhã", "tarde", "noite", "__vazio__"])
barras(ax[1, 1], b.relogio_conectado, "Relógio: 38% treinam com Garmin ou Apple Watch")
fig.tight_layout(); salvar(fig, "04_como_treina")
N["treinos_mes_mediana"] = round(b.treinos_mes.median(), 2); N["treinos_mes_p95"] = round(b.treinos_mes.quantile(.95), 1)
N["sem_treino"] = int((b.treinou_no_periodo == 0).sum())
N["modalidade_pct"] = (b.modalidade_principal.value_counts(normalize=True, dropna=False) * 100).round(1).to_dict()
N["periodo_pct"] = (b.periodo_principal.value_counts(normalize=True, dropna=False) * 100).round(1).to_dict()
N["relogio_pct"] = (b.relogio_conectado.value_counts(normalize=True) * 100).round(1).to_dict()
""")
md("""
**Leitura.** Metade treina mais de 7 vezes por mês, perto de 2 por semana, e 5% não registraram nenhum
treino em três meses. Corrida é a principal modalidade de quase 4 em cada 10, seguida de funcional/HIIT.
O horário é bem marcado: quase todos treinam cedo ou à noite, o que combina com quem trabalha. Mais de
um terço usa relógio, e a contagem desses treinos só está certa depois da recontagem da frente A.
""")

md("### 1.5 Contrato (fica fora do K-Means: serve de gatilho)")
code("""
fig, ax = plt.subplots(1, 2, figsize=(11, 2.9), gridspec_kw={"width_ratios": [1, 1.6]})
barras(ax[0], b.plano, "Plano: 57% no anual", cores=PLANO)
hist(ax[1], b.dias_ate_renovacao, "Anual: renovações espalhadas pelo ano", "dias até a renovação (só anual)",
     bins=26, cor=S2)
fig.tight_layout(); salvar(fig, "05_contrato")
N["anual_pct"] = round(100 * b.plano.eq("anual").mean(), 1)
N["renov_desligada"] = int(b.renov_desligada.sum())
""")
md("""
**Leitura.** O plano e a data de renovação dizem *quando* agir, não *quem* é a pessoa. Por isso ficam
fora da formação dos segmentos e voltam como gatilho na frente D (correção, 3.3 e 3.4). As renovações do
anual estão espalhadas pelo ano, então todo mês há um grupo perto de renovar.
""")

md("""
## 2 · As candidatas ao K-Means

O K-Means agrupa por distância. Uma variável com cauda longa, muitos zeros ou que repete outra distorce os
grupos. Aqui cada candidata é olhada antes: forma, assimetria, extremos e o que fazer com eles.
""")

md("### 2.1 Frequência e tempo de casa: qual transformação")
code("""
cand = {"treinos_mes": "treinos por mês (quem treinou)", "meses_casa": "meses de casa"}
fig, ax = plt.subplots(2, 3, figsize=(11, 5.6))
N["assimetria"] = {}
for i, (c, rot) in enumerate(cand.items()):
    # treinos: só quem treinou, porque os 737 sem treino ficam fora do K-Means (seção 2.2)
    s = b.loc[b.treinou_no_periodo == 1, c] if c == "treinos_mes" else b[c]
    for j, (tr, f) in enumerate([("original", lambda x: x), ("raiz quadrada", np.sqrt), ("log(1 + x)", np.log1p)]):
        v = f(s); sk = v.skew(); N["assimetria"][f"{c} · {tr}"] = round(sk, 2)
        ax[i, j].hist(v, bins=40, color=S1 if tr != "original" else CTX, edgecolor="white", linewidth=.4)
        ax[i, j].set_title(f"{rot} · {tr}"); ax[i, j].grid(axis="x", visible=False)
        ax[i, j].text(.98, .92, f"assimetria {br(sk, 2)}", transform=ax[i, j].transAxes, ha="right", fontsize=8,
                      color=TXT, fontweight="bold" if abs(sk) == min(abs(f2(s).skew()) for f2 in (lambda x: x, np.sqrt, np.log1p)) else "normal")
fig.suptitle("A raiz quadrada endireita a frequência; o log endireita o tempo de casa", x=.01, ha="left",
             fontweight="bold", fontsize=10.5)
fig.tight_layout(); salvar(fig, "06_transformacoes")
ini_tri = (pd.Timestamp("2026-10-01") - pd.to_timedelta(b.meses_casa * 30.44, unit="D")).dt.to_period("Q").astype(str)
N["entradas_por_trimestre_ativos"] = ini_tri.value_counts().sort_index().to_dict()
N["assimetria"]
""")

md("""
**Conferência do salto de 2024 (sugerida na revisão do PR #7).** O tempo de casa vem do início da
assinatura no `assinaturas.csv`, não da reconstrução pelos eventos. Se o salto aparecer também nas
entradas de **todos** os assinantes do arquivo, e não só dos ativos hoje, ele não é efeito da reconstrução.
""")
code("""
todos = a.groupby("user_id").inicio.min().dt.to_period("Q").astype(str).value_counts().sort_index()
ativos = pd.Series(N["entradas_por_trimestre_ativos"])
N["entradas_por_trimestre_todos"] = todos.to_dict()
pd.DataFrame({"todos os assinantes": todos, "ativos em 30/09": ativos}).fillna(0).astype(int).loc["2023Q1":"2025Q2"]
""")
md("""
**Leitura.** A assimetria perto de zero indica uma distribuição equilibrada, sem cauda puxando a média.

- **Treinos por mês**, só entre quem treinou (assimetria 1,02 no original): o log corrige demais e passa
  a puxar para o outro lado (−0,72); a **raiz quadrada** deixa a distribuição simétrica (−0,08).
  Proposta: raiz quadrada. Os 737 que não treinaram ficam fora desta conta porque ficam fora do K-Means.
- **Meses de casa** (2,13 no original): o **log** deixa quase simétrica (−0,13). Proposta: log.
- O log de meses de casa mostra uma queda brusca perto de 26 meses: a entrada de assinantes hoje ativos
  sobe de cerca de 80 por trimestre até meados de 2024 para 472 no 3º trimestre de 2024. Coincide com o
  crescimento descrito no enunciado e também com o início do log de eventos (01/07/2024). A conferência
  logo abaixo mostra que o salto está no arquivo inteiro, não só nos ativos.

Na semana 5, o log foi aplicado sem este gráfico (correção, 3.2).
""")

md("### 2.2 % ao ar livre: duas formas de treinar, e quem não treinou")
code("""
fig, ax = plt.subplots(1, 2, figsize=(11, 3.1), gridspec_kw={"width_ratios": [2.2, 1]})
s = b.pct_ar_livre.dropna() * 100
ax[0].hist(s, bins=20, color=S1, edgecolor="white", linewidth=.4)
ax[0].set_title("% dos treinos ao ar livre: um grupo de vídeo e outro de rua")
ax[0].set_xlabel("% dos treinos de jul–set que são corrida, caminhada ou pedal"); ax[0].set_ylabel("assinantes")
ax[0].grid(axis="x", visible=False)
ate20 = (s <= 20).mean() * 100; de60 = (s >= 60).mean() * 100
topo = ax[0].get_ylim()[1]; ax[0].set_ylim(0, topo * 1.18)
ax[0].text(15, topo * 1.08, f"{br(ate20, 0)}% treinam até 20% ao ar livre", ha="center", fontsize=8)
ax[0].text(80, topo * 1.08, f"{br(de60, 0)}% treinam 60% ou mais ao ar livre", ha="center", fontsize=8)
t = b.assign(g=np.where(b.treinou_no_periodo == 0, "não treinou", "treinou")).groupby(["plano", "g"]).size().unstack(fill_value=0)
ax[1].bar(t.index, t["não treinou"], color=[PLANO[p] for p in t.index], width=.55); ax[1].set_ylim(0, t["não treinou"].max() * 1.15)
for x, v in enumerate(t["não treinou"]):
    ax[1].text(x, v + 10, br(v, 0), ha="center", fontsize=8.5)
ax[1].set_title("Não treinou em jul–set: quase só anual"); ax[1].set_ylabel("assinantes"); ax[1].grid(axis="x", visible=False)
fig.tight_layout(); salvar(fig, "07_ar_livre_e_sem_treino")
N["ar_livre_ate20_pct"] = round(ate20, 1); N["ar_livre_60mais_pct"] = round(de60, 1)
N["sem_treino_por_plano"] = t["não treinou"].to_dict()
""")
md("""
**Leitura.** O % ao ar livre não tem um meio: cerca de um terço treina quase só em vídeo (até 20% ao ar
livre) e mais da metade treina quase só na rua (60% ou mais). É uma variável que separa bem dois jeitos
de usar o app, uma boa candidata.

Os 737 assinantes que não treinaram no período não têm % ao ar livre: o valor **não existe**, e não é
zero. Na semana 5 eles recebiam 0% e caíam junto de quem treina só em vídeo (correção, 3.3). E eles são
quase todos do anual: no mensal, quem para de treinar deixa de pagar. Proposta para a frente C: tratá-los
como um grupo à parte, antes do K-Means.
""")

md("### 2.3 Duração, companhia, rede e relógio: extremos e excesso de zeros")
code("""
fig, ax = plt.subplots(1, 4, figsize=(12, 2.9))
dm = b.duracao_mediana_min.dropna(); p99 = dm.quantile(.99)
hist(ax[0], dm.clip(upper=p99), "Duração mediana do treino", "minutos (cortado no p99)", bins=30)
ax[0].text(.98, .62, f"máx. {br(dm.max(), 0)} min\\np99 {br(p99, 0)} min", transform=ax[0].transAxes, ha="right", fontsize=7.5, color=TXT2)
comp = pd.cut(b.pct_com_companhia.dropna() * 100, [-.1, 0, 10, 25, 100], labels=["nunca", "até 10%", "10–25%", "mais de 25%"])
barras(ax[1], comp.astype(str), "Treina acompanhado", ordem=["nunca", "até 10%", "10–25%", "mais de 25%"])
seg = b.seguidores.clip(upper=6).astype(int).astype(str).replace("6", "6+")
barras(ax[2], seg, "Seguidores na rede", ordem=["0", "1", "2", "3", "4", "5", "6+"])
rel = pd.cut(b.pct_treinos_relogio.dropna() * 100, [-.1, 0, 50, 100], labels=["0%", "até metade", "mais da metade"])
barras(ax[3], rel.astype(str), "% dos treinos pelo relógio", ordem=["0%", "até metade", "mais da metade"])
fig.tight_layout(); salvar(fig, "08_extremos_e_zeros")
N["duracao_p99"] = round(p99, 1); N["duracao_max"] = round(dm.max(), 1)
N["companhia_nunca_pct"] = round(100 * (b.pct_com_companhia.dropna() == 0).mean(), 1)
N["seguidores_zero_pct"] = round(100 * (b.seguidores == 0).mean(), 1)
""")
md("""
**Leitura.**

- **Duração:** a maioria fica entre 30 e 65 minutos, mas há medianas de mais de 8 horas, provavelmente
  um treino esquecido aberto. Se entrar no K-Means, precisa de corte nos extremos (p1 e p99).
- **Companhia:** quase 9 em cada 10 nunca marcaram companhia. Com tantos zeros, a variável não separa
  grupos; serve melhor para descrever.
- **Rede:** um quarto não tem nenhum seguidor, e quase ninguém passa de 6. Pouca variação.
- **Relógio:** 9 em cada 10 donos de relógio registram mais da metade dos treinos por ele, e ninguém
  sem relógio tem treino de relógio. É praticamente a mesma informação de "tem relógio", uma variável
  binária, que no K-Means tende a virar um grupo próprio.
""")

md("### 2.4 Quais variáveis repetem informação")
code("""
cols = {"treinos_mes": "treinos/mês", "dias_ativos_mes": "dias ativos/mês", "pct_ar_livre": "% ao ar livre",
        "meses_casa": "meses de casa", "duracao_mediana_min": "duração mediana", "pct_com_companhia": "% com companhia",
        "pct_treinos_relogio": "% pelo relógio", "seguidores": "seguidores", "seguindo": "seguindo",
        "dias_meta": "dias pretendidos", "idade": "idade"}
c = b[list(cols)].rename(columns=cols).corr("spearman")
fig, ax = plt.subplots(figsize=(7.4, 6))
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("div", [S2, "#f2f2f2", S1])
im = ax.imshow(c.values, cmap=cmap, vmin=-1, vmax=1)
ax.set_xticks(range(len(c)), c.columns, rotation=45, ha="right"); ax.set_yticks(range(len(c)), c.index)
for i in range(len(c)):
    for j in range(len(c)):
        v = c.values[i, j]
        if i != j and abs(v) >= .3:
            ax.text(j, i, br(v, 2), ha="center", va="center", fontsize=7.5, color="white" if abs(v) > .7 else TXT)
ax.grid(False); ax.set_title("Treinos e dias ativos são a mesma informação; seguidores e seguindo também")
fig.colorbar(im, ax=ax, shrink=.7, label="correlação de Spearman")
fig.tight_layout(); salvar(fig, "09_correlacoes")
N["corr"] = {"treinos_x_dias_ativos": round(c.loc["treinos/mês", "dias ativos/mês"], 2),
             "seguidores_x_seguindo": round(c.loc["seguidores", "seguindo"], 2),
             "ar_livre_x_duracao": round(c.loc["% ao ar livre", "duração mediana"], 2),
             "meses_casa_x_seguidores": round(c.loc["meses de casa", "seguidores"], 2),
             "treinos_x_dias_pretendidos": round(c.loc["treinos/mês", "dias pretendidos"], 2)}
N["corr"]
""")
md("""
**Leitura.** Só aparecem os números com correlação de 0,3 ou mais.

- **Treinos/mês × dias ativos/mês (0,99):** são a mesma informação. Levar só uma (treinos/mês).
- **Seguidores × seguindo (0,79):** também. Levar no máximo uma.
- **% ao ar livre × duração (0,32):** treinos de rua são mais longos; relação moderada, as duas podem
  entrar.
- **Meses de casa × seguidores (0,39):** quem está há mais tempo construiu mais rede.
- **Treinos/mês × dias pretendidos (0,41):** quem declarou mais dias, treina mais (seção 3).
- A idade não se relaciona com nenhuma variável de comportamento.
""")

md("### 2.5 O plano dentro das variáveis de uso")
code("""
fig, ax = plt.subplots(1, 2, figsize=(11, 2.9))
for p, cor in PLANO.items():
    v = np.sqrt(b.loc[b.plano == p, "treinos_mes"])
    ax[0].hist(v, bins=35, histtype="step", lw=2, color=cor, label=f"{p} (mediana {br(b.loc[b.plano == p, 'treinos_mes'].median())})")
    w = np.log1p(b.loc[b.plano == p, "meses_casa"])
    ax[1].hist(w, bins=35, histtype="step", lw=2, color=cor, label=f"{p} (mediana {br(b.loc[b.plano == p, 'meses_casa'].median())} meses)")
ax[0].set_title("Treinos por mês (raiz): só o anual tem a cauda de quem quase não treina"); ax[0].set_xlabel("raiz de treinos por mês")
ax[1].set_title("Meses de casa (log): o anual está há mais tempo"); ax[1].set_xlabel("log(1 + meses de casa)")
for x in ax: x.legend(frameon=False, fontsize=8); x.set_ylabel("assinantes"); x.grid(axis="x", visible=False)
fig.tight_layout(); salvar(fig, "10_plano")
N["treinos_mes_mediana_plano"] = b.groupby("plano").treinos_mes.median().round(2).to_dict()
N["meses_casa_mediana_plano"] = b.groupby("plano").meses_casa.median().round(1).to_dict()
N["menos_de_2_treinos_pct_plano"] = (b.assign(x=b.treinos_mes < 2).groupby("plano").x.mean() * 100).round(1).to_dict()
N["treinos_mes_mediana_plano_4mais"] = b[b.treinos_mes >= 4].groupby("plano").treinos_mes.median().round(1).to_dict()
""")
md("""
**Leitura.** O plano muda a frequência só na ponta de baixo. Entre quem treina 4 vezes ou mais por mês,
anual e mensal são iguais (mediana de 10 e 9,7). Mas 28% dos anuais treinam menos de 2 vezes por mês,
contra 4% dos mensais: o mensal que para de treinar cancela, e o anual continua pagando até a renovação.
O anual também está há mais tempo na casa (10,7 meses de mediana, contra 6,7).

Para o K-Means, isso quer dizer duas coisas. O plano não precisa entrar como variável: a diferença de
uso entre os planos já aparece na própria frequência. E um grupo de "pouco uso" vai sair quase todo
anual, o que é real e não um efeito do plano. Na semana 5, o plano entrava como 0/1 e os dias até a
renovação valiam zero no mensal, e os grupos saíram divididos exatamente por plano (correção, 3.3). Aqui
ele fica de fora e serve para descrever cada grupo depois. A frente C confere que os grupos não se
dividem só por plano.
""")

md("## 3 · Cruzamentos descritivos")
code("""
fig, ax = plt.subplots(1, 2, figsize=(11.5, 3.4), gridspec_kw={"width_ratios": [1.35, 1]})
t = (pd.crosstab(b.relogio_conectado, b.modalidade_principal, normalize="index") * 100)
t = t[t.mean().sort_values(ascending=False).index]
seq = matplotlib.colors.LinearSegmentedColormap.from_list("seq", ["#f2f6fc", S1])
ax[0].imshow(t.values, cmap=seq, vmin=0, vmax=45, aspect="auto")
ax[0].set_xticks(range(t.shape[1]), [nome(x) for x in t.columns]); ax[0].set_yticks(range(t.shape[0]), [nome(x) for x in t.index])
for i in range(t.shape[0]):
    for j in range(t.shape[1]):
        ax[0].text(j, i, f"{br(t.values[i, j], 0)}%", ha="center", va="center", fontsize=8,
                   color="white" if t.values[i, j] > 30 else TXT)
ax[0].grid(False); ax[0].set_title("Com ou sem relógio, as modalidades são as mesmas")
ax[0].tick_params(length=0)
r = b.dropna(subset=["dias_meta"]).groupby("dias_meta").treinos_mes.agg(["median", lambda s: s.quantile(.25), lambda s: s.quantile(.75)])
r.columns = ["med", "q1", "q3"]
ax[1].fill_between(r.index, r.q1, r.q3, color=S1, alpha=.15, lw=0, label="metade do meio")
ax[1].plot(r.index, r.med, color=S1, marker="o", ms=5, label="mediana real")
ax[1].plot(r.index, r.index * 52 / 12, color=TXT2, ls="--", lw=1, label="o que declarou (dias × 4,3)")
ax[1].set_xlabel("dias por semana que pretendia treinar"); ax[1].set_ylabel("treinos por mês (jul–set)")
ax[1].set_title("Quem pretende treinar mais treina mais, mas abaixo do que declarou"); ax[1].legend(frameon=False, fontsize=8)
fig.tight_layout(); salvar(fig, "11_cruzamentos")
N["dias_meta_x_real"] = {int(k): round(v, 1) for k, v in r.med.items()}
N["treina_menos_que_declarou_pct"] = round(100 * (b.treinos_mes < b.dias_meta * 52 / 12)[b.dias_meta.notna()].mean(), 1)
N["relogio_mais_metade_pct"] = round(100 * (b.loc[b.relogio_conectado != "nenhum", "pct_treinos_relogio"] > .5).mean(), 1)
""")
md("""
**Leitura.**

- **Relógio × modalidade:** depois de unificar funcional e HIIT (o relógio grava HIIT como "funcional",
  `decisoes.md`), quem usa relógio treina as mesmas modalidades de quem não usa. Antes da unificação,
  parecia que quem tem relógio nunca fazia HIIT.
- **Declarado × real:** a frequência pretendida ao entrar acompanha a frequência real, o que mostra que
  o questionário diz algo sobre a pessoa. Mas 87% de quem respondeu treinam menos do que declararam
  (número exato em `numeros_eda.json`), e a distância cresce
  com a ambição: quem pretendia 7 dias por semana faz cerca de 20 treinos por mês, não 30. Só quem
  pretendia 1 dia faz um pouco mais (4,7 treinos por mês, contra 4,3 declarados).
""")

md("""
## 4 · O que levar para o K-Means (proposta para a frente C)

| Variável | Entra? | Tratamento | Por quê |
| --- | --- | --- | --- |
| Treinos por mês | sim | raiz quadrada, padronizada | Mede quanto a pessoa usa; a raiz deixa a distribuição quase simétrica |
| % ao ar livre | sim | padronizada | Separa dois jeitos de treinar (vídeo × rua) |
| Meses de casa | sim | log, padronizada | Diferencia quem chegou agora de quem está há anos; o log tira a cauda |
| Duração mediana | a testar | corte em p1–p99, padronizada | Diferencia treinos curtos e longos; tem extremos de horas |
| Seguidores | a testar | log(1 + x), padronizada | Mede a vida social no app, mas varia pouco |
| Dias ativos/mês | não | — | Repete treinos por mês (correlação 0,99) |
| Seguindo | não | — | Repete seguidores (0,79) |
| % com companhia | não, descreve | — | 9 em cada 10 com zero |
| Relógio / % pelo relógio | não, descreve | — | Praticamente binária; viraria um grupo próprio |
| Plano, dias até a renovação, renovação desligada | não, gatilho | — | Dizem quando agir, não quem é a pessoa |
| Idade, sexo, região, aquisição, objetivo, nível | não, descrevem | — | Servem para descrever os grupos depois |

**Quem não treinou no período (737, quase todos anuais):** fora do K-Means, como um grupo à parte. Para
eles as variáveis de treino não existem.

**Escala:** todas as que entrarem são padronizadas (média 0, desvio 1), para nenhuma dominar pela unidade.

A frente C confirma ou muda esta proposta e registra a decisão no `decisoes.md`.
""")

code("""
json.dump(N, open(G / "numeros_eda.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print("gráficos:", sorted(p.name for p in G.glob("*.svg")))
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=1800, kernel_name=os.environ.get("VITALIZA_KERNEL", "python3"),
               resources={"metadata": {"path": "notebooks"}}).execute()
nbf.write(nb, "notebooks/eda.ipynb")
print("notebook ok: notebooks/eda.ipynb")
