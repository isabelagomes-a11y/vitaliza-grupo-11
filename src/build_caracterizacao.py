r"""Gera e executa notebooks/caracterizacao.ipynb: quem está em cada segmento e, depois, risco e valor (frente D).

Primeiro o perfil das pessoas de cada segmento (sem saída). Depois a saída em 60 dias, a receita, a campanha
de agosto e a renovação como gatilho de quando agir. Segmentos da frente C (src/vitaliza/segmentacao.py).

Rodar a partir da raiz do repositório: .venv/bin/python src/build_caracterizacao.py
(Windows: .venv\Scripts\python src\build_caracterizacao.py). Precisa de dados/processados/base_30set.parquet.
Saídas: notebooks/caracterizacao.ipynb executado, gráficos e tabelas em saidas/graficos_caracterizacao/ e os
números em saidas/graficos_caracterizacao/caracterizacao.json.
"""
import os

import nbformat as nbf
from nbclient import NotebookClient

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Vitaliza · Quem está em cada segmento (caracterização, entrega final)

**Pergunta:** quem são as pessoas de cada segmento, o que isso muda para produto, conteúdo e comunicação,
e só depois: quanto cada segmento sai, quanto vale, como reagiu à campanha de agosto e quando agir.

**Ordem, de propósito:** as seções 1 e 2 descrevem as pessoas sem falar de saída (correção, 3.4). A saída,
o valor e a campanha entram nas seções 3 a 5, como leitura de cada grupo.

**Bases:**
- **30/09/2026** (14.753 assinantes): o perfil e o gatilho de renovação.
- **31/07/2026** (14.032 assinantes), classificada pelo mesmo modelo, sem reajuste: a saída em 60 dias e a
  campanha. Em 30/09 ainda não se sabe quem vai sair, e o segmento de 31/07 é anterior à campanha
  (enviada a partir de 10/08).

Código em `src/vitaliza/caracterizacao.py`.
""")

code("""
import json, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
sys.path.insert(0, str(Path.cwd().parent / "src"))
import numpy as np, pandas as pd
import matplotlib, matplotlib.pyplot as plt
from vitaliza.base import D, load_eventos, load_assinaturas, spells
from vitaliza.features import load_all
from vitaliza.base_descritiva import base_descritiva
from vitaliza.segmentacao import ORDEM, SEM_TREINO, ajustar, aplicar
from vitaliza.caracterizacao import (T0_CAMPANHA, TRATAMENTOS, com_derivadas, diferenca_categoricas, medianas,
                                     saida_60d, efeito_campanha)
from vitaliza.config import SAIDAS, RAIZ
G = SAIDAS / "graficos_caracterizacao"; G.mkdir(parents=True, exist_ok=True)
N = {}

TXT, TXT2, GRADE, EIXO = "#191919", "#666666", "#e6e6e6", "#bdbdbd"
S1, S2, CTX = "#257de0", "#f47230", "#b5b5b5"
PLANO = {"mensal": S1, "anual": S2}
COR = dict(zip(ORDEM, ["#257de0", "#f47230", "#00b894", "#ee7fac"][:len(ORDEM) - 1] + [CTX]))
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 9, "text.color": TXT,
    "axes.edgecolor": EIXO, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRADE,
    "grid.linewidth": .6, "axes.axisbelow": True, "figure.dpi": 110, "svg.fonttype": "none"})
br = lambda v, d=1: f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
NOMES = {"organico": "orgânico", "influenciador": "influenciador", "meta_ads": "Meta Ads", "indicacao": "indicação",
         "google_ads": "Google Ads", "parceria_corporativa": "parceria corporativa", "app_store": "App Store",
         "google_play": "Google Play", "web_cartao": "site · cartão", "web_pix": "site · Pix", "saude": "saúde",
         "evento_com_data": "evento com data", "social": "social", "estetica": "estética", "performance": "performance",
         "outro": "outro", "vazio": "sem objetivo útil", "intermediario": "intermediário", "iniciante": "iniciante",
         "avancado": "avançado", "forca": "força", "funcional/hiit": "funcional/HIIT", "apple_watch": "Apple Watch",
         "garmin": "Garmin", "nenhum": "sem relógio", "F": "feminino", "M": "masculino"}
