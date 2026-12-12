r"""Recontagem dos treinos com o relógio: o que muda na frequência, na camada de pouco uso do anual
e na leitura da campanha de agosto para esse grupo.

Rodar a partir da raiz do repositório: .venv/bin/python src/recontagem_treinos.py
(Windows: .venv\Scripts\python src\recontagem_treinos.py). Saídas em saidas/recontagem_treinos/.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vitaliza.base import CORTE, D, load_assinaturas, load_eventos, spells
from vitaliza.config import RAIZ, SAIDAS
from vitaliza.features import load_all
from vitaliza.segmentos import base_semana5

OUT = SAIDAS / "recontagem_treinos"
OUT.mkdir(parents=True, exist_ok=True)
PROC = RAIZ / "dados" / "processados"
PROC.mkdir(parents=True, exist_ok=True)
N = {}

e = load_eventos(); a = load_assinaturas(); sp = spells(e, a)
X = load_all()  # imprime as linhas antes e depois de cada passo da limpeza dos treinos
X["at"].to_parquet(PROC / "atividades_limpo.parquet", index=False)
N["treinos"] = {"depois_da_limpeza": len(X["at"]), "copias_juntadas": int(X["at"].copia_app.sum()),
                "repetidos_juntados": int(X["at"].registro_repetido.sum()),
                "por_origem": X["at"].origem.value_counts().to_dict()}

# ---------- 0. o que sobrou depois de juntar: pares próximos e treinos só do relógio ----------
at = X["at"]
RELOGIO = ["garmin", "apple_health"]
s = at.sort_values(["user_id", "tipo", "inicio"]).reset_index(drop=True); p = s.shift(1)
perto = (s.user_id == p.user_id) & (s.tipo == p.tipo)
dt = (s.inicio - p.inicio).dt.total_seconds() / 60
rel_s, rel_p = s.origem.isin(RELOGIO), p.origem.isin(RELOGIO)
tipo_par = np.select([~rel_s & ~rel_p, rel_s & rel_p], ["app + app", "relógio + relógio"], "relógio + app")
d = pd.DataFrame({"par": tipo_par, "faixa": pd.cut(dt, [-.1, 0, 2, 5, 15, 30, 60],
                  labels=["0 min", "1–2 min", "3–5 min", "6–15 min", "16–30 min", "31–60 min"]),
                  "dif_duracao": (s.duracao_min - p.duracao_min).abs()})[perto & (dt <= 60)]
pares = (d.groupby(["faixa", "par"], observed=True)
         .agg(pares=("dif_duracao", "size"), dif_duracao_mediana=("dif_duracao", "median"),
              pct_duracao_ate_1min=("dif_duracao", lambda x: 100 * (x <= 1).mean())).round(1))
print("\npares de treinos do mesmo usuário e tipo que ficaram separados, por diferença de início:\n", pares)
pares.reset_index().to_csv(OUT / "pares_nao_juntados.csv", index=False)

# treino do relógio pelo registro do app mais próximo do mesmo usuário e tipo
rel = at[at.origem.isin(RELOGIO)][["user_id", "tipo", "inicio", "origem"]].dropna(subset=["inicio"])
app = at[at.origem == "app"][["user_id", "tipo", "inicio"]].rename(columns={"inicio": "inicio_app"})
m = pd.merge_asof(rel.sort_values("inicio"), app.sort_values("inicio_app"), left_on="inicio", right_on="inicio_app",
                  by=["user_id", "tipo"], direction="nearest")
m["min_ate_app"] = (m.inicio - m.inicio_app).abs().dt.total_seconds() / 60
m["situacao"] = pd.cut(m.min_ate_app.fillna(1e9), [-1, 60, 24 * 60, 1e8, 1e10],
                       labels=["app a até 60 min", "app a 1h–24h", "app só em outro dia",
                               "nenhum treino desse tipo no app em 2026"])
so_rel = m.groupby(["situacao", "origem"], observed=False).size().unstack(fill_value=0)
so_rel["total"] = so_rel.sum(axis=1); so_rel["pct"] = (100 * so_rel.total / so_rel.total.sum()).round(1)
print("\ntreinos do relógio (já sem as cópias) pelo registro do app mais próximo, mesmo usuário e tipo:\n", so_rel)
so_rel.reset_index().to_csv(OUT / "treinos_relogio_sem_app.csv", index=False)
N["relogio_sem_app"] = {str(k): int(v) for k, v in so_rel.total.items()}
# usuários com relógio: quantos não têm nenhum treino no app em mai–jul/2026
mj = at[(at.inicio >= "2026-05-01") & (at.inicio < "2026-08-01")]
por_user = mj.assign(rel=mj.origem.isin(RELOGIO)).groupby("user_id").rel.agg(["sum", "size"])
com_rel = por_user[por_user["sum"] > 0]
N["usuarios_relogio_mai_jul"] = {"com_treino_de_relogio": len(com_rel),
                                 "so_relogio_sem_app": int((com_rel["sum"] == com_rel["size"]).sum())}
print("\nusuários com treino de relógio em mai–jul/2026:", N["usuarios_relogio_mai_jul"])

# sobrepostos (só marcados): por origem e efeito na frequência se o grupo decidir juntar
sob = at[at.sobreposto == 1]
ant_mesma_origem = (at.sort_values(["user_id", "tipo", "inicio"]).groupby(["user_id", "tipo"]).origem.shift(1)
                    .reindex(at.index) == at.origem)
mj = (at.inicio >= "2026-05-01") & (at.inicio < "2026-08-01")
f = pd.concat([(at[mj].groupby("user_id").size() / 3).rename("todos"),
               (at[mj & (at.sobreposto == 0)].groupby("user_id").size() / 3).rename("sem_sobrepostos")], axis=1).fillna(0)
N["sobrepostos"] = {
    "mesmo_tipo": int(at.sobreposto.sum()), "qualquer_tipo": int(at.sobreposto_qualquer_tipo.sum()),
    "mesmo_tipo_mesma_origem": int((sob.index.isin(ant_mesma_origem[ant_mesma_origem].index)).sum()),
    "treinos_mes_mai_jul_media": [round(f["todos"].mean(), 2), round(f["sem_sobrepostos"].mean(), 2)],
    "treinos_mes_mai_jul_mediana": [round(f["todos"].median(), 2), round(f["sem_sobrepostos"].median(), 2)],
    "usuarios_que_cairiam_abaixo_de_2": int(((f["todos"] >= 2) & (f["sem_sobrepostos"] < 2)).sum()),
    "usuarios_com_treino_mai_jul": len(f)}
print("\nsobrepostos (marcados, seguem na contagem):", N["sobrepostos"])

# ---------- 1. frequência na base de 31/07 ----------
b = base_semana5(sp, e, a, X)
print(f"\nbase de 31/07: {len(b):,} assinantes")
rel = X["u"].set_index("user_id").relogio_conectado.reindex(b.index).fillna("nenhum")
b["relogio"] = rel
freq = b.groupby("relogio").agg(n=("y", "size"), antes=("treinos_mes_app", "median"), depois=("treinos_mes", "median"),
                                 antes_media=("treinos_mes_app", "mean"), depois_media=("treinos_mes", "mean")).round(2)
print("\ntreinos por mês (mai–jul), mediana e média, antes (só app) × depois (todas as origens):\n", freq)
N["frequencia_por_relogio"] = freq.reset_index().to_dict("records")

# ---------- 2. camada de pouco uso do anual ----------
an = b[b.plano == "anual"].copy()
an["camada_antes"] = np.where(an.treinos_mes_app < 2, "pouco uso", "ativo")
an["camada_depois"] = np.where(an.treinos_mes < 2, "pouco uso", "ativo")
mov = pd.crosstab(an.camada_antes, an.camada_depois, margins=True, margins_name="total")
print("\nanual: camada antes (linhas) × depois (colunas):\n", mov)
pouco = an[an.camada_antes == "pouco uso"]
viraram = pouco[pouco.camada_depois == "ativo"]
print(f"\ndos {len(pouco):,} anuais de pouco uso, {len(viraram):,} ({len(viraram) / len(pouco):.1%}) treinam 2+ vezes/mês contando o relógio")
print("relógio entre os que mudaram:", viraram.relogio.value_counts().to_dict())
sai = an.groupby(["camada_antes", "camada_depois"]).agg(n=("y", "size"), saida=("y", "mean")).round(3)
print("\nsaída em 60 dias por movimento:\n", sai)
seg = an.groupby(["segmento", "camada_depois"]).agg(n=("y", "size"), saida=("y", "mean")).round(3)
print("\nsegmento × camada nova:\n", seg)
N["camada_anual"] = {"pouco_uso_antes": len(pouco), "viraram_ativos": len(viraram),
                     "pouco_uso_depois": int((an.camada_depois == "pouco uso").sum()),
                     "movimento": {f"{i} -> {j}": int(mov.loc[i, j]) for i in ("ativo", "pouco uso") for j in ("ativo", "pouco uso")},
                     "saida_por_movimento": {f"{i} -> {j}": r._asdict() for (i, j), r in zip(sai.index, sai.itertuples(index=False))},
                     "segmento_camada": {f"{s} · {c}": r._asdict() for (s, c), r in zip(seg.index, seg.itertuples(index=False))}}

# ---------- 3. campanha de agosto no anual de pouco uso ----------
T0 = pd.Timestamp("2026-08-10 10:00")
bc = base_semana5(sp, e, a, X, ref=T0, fim=CORTE)
bc["camada_antes"] = np.where(bc.plano == "anual", np.where(bc.treinos_mes_app < 2, "pouco uso", "ativo"), "mensal")
bc["camada_depois"] = np.where(bc.plano == "anual", np.where(bc.treinos_mes < 2, "pouco uso", "ativo"), "mensal")
camp = pd.read_csv(D + "campanha_ago26.csv", dtype=str).set_index("user_id").join(bc[["camada_antes", "camada_depois", "plano"]], how="inner")
ra = e[(e.evento == "renovacao_automatica_desligada") & (e.ts >= T0)].user_id.unique()
camp["desligou"] = camp.index.isin(ra).astype(int)
print(f"\ncampanha: {len(camp):,} assinantes sorteados e ativos em 10/08")


def efeito(d, y="desligou"):
    k = d[d.grupo == "controle"][y]
    r = {"n": len(d), "controle_pct": round(k.mean() * 100, 1)}
    for g in ["desafio", "cupom", "conteudo"]:
        t = d[d.grupo == g][y]
        dd = t.mean() - k.mean(); se = np.sqrt(t.var() / len(t) + k.var() / len(k))
        r[g] = [round(x * 100, 1) for x in (dd, dd - 1.96 * se, dd + 1.96 * se)]
    return r


grupos = {
    "anual pouco uso, contagem antiga (só app)": camp.camada_antes == "pouco uso",
    "anual pouco uso, contagem nova (todas as origens)": camp.camada_depois == "pouco uso",
    "pouco uso antes que treina com relógio (virou ativo)": (camp.camada_antes == "pouco uso") & (camp.camada_depois == "ativo"),
    "anual ativo, contagem nova": camp.camada_depois == "ativo",
}
N["campanha_desligou_renovacao"] = {}
for nome, m in grupos.items():
    r = efeito(camp[m]); N["campanha_desligou_renovacao"][nome] = r
    print(f"\n{nome}: n={r['n']:,}, controle {r['controle_pct']}% desligou")
    for g in ["desafio", "cupom", "conteudo"]:
        d, lo, hi = r[g]
        print(f"  {g:9s} {d:+5.1f} pp  (IC 95% {lo:+.1f} a {hi:+.1f}){'  *' if lo > 0 or hi < 0 else ''}")

(OUT / "recontagem_treinos.json").write_text(json.dumps(N, ensure_ascii=False, indent=2, default=float), encoding="utf-8")
print(f"\nresultados gravados em {OUT / 'recontagem_treinos.json'}")
