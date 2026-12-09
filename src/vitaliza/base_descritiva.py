"""Base descritiva dos assinantes: quem são, como chegaram, o que querem e como treinam.

Uma linha por assinante pagante ativo na data de referência (padrão: fim de 30/09/2026, a data a
partir da qual as ações acontecem). É a base da exploração (frente B) e do K-Means (frente C).

O que NÃO entra, de propósito (correção da semana 5, 2.1): o rótulo de saída e as variáveis de valor
ou receita. Saída e valor entram só depois, como leitura dos segmentos (frente D).

Os campos de contrato (plano, dias até a renovação, renovação desligada) ficam marcados como gatilho:
servem para decidir quando agir, não para formar os segmentos (correção, 3.3 e 3.4).
"""
import numpy as np
import pandas as pd

from .base import CORTE, ativos_em
from .features import idade_em

AR_LIVRE = ["corrida", "caminhada", "pedal"]
REGIAO = {**dict.fromkeys(["SP", "RJ", "MG", "ES"], "Sudeste"), **dict.fromkeys(["PR", "SC", "RS"], "Sul"),
          **dict.fromkeys(["DF", "GO", "MT", "MS"], "Centro-Oeste"),
          **dict.fromkeys(["BA", "PE", "CE", "MA", "PB", "RN", "AL", "SE", "PI"], "Nordeste"),
          **dict.fromkeys(["AM", "PA", "AC", "RO", "RR", "AP", "TO"], "Norte")}

# Agrupa as colunas para quem lê a base (e para a EDA). "gatilho" = fora do K-Means.
GRUPOS = {
    "quem é": ["idade", "sexo", "uf", "regiao", "sistema"],
    "como chegou": ["canal_aquisicao", "canal_cobranca", "meses_casa"],
    "o que declarou": ["objetivo", "nivel", "dias_meta"],
    "como treina": ["treinou_no_periodo", "treinos_mes", "dias_ativos_mes", "pct_ar_livre", "modalidade_principal",
                    "periodo_principal", "duracao_mediana_min", "pct_com_companhia", "relogio_conectado",
                    "pct_treinos_relogio"],
    "rede": ["seguidores", "seguindo"],
    "contrato (gatilho, fora do K-Means)": ["plano", "dias_ate_renovacao", "renov_desligada"],
}


def periodo(hora: pd.Series) -> pd.Series:
    return pd.Series(np.select([hora < 12, hora < 17], ["manhã", "tarde"], "noite"), index=hora.index)


def base_descritiva(sp, e, a, X, ref=CORTE, meses_uso=3, verbose=True) -> pd.DataFrame:
    """`ref` é o instante seguinte ao fim do dia de referência (CORTE = 01/10/2026 00:00 = fim de 30/09)."""
    ref = pd.Timestamp(ref)
    log = (lambda *m: print(*m)) if verbose else (lambda *m: None)

    b = ativos_em(sp, ref).sort_values("ini").drop_duplicates("user_id", keep="last").set_index("user_id")
    b = b[["plano", "canal"]].rename(columns={"canal": "canal_cobranca"})
    log(f"assinantes pagantes ativos no fim de {(ref - pd.Timedelta(days=1)):%d/%m/%Y}: {len(b):,}")

    # ---- contrato (gatilho) e tempo de casa ----
    ee = e[e.ts < ref]
    cob = ee[ee.evento.isin(["assinatura_iniciada", "renovacao"])].groupby("user_id").ts.last()
    dias = ((cob.reindex(b.index) + pd.Timedelta(days=365)) - ref).dt.days
    b["dias_ate_renovacao"] = dias.where(b.plano == "anual")  # no mensal não existe (vazio, não zero)
    r = ee[ee.evento.isin(["renovacao_automatica_desligada", "renovacao_automatica_religada",
                           "renovacao", "assinatura_iniciada"])].groupby("user_id").evento.last()
    b["renov_desligada"] = r.reindex(b.index).eq("renovacao_automatica_desligada").astype(int)
    b["meses_casa"] = (ref - a.groupby("user_id").inicio.min().reindex(b.index)).dt.days / 30.44

    # ---- cadastro ----
    u = X["u"].set_index("user_id")
    n = len(b)
    b = b.join(u[["sexo", "uf", "sistema", "canal_aquisicao", "relogio_conectado"]], how="left")
    b["idade"] = idade_em(u.data_nascimento.reindex(b.index), ref)
    b["regiao"] = b.uf.map(REGIAO).fillna("não identificada")
    log(f"junção com usuarios: {n:,} -> {len(b):,} linhas; sem cadastro: {b.sistema.isna().sum():,}; "
        f"idade vazia: {b.idade.isna().sum():,}")

    # ---- questionário de entrada ----
    ob = X["ob"].drop_duplicates("user_id").set_index("user_id")
    n = len(b)
    b = b.join(ob[["objetivo_cat", "nivel", "dias_meta"]].rename(columns={"objetivo_cat": "objetivo"}), how="left")
    log(f"junção com onboarding: {n:,} -> {len(b):,} linhas; sem questionário: {(~b.index.isin(ob.index)).sum():,}; "
        f"nível em branco: {b.nivel.isna().sum():,}; dias por semana em branco: {b.dias_meta.isna().sum():,}")

    # ---- treinos dos últimos meses completos (base limpa, todas as origens) ----
    ini = (ref.to_period("M") - meses_uso).to_timestamp()
    at = X["at"][(X["at"].inicio >= ini) & (X["at"].inicio < ref) & X["at"].user_id.isin(b.index)]
    log(f"treinos de {ini:%d/%m} a {(ref - pd.Timedelta(days=1)):%d/%m/%Y} dos assinantes: {len(at):,}")
    g = at.groupby("user_id")
    b["treinos_mes"] = (g.size() / meses_uso).reindex(b.index).fillna(0)
    b["treinou_no_periodo"] = b.treinos_mes.gt(0).astype(int)
    b["dias_ativos_mes"] = (g.inicio.agg(lambda s: s.dt.date.nunique()) / meses_uso).reindex(b.index).fillna(0)
    # sem treino no período: o % e o perfil do treino NÃO existem (vazio, não zero)
    b["pct_ar_livre"] = at.tipo.isin(AR_LIVRE).groupby(at.user_id).mean().reindex(b.index)
    b["modalidade_principal"] = g.tipo.agg(lambda s: s.value_counts().index[0]).reindex(b.index)
    b["periodo_principal"] = (periodo(at.inicio.dt.hour).groupby(at.user_id)
                              .agg(lambda s: s.value_counts().index[0]).reindex(b.index))
    b["duracao_mediana_min"] = g.duracao_min.median().reindex(b.index)
    b["pct_com_companhia"] = at.treino_com.fillna("").ne("").groupby(at.user_id).mean().reindex(b.index)
    b["pct_treinos_relogio"] = at.origem.ne("app").groupby(at.user_id).mean().reindex(b.index)

    # ---- rede ----
    am = X["am"][X["am"].desde < ref]
    b["seguidores"] = am.groupby("seguido_id").size().reindex(b.index).fillna(0).astype(int)
    b["seguindo"] = am.groupby("seguidor_id").size().reindex(b.index).fillna(0).astype(int)

    cols = [c for grupo in GRUPOS.values() for c in grupo]
    assert not {"y", "valor_mes"} & set(b.columns), "a base descritiva não leva rótulo nem valor"
    return b[cols]
