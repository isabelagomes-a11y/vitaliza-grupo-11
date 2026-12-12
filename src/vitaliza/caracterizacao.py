"""Caracterização dos segmentos e leitura de risco (frente D da entrega final).

Primeiro o perfil das pessoas de cada segmento, comparado com a base. Só depois a saída, o valor e a
campanha de agosto, como leitura de cada grupo. Os segmentos vêm de vitaliza.segmentacao (frente C).

Saída e campanha usam a base de 31/07/2026, classificada pelo mesmo modelo ajustado em 30/09: em 30/09
ainda não se sabe quem vai sair (a data de corte é 30/09), e o segmento de 31/07 é anterior à campanha
(enviada a partir de 10/08), então não é afetado por ela.
"""
import numpy as np
import pandas as pd

from .segmentos import PRECO, TAXA

T0_CAMPANHA = pd.Timestamp("2026-08-10 10:00")
FIM_SAIDA = pd.Timestamp("2026-09-30")   # saídas até 29/09/2026: 60 dias depois de 31/07
TRATAMENTOS = ["desafio", "cupom", "conteudo"]

# variáveis do perfil: (coluna, rótulo); as categóricas são lidas como diferença em pontos contra a base
CATEGORICAS = [("modalidade_principal", "modalidade principal"), ("periodo_principal", "horário principal"),
               ("objetivo", "objetivo declarado"), ("nivel", "nível declarado"), ("canal_aquisicao", "aquisição"),
               ("relogio_conectado", "relógio"), ("canal_cobranca", "cobrança"), ("regiao", "região"), ("sexo", "sexo")]
NUMERICAS = [("idade", "idade"), ("dias_meta", "dias por semana pretendidos"), ("real_sobre_declarado", "treinos reais ÷ pretendidos"),
             ("duracao_mediana_min", "duração mediana do treino (min)"), ("seguidores", "seguidores"),
             ("treinou_acompanhado", "% que treinou acompanhado"), ("meses_casa", "meses de casa"), ("treinos_mes", "treinos por mês")]


def valor_mes(b: pd.DataFrame) -> pd.Series:
    """Receita líquida mensal de cada assinante: preço do plano menos a taxa do canal de cobrança."""
    return pd.Series([PRECO[p] * (1 - TAXA.get(c, .15)) for p, c in zip(b["plano"], b["canal_cobranca"])], index=b.index)


def com_derivadas(b: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta as colunas derivadas do perfil."""
    b = b.copy()
    b["real_sobre_declarado"] = b["treinos_mes"] / (b["dias_meta"] * 52 / 12)
    b["treinou_acompanhado"] = np.where(b["pct_com_companhia"].isna(), np.nan, (b["pct_com_companhia"] > 0) * 100.0)
    b["valor_mes"] = valor_mes(b)
    return b


def diferenca_categoricas(b: pd.DataFrame, ordem) -> pd.DataFrame:
    """Para cada categoria de cada variável: % no segmento menos % na base (pontos percentuais).
    Vazio entra como categoria ('não informado'), para não sumir da conta."""
    linhas = []
    for col, rot in CATEGORICAS:
        s = b[col].fillna("não informado")
        base = s.value_counts(normalize=True) * 100
        seg = pd.crosstab(b["segmento"], s, normalize="index").mul(100).reindex(ordem)
        for cat in base.index:
            for sg in ordem:
                linhas.append({"variavel": rot, "categoria": cat, "segmento": sg, "pct_segmento": seg.loc[sg, cat],
                               "pct_base": base[cat], "diferenca_pp": seg.loc[sg, cat] - base[cat]})
    return pd.DataFrame(linhas)


def medianas(b: pd.DataFrame, ordem) -> pd.DataFrame:
    """Mediana (ou %, para as colunas de 0/100) de cada variável numérica por segmento e na base."""
    cols = [c for c, _ in NUMERICAS]
    agg = {c: ("mean" if c == "treinou_acompanhado" else "median") for c in cols}
    t = b.groupby("segmento", observed=True)[cols].agg(agg).reindex(ordem)
    t.loc["base"] = b[cols].agg(agg)
    return t.rename(columns=dict(NUMERICAS))


def saida_60d(sp: pd.DataFrame, idx) -> pd.Series:
    """1 se a assinatura ativa em 31/07 terminou até 29/09/2026 (mesmo rótulo da semana 5)."""
    fim = sp.sort_values("ini").drop_duplicates("user_id", keep="last").set_index("user_id").fim.reindex(idx)
    return (fim.notna() & (fim < FIM_SAIDA)).astype(int)


def efeito_campanha(d: pd.DataFrame, y: str) -> pd.DataFrame:
    """Efeito de cada tratamento contra o controle (pontos percentuais), com intervalo de 95%."""
    k = d.loc[d.grupo == "controle", y]
    linhas = []
    for g in TRATAMENTOS:
        t = d.loc[d.grupo == g, y]
        dif = t.mean() - k.mean()
        ep = np.sqrt(t.var() / len(t) + k.var() / len(k))
        linhas.append({"tratamento": g, "efeito_pp": 100 * dif, "ic_baixo": 100 * (dif - 1.96 * ep),
                       "ic_alto": 100 * (dif + 1.96 * ep), "n_tratamento": len(t), "n_controle": len(k),
                       "controle_pct": 100 * k.mean()})
    return pd.DataFrame(linhas)
