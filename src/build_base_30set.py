r"""Monta a base descritiva dos assinantes ativos no fim de 30/09/2026 (frente A da entrega final).

Rodar a partir da raiz do repositório: .venv/bin/python src/build_base_30set.py
(Windows: .venv\Scripts\python src\build_base_30set.py).
Saídas: dados/processados/base_30set.parquet e saidas/base_30set/ (completude e resumo por variável).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vitaliza.base import D, load_assinaturas, load_eventos, spells
from vitaliza.base_descritiva import GRUPOS, base_descritiva
from vitaliza.config import RAIZ, SAIDAS
from vitaliza.features import load_all

OUT = SAIDAS / "base_30set"
OUT.mkdir(parents=True, exist_ok=True)
PROC = RAIZ / "dados" / "processados"
PROC.mkdir(parents=True, exist_ok=True)

e = load_eventos(); a = load_assinaturas(); sp = spells(e, a)
X = load_all()
b = base_descritiva(sp, e, a, X)
print(f"\nbase final: {len(b):,} linhas × {b.shape[1]} colunas")

# conferência com o enunciado: 14.753 pagantes em 30/09, 57% anual
assert len(b) == 14753, len(b)
print("planos:", b.plano.value_counts(normalize=True).round(3).to_dict())

b.reset_index().to_parquet(PROC / "base_30set.parquet", index=False)

# completude e resumo por variável
grupo_de = {c: g for g, cols in GRUPOS.items() for c in cols}
linhas = []
for c in b.columns:
    s = b[c]
    r = {"grupo": grupo_de[c], "variavel": c, "vazios": int(s.isna().sum()), "pct_vazios": round(100 * s.isna().mean(), 1)}
    if pd.api.types.is_numeric_dtype(s):
        q = s.quantile([.05, .5, .95])
        r["resumo"] = f"mediana {q[.5]:.2f} (p5 {q[.05]:.2f}, p95 {q[.95]:.2f})"
    else:
        r["resumo"] = "; ".join(f"{k} {v:.0%}" for k, v in s.value_counts(normalize=True).head(4).items())
    linhas.append(r)
res = pd.DataFrame(linhas)
res.to_csv(OUT / "resumo_variaveis.csv", index=False)
with pd.option_context("display.max_colwidth", 80, "display.width", 200):
    print("\n", res.to_string(index=False))
print(f"\ngravado: {PROC / 'base_30set.parquet'} e {OUT / 'resumo_variaveis.csv'}")
