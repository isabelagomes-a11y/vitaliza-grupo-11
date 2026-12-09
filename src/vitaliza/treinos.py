"""Treinos de 2026 (atividades.parquet) limpos: tipos traduzidos, Garmin em horário de Brasília
e cópias relógio + app juntadas num treino só.

Por que existe: a frequência de treino da semana 5 vinha do uso_mensal.csv, que conta só os treinos
registrados no app. Quem treina com relógio (Garmin ou Apple Health) aparecia com menos treinos do
que fez. Aqui os treinos de todas as origens entram na mesma contagem, sem contar duas vezes o mesmo
treino. Decisões D-treinos-1 a D-treinos-4 no decisoes.md.
"""
import numpy as np
import pandas as pd

from .config import DADOS

TIPOS_EN = {"run": "corrida", "walk": "caminhada", "strength": "forca", "ride": "pedal"}
FUNCIONAL_HIIT = "funcional/hiit"
AR_LIVRE = ["corrida", "caminhada", "pedal"]
RELOGIO = ["garmin", "apple_health"]

# Critério de cópia: mesmo usuário, mesmo tipo, uma linha do relógio e outra do app,
# início com até 2 minutos de diferença (já em horário de Brasília) e duração com até 1 minuto
# de diferença. Com 3 minutos ou mais, a duração mediana já difere em mais de 10 minutos.
JANELA_MIN = 2
TOL_DURACAO_MIN = 1.0