nome = lambda v: NOMES.get(v, v)

def salvar(fig, arq):
    fig.savefig(G / f"{arq}.svg", bbox_inches="tight"); fig.savefig(G / f"{arq}.png", bbox_inches="tight", dpi=160)
    plt.show()
""")

md("## 0 · As bases e os segmentos")
code("""
b = pd.read_parquet(RAIZ / "dados" / "processados" / "base_30set.parquet").set_index("user_id")
seg, escala, km, nomes = ajustar(b)
b = com_derivadas(b.assign(segmento=pd.Categorical(seg, ORDEM, ordered=True)))
e = load_eventos(); a = load_assinaturas(); sp = spells(e, a); X = load_all()
b7 = base_descritiva(sp, e, a, X, ref="2026-08-01", verbose=False)
b7 = com_derivadas(b7.assign(segmento=pd.Categorical(aplicar(b7, escala, km, nomes), ORDEM, ordered=True)))
b7["saiu_60d"] = saida_60d(sp, b7.index)
print(f"30/09: {len(b):,} assinantes · 31/07: {len(b7):,} assinantes, {b7.saiu_60d.sum():,} saíram até 29/09 ({b7.saiu_60d.mean():.1%})")
t = pd.DataFrame({"30/09": b.segmento.value_counts(), "31/07": b7.segmento.value_counts()}).reindex(ORDEM)
N["tamanho"] = t.to_dict(); t
""")

md("""
## 1 · O perfil de cada segmento

Cada segmento comparado com a base inteira. Primeiro o que **não** diferencia os grupos, depois o que diferencia.
""")
code("""
dif = diferenca_categoricas(b, ORDEM)
dif["categoria_nome"] = dif.categoria.map(nome)
dif.to_csv(G / "perfil_diferencas.csv", index=False)
km_seg = [s for s in ORDEM if s != SEM_TREINO]
mx = (dif[dif.segmento.isin(km_seg) & (dif.variavel != "modalidade principal") & (dif.variavel != "horário principal")]
      .assign(a=lambda d: d.diferenca_pp.abs()).groupby("variavel").a.max().sort_values())
N["maior_diferenca_pp_por_variavel"] = mx.round(1).to_dict()
mx.round(1).rename("maior diferença contra a base (pp), entre os 4 grupos do K-Means")
""")
md("""
**Leitura: quem a pessoa é não separa os segmentos.** Sexo, região, relógio, canal de cobrança e nível
declarado ficam a no máximo 4 pontos da base em todos os grupos, e a idade mediana fica em 46–47 anos
(tabela da seção 1.3). Os segmentos são jeitos de usar o app, não perfis demográficos. Para a comunicação,
isso quer dizer: falar com o comportamento (o que a pessoa treina, quanto, desde quando), não com a idade
ou a região.
""")

md("### 1.1 O que cada segmento treina")
code("""
mod = (pd.crosstab(b.segmento, b.modalidade_principal.fillna("não treinou"), normalize="index") * 100).reindex(ORDEM)
cats = ["corrida", "caminhada", "pedal", "funcional/hiit", "forca", "yoga", "não treinou"]
cores = {"corrida": "#257de0", "caminhada": "#84b9f3", "pedal": "#1757ac", "funcional/hiit": "#f47230",
         "forca": "#f8a77c", "yoga": "#c4521b", "não treinou": CTX}
fig, ax = plt.subplots(figsize=(9, 3)); esq = np.zeros(len(ORDEM)); ys = ORDEM[::-1]
for c in cats:
    v = mod.reindex(ys)[c].fillna(0).values if c in mod else np.zeros(len(ys))
    ax.barh(ys, v, left=esq, color=cores[c], height=.62, label=nome(c), edgecolor="white", linewidth=1)
    for y, (l, w) in enumerate(zip(esq, v)):
        if w >= 9: ax.text(l + w / 2, y, f"{br(w, 0)}%", ha="center", va="center", fontsize=7.5, color="white")
    esq += v
ax.set_xlim(0, 100); ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.grid(False); ax.tick_params(axis="y", length=0)
ax.legend(ncol=7, frameon=False, fontsize=7.5, loc="lower left", bbox_to_anchor=(0, 1.0), handlelength=1)
ax.set_title("Rua é corrida, caminhada e pedal; vídeo é funcional/HIIT e força", pad=22)
fig.tight_layout(); salvar(fig, "01_modalidade")
N["modalidade_pct"] = mod.round(1).to_dict("index")
mod.round(0)
""")

md("### 1.2 O que diferencia: as declarações ao entrar e como chegou")
code("""
mostrar = dif[dif.segmento.isin(ORDEM) & dif.variavel.isin(["objetivo declarado", "aquisição", "horário principal"])
              & (dif.categoria != "não informado")]
fortes = mostrar[mostrar.segmento.isin(km_seg)].groupby(["variavel", "categoria"]).diferenca_pp.apply(lambda s: s.abs().max())
fortes = fortes[fortes >= 3].index
m = mostrar.set_index(["variavel", "categoria"]).loc[fortes].reset_index()
piv = m.pivot_table(index=["variavel", "categoria_nome"], columns="segmento", values="diferenca_pp", observed=True)[ORDEM]
piv.loc[piv.index.get_level_values(0) == "horário principal", SEM_TREINO] = np.nan  # sem treino não tem horário
base_pct = m.drop_duplicates(["variavel", "categoria_nome"]).set_index(["variavel", "categoria_nome"]).pct_base
fig, ax = plt.subplots(figsize=(8.6, .42 * len(piv) + 1.2))
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("div", [S2, "#f2f2f2", S1])
ax.imshow(piv.values, cmap=cmap, vmin=-15, vmax=15, aspect="auto")
ax.set_xticks(range(len(ORDEM)), ORDEM, rotation=20, ha="right")
ax.set_yticks(range(len(piv)), [f"{v} · {c} (base {br(base_pct[(v, c)], 0)}%)" for v, c in piv.index])
for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        val = piv.values[i, j]; ax.text(j, i, "—" if np.isnan(val) else f"{val:+.0f}", ha="center", va="center", fontsize=8, color=TXT)
ax.grid(False); ax.tick_params(length=0)
ax.set_title("Diferença contra a base (pontos percentuais): só aparecem categorias com 3 pontos ou mais")
fig.tight_layout(); salvar(fig, "02_declaracoes")
N["declaracoes_pp"] = {f"{v} · {c}": r.round(1).to_dict() for (v, c), r in piv.iterrows()}
piv.round(1)
""")
md("""
**Leitura.**
- **"Evento com data"** (prova, viagem, casamento) pesa mais em "Rua · quase parou" e "Sem treino no
  trimestre". Faz sentido: quem entrou para um evento treina até ele e depois desacelera.
- **Saúde** pesa mais em "Vídeo · constante", e performance quase não aparece ali: é quem treina em casa para
  se manter bem, não para competir.
- **Influenciador** trouxe uma parte maior de quem está chegando: a aquisição recente veio mais por esse canal.
- **Manhã** pesa mais em "Rua · quase parou" (corrida de manhã, antes do trabalho).
""")

md("### 1.3 Números do perfil")
code("""
med = medianas(b, ORDEM)
N["medianas"] = med.round(2).to_dict("index")
med.round(2)
""")
md("""
**Leitura.** Idade e dias pretendidos são praticamente iguais entre os grupos; quem está chegando ainda não tem
seguidores (mediana 0, contra 2 nos outros). O que mais muda é a
distância entre o que a pessoa disse que faria e o que faz (treinos reais ÷ pretendidos): os grupos "constante"
fazem cerca de 70–80% do que pretendiam, quem está chegando faz cerca de um terço, e "Rua · quase parou" faz
pouco mais de um décimo.
""")

md("""
## 2 · As personas e o que muda para produto, conteúdo e comunicação