def limpar_atividades(at: pd.DataFrame | None = None, verbose: bool = True) -> pd.DataFrame:
    """Uma linha por treino, com `inicio` em horário de Brasília para todas as origens.

    Colunas novas: `inicio_original` (como veio da origem), `copia_app` (1 quando uma cópia do app
    foi juntada a este treino do relógio) e `registro_repetido` (quantos registros repetidos de
    qualquer origem foram juntados a este treino), `sobreposto` (1 quando o treino começa antes de
    terminar outro do mesmo tipo do mesmo usuário) e `sobreposto_qualquer_tipo` (idem, contra
    treinos de qualquer tipo). Os sobrepostos só são marcados: continuam na contagem.
    """
    if at is None:
        at = pd.read_parquet(DADOS / "atividades.parquet")
    at = at.copy()
    log = lambda *a: print(*a) if verbose else None
    log(f"treinos lidos: {len(at):,}")

    # D-treinos-1: tipos em inglês (vindos do relógio e de versões antigas) traduzidos
    n_en = at.tipo.isin(TIPOS_EN).sum()
    at["tipo"] = at.tipo.replace(TIPOS_EN)
    log(f"tipos em inglês traduzidos: {n_en:,}")

    # D-treinos-7: o relógio não tem "hiit" e grava esse treino como "funcional" (mesma duração
    # mediana, 32 min, e mesma FC, 141). Sem unificar, a modalidade depende da origem e a cópia
    # hiit (app) + funcional (relógio) do mesmo treino não é reconhecida. Vem antes das cópias.
    n_fh = at.tipo.isin(["hiit", "funcional"]).sum()
    at["tipo"] = at.tipo.replace({"hiit": FUNCIONAL_HIIT, "funcional": FUNCIONAL_HIIT})
    log(f"hiit e funcional unificados em '{FUNCIONAL_HIIT}': {n_fh:,}")

    # D-treinos-2: Garmin grava em UTC; Brasília = UTC - 3h
    at["inicio_original"] = pd.to_datetime(at.inicio)
    garmin = at.origem.eq("garmin")
    at["inicio"] = at.inicio_original - pd.to_timedelta(np.where(garmin, 3, 0), unit="h")
    log(f"horários do Garmin corrigidos (-3h): {garmin.sum():,}")

    # D-treinos-3: cópia relógio + app do mesmo treino
    s = at.sort_values(["user_id", "tipo", "inicio", "origem"], kind="stable")
    ant = s.shift(1)
    par = (
        (s.user_id == ant.user_id) & (s.tipo == ant.tipo)
        & ((s.inicio - ant.inicio).dt.total_seconds() / 60 <= JANELA_MIN)
        & ((s.duracao_min - ant.duracao_min).abs() <= TOL_DURACAO_MIN)
        & (((s.origem == "app") & ant.origem.isin(RELOGIO))
           | (s.origem.isin(RELOGIO) & (ant.origem == "app")))
    )
    # em cada par, o registro do app é o que sai; o do relógio fica (traz a frequência cardíaca)
    pos = np.flatnonzero(par.to_numpy())
    atual = s.index.to_numpy()[pos]
    anterior = s.index.to_numpy()[pos - 1]
    atual_e_app = s.origem.to_numpy()[pos] == "app"
    app_idx = np.where(atual_e_app, atual, anterior)
    rel_idx = np.where(atual_e_app, anterior, atual)
    # uma linha não pode ser juntada duas vezes (ex.: três registros seguidos)
    ok = ~pd.Index(app_idx).duplicated() & ~pd.Index(rel_idx).isin(app_idx)
    app_idx, rel_idx = app_idx[ok], rel_idx[ok]

    # companhia de treino marcada só no app passa para o registro do relógio
    com_app = at.loc[app_idx, "treino_com"].fillna("").to_numpy()
    com_rel = at.loc[rel_idx, "treino_com"].fillna("").to_numpy()
    at.loc[rel_idx, "treino_com"] = np.where(com_rel == "", com_app, com_rel)
    at["copia_app"] = 0
    at.loc[rel_idx, "copia_app"] = 1
    antes = len(at)
    at = at.drop(index=app_idx)
    log(f"cópias relógio + app juntadas: {len(app_idx):,} (linhas {antes:,} -> {len(at):,})")

    # D-treinos-5: registro repetido de qualquer origem (app + app, relógio + mesmo relógio e o que
    # sobrou de relógio + app em sequência de três). Mesmo critério de tempo e duração: a mesma pessoa
    # não faz dois treinos do mesmo tipo, com a mesma duração, começando no mesmo par de minutos.
    # Fica o primeiro registro; repete até não sobrar par (sequências de três ou mais).
    at["registro_repetido"] = 0
    antes, total = len(at), 0
    while True:
        s = at.sort_values(["user_id", "tipo", "inicio", "origem"], kind="stable")
        ant = s.shift(1)
        par = ((s.user_id == ant.user_id) & (s.tipo == ant.tipo)
               & ((s.inicio - ant.inicio).dt.total_seconds() / 60 <= JANELA_MIN)
               & ((s.duracao_min - ant.duracao_min).abs() <= TOL_DURACAO_MIN)).to_numpy()
        pos = np.flatnonzero(par)
        if len(pos) == 0:
            break
        sai, fica = s.index.to_numpy()[pos], s.index.to_numpy()[pos - 1]
        ok = ~pd.Index(fica).isin(sai)  # numa sequência, junta um par por rodada
        sai, fica = sai[ok], fica[ok]
        com_sai = at.loc[sai, "treino_com"].fillna("").to_numpy()
        com_fica = at.loc[fica, "treino_com"].fillna("").to_numpy()
        at.loc[fica, "treino_com"] = np.where(com_fica == "", com_sai, com_fica)
        at.loc[fica, "registro_repetido"] += 1
        at = at.drop(index=sai)
        total += len(sai)
    log(f"registros repetidos de qualquer origem juntados: {total:,} (linhas {antes:,} -> {len(at):,})")

    # D-treinos-6: treinos sobrepostos no tempo. Dois registros que a mesma pessoa não conseguiria
    # fazer (ex.: duas corridas começando às 12:01, de 41 e 69 min, com distâncias diferentes). Não
    # são cópias e não há como saber qual é o verdadeiro; o uso_mensal da empresa conta os dois.
    # Só MARCAR: o treino segue na contagem, e a decisão de juntar ou não fica para o grupo.
    for col, por in (("sobreposto", ["user_id", "tipo"]), ("sobreposto_qualquer_tipo", ["user_id"])):
        s = at.sort_values(por + ["inicio"], kind="stable")
        fim = s.inicio + pd.to_timedelta(s.duracao_min, unit="min")
        fim_ant = fim.groupby([s[c] for c in por]).cummax().groupby([s[c] for c in por]).shift(1)
        at[col] = (s.inicio < fim_ant).astype(int).reindex(at.index)
    log(f"treinos sobrepostos a outro do mesmo tipo (só marcados): {at.sobreposto.sum():,} "
        f"({at.sobreposto.mean():.1%}); a outro de qualquer tipo: {at.sobreposto_qualquer_tipo.sum():,}")
    log("treinos por origem depois da limpeza: " + str(at.origem.value_counts().to_dict()))
    return at.sort_values(["inicio", "user_id"], kind="stable").reset_index(drop=True)


def treinos_por_mes(at: pd.DataFrame, meses: list[str]) -> pd.DataFrame:
    """Treinos por usuário e mês (AAAA-MM), todas as origens; colunas = meses pedidos."""
    m = at.inicio.dt.strftime("%Y-%m")
    t = at[m.isin(meses)].assign(mes=m).pivot_table(
        index="user_id", columns="mes", values="atividade_id", aggfunc="size", fill_value=0)
    return t.reindex(columns=meses, fill_value=0)