| Segmento | Persona | Quem é | Produto | Conteúdo | Comunicação |
| --- | --- | --- | --- | --- | --- |
| Rua · constante (30%) | **Quem corre com rotina** | Corre, caminha ou pedala cerca de 3 vezes por semana, há quase um ano; pretendia 4 dias e chega perto | Planilhas de prova e de evolução; integração com o relógio | Treinos de ritmo, provas, metas de distância | Celebrar marcas (distância, sequência); convite a desafios |
| Vídeo · constante (32%) | **Quem treina em casa** | Faz funcional/HIIT e força em vídeo, mais de 2 vezes por semana, à noite ou cedo; saúde é o objetivo mais citado (24%) | Catálogo variado e programas de várias semanas | Aulas novas, força, mobilidade; aulas curtas para a noite | Novidades do catálogo; lembrete no horário de costume |
| Chegando (18%) | **Quem está chegando** | Está no primeiro ou segundo mês; treina cerca de um terço do que pretendia; veio mais por influenciador | Primeiras semanas guiadas, com meta realista (menor do que a declarada) | Plano de início, conteúdo dos influenciadores que trouxeram a pessoa | Acompanhar as primeiras semanas; ajustar a meta ao que a pessoa consegue |
| Rua · quase parou (15%) | **Quem corria e desacelerou** | Treina na rua 1 a 2 vezes por mês, há quase um ano; mais gente que entrou por um evento com data e que corria de manhã | Plano de retomada curto e gradual | Treinos curtos para voltar; próximo evento como objetivo | Convite para retomar, sem cobrança; sugerir um novo objetivo com data |
| Sem treino no trimestre (5%) | **Quem paga e não treina** | Nenhum treino de julho a setembro; quase todos no anual; mais gente que entrou por um evento com data | — | — | Ver seção 5: o contato teve efeito contrário |

Os percentuais e as medianas de cada frase estão nas seções 1.1 a 1.3.
""")

md("""
## 3 · Só agora: a saída de cada segmento

Saída em 60 dias: assinatura ativa em 31/07 que terminou até 29/09 (o mesmo rótulo da semana 5). O anual só
pode sair na renovação, então a taxa do anual depende de quantos renovavam na janela; por isso ele aparece
separado (seção 3.1).
""")
code("""
s = b7.groupby(["segmento", "plano"], observed=True).saiu_60d.agg(["mean", "size"]).unstack()
tx = (s["mean"] * 100).reindex(ORDEM); n_ = s["size"].reindex(ORDEM)
tot = (b7.groupby("segmento", observed=True).saiu_60d.mean() * 100).reindex(ORDEM)
N["saida_60d_pct"] = {"total": tot.round(1).to_dict(), "por_plano": tx.round(1).to_dict("index"),
                      "n_por_plano": n_.fillna(0).astype(int).to_dict("index"), "base": round(100 * b7.saiu_60d.mean(), 1)}
fig, ax = plt.subplots(figsize=(8.6, 3.2)); x = np.arange(len(ORDEM)); w = .36
for k, (p, dx) in enumerate([("mensal", -w / 2), ("anual", w / 2)]):
    v = tx[p].values; ok = n_[p].fillna(0).values >= 100
    ax.bar(x[ok] + dx, v[ok], w * .92, color=PLANO[p], label=p)
    for xi, vi, o in zip(x, v, ok):
        if o: ax.text(xi + dx, vi + .4, f"{br(vi, 0)}%", ha="center", fontsize=8)
ax.axhline(100 * b7.saiu_60d.mean(), color=TXT, ls="--", lw=1)
ax.set_xticks(x, ORDEM); ax.set_ylabel("% que saiu em 60 dias"); ax.grid(axis="x", visible=False)
ax.legend(frameon=False, fontsize=8, ncol=2, loc="lower right", bbox_to_anchor=(1, 1.0))
ax.set_title(f"Saída em 60 dias por segmento e plano (tracejado: base, {br(100 * b7.saiu_60d.mean())}%)", pad=14)
ax.text(1, -.16, "barras só com 100 assinantes ou mais", transform=ax.transAxes, ha="right", fontsize=7.5, color=TXT2)
fig.tight_layout(); salvar(fig, "03_saida")
pd.concat({"% saiu": tx.round(1), "assinantes": n_}, axis=1)
""")
md("""
**Leitura.**
- **No mensal**, quem está chegando sai mais (cerca de 1 em 5 em 60 dias), seguido de quem quase parou. Os
  grupos "constante" saem menos, mas não zero: o mensal "Rua · constante" ainda perde cerca de 14% em 60 dias.
- **No anual**, a saída se concentra em quem quase parou ou não treina (seção 3.1).
""")

md("### 3.1 O anual: a saída acontece na renovação")
code("""
an = b7[b7.plano == "anual"].assign(renova=lambda d: d.dias_ate_renovacao <= 60)
r = an[an.renova].groupby("segmento", observed=True).saiu_60d.agg(["mean", "size"]).reindex(ORDEM)
r["mean"] *= 100
N["anual_saida_na_renovacao_pct"] = r["mean"].round(1).to_dict(); N["anual_renovando_n"] = r["size"].fillna(0).astype(int).to_dict()
N["anual_saida_sem_renovar"] = int(an.loc[~an.renova, "saiu_60d"].sum())
r.rename(columns={"mean": "% saiu entre quem renovava até 29/09", "size": "anuais que renovavam"}).round(1)
""")
md("""
**Leitura.** Quase nenhum anual sai fora da renovação. Entre os que renovavam até 29/09, dois em cada três de
"Rua · quase parou" e de "Sem treino no trimestre" não renovaram. Em "Vídeo · constante", mais de um terço não
renovou, apesar de treinar com regularidade: é o grupo constante que mais perde na renovação, e o próximo
ponto para a frente F1 e para a F3 investigarem.
""")

md("## 4 · O valor de cada segmento")
code("""
rec = b.groupby("segmento", observed=True).valor_mes.sum().reindex(ORDEM)
perd = b7[b7.saiu_60d == 1].groupby("segmento", observed=True).valor_mes.sum().reindex(ORDEM).fillna(0)
v = pd.DataFrame({"receita_mensal_30set": rec.round(0), "pct_receita": (100 * rec / rec.sum()).round(1),
                  "receita_mensal_que_saiu_em_60d_desde_31jul": perd.round(0),
                  "pct_da_receita_perdida": (100 * perd / perd.sum()).round(1)})
N["valor"] = v.to_dict("index"); N["receita_mensal_total"] = round(rec.sum()); N["receita_perdida_total"] = round(perd.sum())
fig, ax = plt.subplots(1, 2, figsize=(11, 2.9), sharey=True); ys = ORDEM[::-1]
for a_, col, tit in [(ax[0], "pct_receita", "% da receita mensal (30/09)"),
                     (ax[1], "pct_da_receita_perdida", "% da receita que saiu em 60 dias (desde 31/07)")]:
    a_.barh(ys, v.loc[ys, col], color=[COR[s] for s in ys], height=.62)
    for y, s in enumerate(ys): a_.text(v.loc[s, col] + .5, y, f"{br(v.loc[s, col], 0)}%", va="center", fontsize=8, color=TXT2)
    a_.set_title(tit); a_.set_xticks([]); a_.spines["bottom"].set_visible(False); a_.grid(False); a_.tick_params(axis="y", length=0)
    a_.set_xlim(0, v[col].max() * 1.2)
fig.suptitle("Quem quase parou ou não treina é 17% da receita, mas 27% do que saiu", x=.01, ha="left",
             fontweight="bold", fontsize=10.5, y=1.04)
fig.tight_layout(); salvar(fig, "04_valor")
v
""")
md("""
**Leitura.** A receita líquida mensal (preço do plano menos a taxa do canal) está concentrada nos dois grupos
"constante", que somam quase dois terços (R$ 259 mil de R$ 410 mil). A receita que sai se distribui de outro jeito:
"Rua · quase parou" e "Sem treino no trimestre" são 17% da receita, mas 27% do que saiu em 60 dias. A conta completa de
retorno (LTV, custo da ação, conversão) é da frente F3.
""")

md("""
## 5 · A campanha de agosto por segmento

Sorteio de 10/08: cada assinante da campanha caiu em controle, desafio, cupom ou conteúdo. O efeito é a diferença
contra o controle do mesmo segmento e plano, com intervalo de 95%. No mensal, mede-se a saída até 30/09; no
anual, quem desligou a renovação automática depois do envio (o anual não sai antes da renovação).
""")
code("""
camp = pd.read_csv(D + "campanha_ago26.csv", dtype=str).set_index("user_id").join(b7[["segmento", "plano", "saiu_60d"]], how="inner")
desl = e[(e.evento == "renovacao_automatica_desligada") & (e.ts >= T0_CAMPANHA) & (e.ts < pd.Timestamp("2026-10-01"))].user_id.unique()
camp["desligou"] = camp.index.isin(desl).astype(int)
print(f"na campanha e ativos em 31/07: {len(camp):,}")
res = []
for sg in ORDEM:
    for p, y in [("mensal", "saiu_60d"), ("anual", "desligou")]:
        d = camp[(camp.segmento == sg) & (camp.plano == p)]
        if d.grupo.value_counts().min() >= 150 if len(d) else False:
            res.append(efeito_campanha(d, y).assign(segmento=sg, plano=p, medida="saída" if p == "mensal" else "desligou a renovação"))
res = pd.concat(res, ignore_index=True)
res["claro"] = (res.ic_alto < 0) | (res.ic_baixo > 0)
res.round(1).to_csv(G / "campanha_por_segmento.csv", index=False)
N["campanha"] = res.round(1).to_dict("records")
fig, ax = plt.subplots(figsize=(8.6, .34 * len(res) + 1.4)); yy = 0; ticks = []
for (sg, p), d in res.groupby(["segmento", "plano"], sort=False):
    for j, r in enumerate(d.itertuples()):
        y = yy - j * .3; cor = (S1 if r.efeito_pp < 0 else S2) if r.claro else CTX
        ax.plot([r.ic_baixo, r.ic_alto], [y, y], color=cor, lw=2, solid_capstyle="round")
        ax.scatter(r.efeito_pp, y, s=28, color=cor, zorder=3, edgecolor="white")
        ax.text(29.5, y, {"conteudo": "conteúdo"}.get(r.tratamento, r.tratamento), fontsize=7, va="center", color=TXT2)
    ticks.append((yy - .3, f"{sg} · {p} ({d.medida.iloc[0]}, controle {br(d.controle_pct.iloc[0])}%)")); yy -= 1.25
ax.axvline(0, color=TXT2, lw=1); ax.set_yticks([t[0] for t in ticks], [t[1] for t in ticks], fontsize=8)
ax.tick_params(axis="y", length=0); ax.set_xlim(-16, 34); ax.grid(axis="y", visible=False)
ax.set_xlabel("efeito contra o controle (pontos percentuais) · azul reduz, laranja aumenta, cinza sem efeito claro")
ax.set_title("Contatar quem não treina fez mais gente desligar a renovação; o cupom segurou mensais")
fig.tight_layout(); salvar(fig, "05_campanha")
res[["segmento", "plano", "medida", "tratamento", "controle_pct", "efeito_pp", "ic_baixo", "ic_alto", "n_tratamento"]].round(1)
""")
md("""
**Leitura.**
- **Sem treino no trimestre (anual): qualquer contato fez mais gente desligar a renovação**, com 18 a 21 pontos a
  mais que o controle. Quem esqueceu que paga é lembrado pela mensagem. Isso confirma a regra "não contatar"
  para este grupo.
- **Rua · quase parou (anual):** nenhuma das três ações teve efeito claro, nem para o bem nem para o mal. A regra
  "não contatar" não tem apoio nos dados aqui: não há evidência de que o contato atrapalhou, nem de que ajudou.
- **Chegando (anual):** o desafio reduziu o desligamento da renovação.
- **Mensais dos grupos "constante" e de "Chegando":** o cupom reduziu a saída em 5 a 7 pontos; o desafio ajudou em
  "Vídeo · constante" e em "Chegando".
- **Cuidado:** são 24 comparações. Efeitos com o intervalo encostando no zero (o lado mais perto de zero a menos de
  0,5 ponto dele: o desafio no anual de "Rua · constante" e no mensal de "Chegando") podem ser acaso; os de "Sem treino" e o cupom no mensal são os mais sólidos.
""")

md("""
## 6 · A renovação como gatilho: quando agir

O segmento diz **quem** é a pessoa e **o que** oferecer. A renovação diz **quando**. No mensal, todo mês é
renovação; no anual, a janela é a dos 60 dias antes da data de renovação. A tabela mostra, na base de 30/09, quantos
anuais renovam até 29/11 e quantos já desligaram a renovação automática.
""")
code("""
an30 = b[b.plano == "anual"]
g = pd.DataFrame({"anuais": an30.groupby("segmento", observed=True).size(),
                  "renovam até 29/11": an30[an30.dias_ate_renovacao <= 60].groupby("segmento", observed=True).size(),
                  "desses, já desligaram a renovação": an30[(an30.dias_ate_renovacao <= 60) & (an30.renov_desligada == 1)].groupby("segmento", observed=True).size(),
                  "mensais": b[b.plano == "mensal"].groupby("segmento", observed=True).size()}).reindex(ORDEM).fillna(0).astype(int)
N["gatilho"] = g.to_dict("index")
N["renov_desligada_pct"] = (100 * b.groupby("segmento", observed=True).renov_desligada.mean()).reindex(ORDEM).round(1).to_dict()
g
""")
md("""
**Leitura.** Em "Rua · quase parou", 303 dos 406 anuais que renovam até 29/11 (três em cada quatro) já desligaram a
renovação automática: a decisão de sair já foi tomada por quase todos, antes de qualquer contato. Em "Sem treino no
trimestre", são 103 de 187. Nos grupos "constante", poucos desligaram, e a janela de 60 dias ainda é útil.
""")
md("""
### Proposta de ação por segmento (para a revisão do grupo e para a frente F3)

| Segmento | Quando | O que os dados apoiam |
| --- | --- | --- |
| Rua · constante | mensal: todo mês · anual: 60 dias antes da renovação | Mensal: cupom. Anual: nenhuma ação com efeito sólido; manter o produto (planilhas, desafios de distância) |
| Vídeo · constante | mensal: todo mês · anual: 60 dias antes da renovação | Mensal: cupom ou desafio. Anual: um terço não renova e nenhuma ação de agosto mudou isso; investigar o motivo (F1/F3) |
| Chegando | nas primeiras semanas | Mensal: cupom ou desafio. Anual: desafio. Produto: meta realista nas primeiras semanas |
| Rua · quase parou | antes de desligar a renovação (bem antes dos 60 dias) | Na janela de 60 dias, três em cada quatro já desligaram a renovação. Nenhuma oferta de agosto mostrou efeito, e não há evidência de que contatar atrapalhou. Propor retomada (produto) mais cedo, assim que a pessoa começa a desacelerar, e testar com controle |
| Sem treino no trimestre | — | **Não contatar perto da renovação**: o contato aumentou em 18 a 21 pontos quem desligou a renovação |

**Decisão do grupo:** a regra "não contatar" do anual com pouco uso vale para "Sem treino no trimestre", mas não
tem apoio nos dados para "Rua · quase parou". O grupo decide se mantém a regra só para o primeiro grupo.
""")

code("""
json.dump(N, open(G / "caracterizacao.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print("gráficos:", sorted(p.name for p in G.glob("*.svg")))
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=1800, kernel_name=os.environ.get("VITALIZA_KERNEL", "python3"),
               resources={"metadata": {"path": "notebooks"}}).execute()
nbf.write(nb, "notebooks/caracterizacao.ipynb")
print("notebook ok: notebooks/caracterizacao.ipynb")
