"""Customer Segmentation Report da entrega final em .docx: assinantes → segmentos → leitura de risco.

Uso (na raiz do projeto, depois de entrega/dados.py):  python src/entrega/relatorio.py
Grava saidas/entrega_final/Vitaliza_G10_Relatorio_Segmentacao.docx. O PDF sai pelo Word (Salvar como PDF).
Todo número vem de saidas/entrega_final/numeros_entrega.json, conferido por entrega/dados.py.
"""
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import DATA, ENTREGA, GRUPO, INTEGRANTES, REPO, br, carregar, inteiro, n_decisoes, png, sinal  # noqa: E402

SAIDA = ENTREGA / "Vitaliza_G10_Relatorio_Segmentacao.docx"
TINTA, TINTA_2, BRANCO = RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66), RGBColor(0xFF, 0xFF, 0xFF)
ORDEM = ["Rua · constante", "Vídeo · constante", "Chegando", "Rua · quase parou", "Sem treino no trimestre"]
COR = dict(zip(ORDEM, ["257DE0", "F47230", "00B894", "EE7FAC", "B5B5B5"]))
TEXTO_CAB = {s: (TINTA if s in ("Rua · quase parou", "Sem treino no trimestre") else BRANCO) for s in ORDEM}
PERSONA = {"Rua · constante": "Quem corre com rotina", "Vídeo · constante": "Quem treina em casa",
           "Chegando": "Quem está chegando", "Rua · quase parou": "Quem corria e desacelerou",
           "Sem treino no trimestre": "Quem paga e não treina"}
FUNDO = "F4F4F2"
CONTEXTO = {}  # linha "Plano, canal e relógio" de cada cartão, preenchida em main()

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin = sec.right_margin = Cm(2.0)
sec.top_margin = sec.bottom_margin = Cm(1.7)
normal = doc.styles["Normal"]
normal.font.name, normal.font.size, normal.font.color.rgb = "Calibri", Pt(10.5), TINTA
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.paragraph_format.space_after, normal.paragraph_format.line_spacing = Pt(4), 1.1
for nome, tam, antes in [("Heading 1", 15, 12), ("Heading 2", 12, 8), ("Title", 22, 0)]:
    st = doc.styles[nome]
    st.font.name, st.font.size, st.font.bold, st.font.color.rgb = "Calibri", Pt(tam), True, TINTA
    st.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
    st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(antes), Pt(4)
    st.paragraph_format.keep_with_next = True


def sombrear(celula, cor):
    shd = OxmlElement("w:shd")
    for k, v in [("w:val", "clear"), ("w:color", "auto"), ("w:fill", cor)]:
        shd.set(qn(k), v)
    celula._tc.get_or_add_tcPr().append(shd)


def margens(tabela, cm=0.12):
    mar = OxmlElement("w:tblCellMar")
    for lado in ["top", "bottom", "left", "right"]:
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:w"), str(int(cm * 567)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tabela._tbl.tblPr.append(mar)


def sem_bordas(tabela):
    b = OxmlElement("w:tblBorders")
    for lado in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "nil")
        b.append(el)
    tabela._tbl.tblPr.append(b)


def p(texto="", negrito=None, tam=None, cor=None, italico=False, depois=None, centro=False):
    par = doc.add_paragraph()
    if negrito:
        r = par.add_run(negrito)
        r.bold = True
        if tam:
            r.font.size = Pt(tam)
    r = par.add_run(texto)
    r.italic = italico
    if tam:
        r.font.size = Pt(tam)
    if cor:
        r.font.color.rgb = cor
    if depois is not None:
        par.paragraph_format.space_after = Pt(depois)
    if centro:
        par.alignment = 1
    return par


def nota(texto):
    return p(texto, tam=8.5, cor=TINTA_2, italico=True, depois=6)


def bullet(texto, negrito=None):
    par = doc.add_paragraph(style="List Bullet")
    if negrito:
        par.add_run(negrito).bold = True
    par.add_run(texto)
    par.paragraph_format.space_after = Pt(2)


def tabela(cab, linhas, larguras, tam=9):
    t = doc.add_table(rows=1, cols=len(cab))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    margens(t, 0.1)
    for i, txt in enumerate(cab):
        c = t.rows[0].cells[i]
        r = c.paragraphs[0].add_run(txt)
        r.bold, r.font.size, r.font.color.rgb = True, Pt(tam), BRANCO
        sombrear(c, "2E2E2B")
    for linha in linhas:
        cells = t.add_row().cells
        for i, txt in enumerate(linha):
            r = cells[i].paragraphs[0].add_run(txt[0] if isinstance(txt, tuple) else str(txt))
            r.bold = isinstance(txt, tuple)
            r.font.size = Pt(tam)
            cells[i].paragraphs[0].paragraph_format.space_after = Pt(0)
    for linha in t.rows:
        for i, w in enumerate(larguras):
            linha.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def figura(chave, nome, largura, legenda):
    doc.add_picture(str(png(chave, nome)), width=Cm(largura))
    doc.paragraphs[-1].alignment = 1
    p(legenda, tam=8.5, cor=TINTA_2, italico=True, depois=6, centro=True)


def lado_a_lado(a, b, leg_a, leg_b, larg=8.3):
    t = doc.add_table(rows=2, cols=2)
    sem_bordas(t)
    for i, ((chave, arq), leg) in enumerate([(a, leg_a), (b, leg_b)]):
        c = t.rows[0].cells[i]
        c.paragraphs[0].add_run().add_picture(str(png(chave, arq)), width=Cm(larg))
        c.paragraphs[0].alignment = 1
        r = t.rows[1].cells[i].paragraphs[0].add_run(leg)
        r.italic, r.font.size, r.font.color.rgb = True, Pt(8.5), TINTA_2
        t.rows[1].cells[i].paragraphs[0].alignment = 1
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def cartao(seg, titulo, numeros, campos):
    campos = campos[:1] + [("Plano, canal e relógio", CONTEXTO[seg])] + campos[1:]
    t = doc.add_table(rows=1 + len(campos), cols=2)
    sem_bordas(t)
    margens(t, 0.16)
    cab = t.rows[0].cells[0].merge(t.rows[0].cells[1])
    sombrear(cab, COR[seg])
    r = cab.paragraphs[0].add_run(titulo)
    r.bold, r.font.size, r.font.color.rgb = True, Pt(12.5), TEXTO_CAB[seg]
    r = cab.add_paragraph().add_run(numeros)
    r.font.size, r.font.color.rgb = Pt(9.5), TEXTO_CAB[seg]
    for i, (rot, txt) in enumerate(campos, start=1):
        a, b = t.rows[i].cells
        sombrear(a, FUNDO)
        sombrear(b, "FFFFFF")
        ra = a.paragraphs[0].add_run(rot)
        ra.bold, ra.font.size = True, Pt(9.5)
        b.paragraphs[0].add_run(txt).font.size = Pt(9.5)
        a.paragraphs[0].paragraph_format.space_after = b.paragraphs[0].paragraph_format.space_after = Pt(0)
    for k, linha in enumerate(t.rows):
        linha.cells[0].width, linha.cells[1].width = Cm(3.0), Cm(14.0)
        linha._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        if k < len(t.rows) - 1:
            for c in linha.cells:
                for par in c.paragraphs:
                    par.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def main():
    n = carregar()
    eda, seg, car, rec = n["eda"], n["segmentacao"], n["caracterizacao"], n["recontagem"]
    tam = {s["segmento"]: s for s in seg["segmentos"]}
    med, mod, dec = car["medianas"], car["modalidade_pct"], car["declaracoes_pp"]
    sai, ren, val = car["saida_60d_pct"], car["anual_saida_na_renovacao_pct"], car["valor"]
    camp = {(c["segmento"], c["plano"], c["tratamento"]): c for c in car["campanha"]}
    k = {x["k"]: x for x in seg["avaliacao_k"]}
    rel = {r["relogio"]: r for r in rec["frequencia_por_relogio"]}
    cam = rec["camada_anual"]
    N = eda["assinantes"]
    pct = lambda s: br(100 * tam[s]["assinantes"] / N, 0)
    risco_rec = (val["Rua · quase parou"]["pct_receita"] + val["Sem treino no trimestre"]["pct_receita"],
                 val["Rua · quase parou"]["pct_da_receita_perdida"] + val["Sem treino no trimestre"]["pct_da_receita_perdida"])
    sem = camp[("Sem treino no trimestre", "anual", "desafio")], camp[("Sem treino no trimestre", "anual", "conteudo")]
    g = car["gatilho"]
    pf, anual = n["perfil"], seg["pct_anual_por_segmento"]
    loja = lambda s: pf["cobrança · app_store"][s] + pf["cobrança · google_play"][s]
    relogio = lambda s: 100 - pf["relógio · nenhum"][s]
    for s in ORDEM:
        CONTEXTO[s] = (f"{br(anual[s], 0)}% no anual (base {br(seg['pct_anual_base'], 0)}%) · {br(loja(s), 0)}% pagam pela loja "
                       f"do celular (base {br(loja('base'), 0)}%) · {br(relogio(s), 0)}% com Garmin ou Apple Watch (base "
                       f"{br(relogio('base'), 0)}%) · {br(pf['região · Sudeste'][s], 0)}% no Sudeste (base {br(pf['região · Sudeste']['base'], 0)}%).")

    # ---------------------------------------------------------------- capa e resumo
    doc.add_paragraph(style="Title").add_run("Quem são os assinantes da Vitaliza e como agir com cada grupo")
    p(f"Customer Segmentation Report · entrega final (revisão da semana 5) · {GRUPO} · {DATA}", tam=10, cor=TINTA_2, depois=1)
    p(" · ".join(INTEGRANTES), tam=10, depois=10)

    doc.add_heading("Resumo executivo", level=1)
    p(f"Em 30/09/2026 a Vitaliza tinha {inteiro(N)} assinantes pagantes, {br(eda['anual_pct'], 0)}% no plano anual. A base é adulta "
      f"(mediana de {br(eda['idade_mediana'], 0)} anos), dividida entre homens e mulheres e concentrada no Sudeste "
      f"({br(eda['regiao_pct']['Sudeste'], 0)}%). Metade treina mais de {br(eda['treinos_mes_mediana'])} vezes por mês, e "
      f"{br(100 - eda['relogio_pct']['nenhum'], 0)}% registram treinos com Garmin ou Apple Watch.")
    p("Quem a pessoa é (idade, sexo, região) quase não muda entre os grupos. O que separa os assinantes é o jeito de usar o "
      "app: quanto treina, se treina na rua ou em vídeo, e há quanto tempo assina. Por esses três comportamentos, eles se "
      "dividem em quatro segmentos, mais um grupo à parte de quem não treinou no trimestre:", depois=2)
    for s, desc in [
        ("Rua · constante", f"corre, caminha ou pedala cerca de 3 vezes por semana ({pct('Rua · constante')}% da base)."),
        ("Vídeo · constante", f"treina funcional/HIIT e força em vídeo, com regularidade ({pct('Vídeo · constante')}%)."),
        ("Chegando", f"está nos primeiros meses e treina cerca de um terço do que pretendia ({pct('Chegando')}%)."),
        ("Rua · quase parou", f"treinava na rua e caiu para 1 a 2 treinos por mês ({pct('Rua · quase parou')}%)."),
        ("Sem treino no trimestre", f"paga, quase sempre o anual, e não treinou de julho a setembro ({pct('Sem treino no trimestre')}%)."),
    ]:
        bullet(" " + desc, f"{PERSONA[s]} ({s}):")
    p(f"Só depois de descrever as pessoas olhamos a saída. Quem quase parou ou não treina é {br(risco_rec[0], 0)}% da receita, mas "
      f"{br(risco_rec[1], 0)}% da receita que saiu em 60 dias. No anual, a saída se decide na renovação: entre quem renovava, não "
      f"renovaram {br(ren['Rua · quase parou'], 0)}% de quem quase parou e {br(ren['Vídeo · constante'], 0)}% de quem treina em casa. "
      f"A campanha sorteada de agosto mostra que a ação certa muda por grupo: o cupom segurou mensais, e contatar quem não treina "
      f"fez {sinal(sem[0]['efeito_pp'], 0)} a {sinal(sem[1]['efeito_pp'], 0)} pontos a mais desligarem a renovação.", depois=2)

    # ---------------------------------------------------------------- 1. base
    doc.add_heading("1. A base e como ela foi preparada", level=1)
    p(f"População: assinantes pagantes ativos no fim de 30/09/2026, a data de corte do case, sem as 60 contas internas da empresa. "
      "A base descreve as pessoas: não tem o rótulo de quem saiu nem o valor pago. A saída e o valor entram só na seção 5.")
    linhas = [(c["item"], c["enunciado"].replace(".0", ""), c["reconstruido"].replace(".0", "")) for c in n["enunciado"]
              if c["item"] in {"ativos no início de jan/2025", "abril/2026: perdas", "setembro/2026: ativos no início",
                               "ativos em 30/09/2026 (fim do dia)", "fins de assinatura jun-set/2026"}]
    tabela(["Conferência com o enunciado", "Enunciado", "Reconstruído"], linhas, [9.5, 3.7, 3.8])
    nota(f"{sum(float(c['diferenca']) == 0 for c in n['enunciado'])} de {len(n['enunciado'])} números do enunciado batem "
         "exatamente (saidas/conferencia_enunciado.csv).")
    p("A correção mais importante foi a contagem de treinos. Na semana 5, a frequência vinha só do app, e quem treina com "
      "relógio parecia não treinar. Com todas as origens (app, Garmin e Apple Watch), corrigindo o fuso do Garmin e juntando as "
      "cópias relógio + app:", depois=2)
    bullet(f" de {br(rel['garmin']['antes'])} para {br(rel['garmin']['depois'])} treinos por mês (mediana); com Apple Watch, de "
           f"{br(rel['apple_watch']['antes'])} para {br(rel['apple_watch']['depois'])}.", "Quem usa Garmin:")
    bullet(f" de {inteiro(cam['pouco_uso_antes'])} para {inteiro(cam['pouco_uso_depois'])}: {inteiro(cam['viraram_ativos'])} treinavam "
           "com relógio e eram contados como parados.", "Anuais com pouco uso:")
    p(f"Cada decisão de limpeza está em decisoes.md ({n_decisoes()} decisões, com motivo, critério e linhas afetadas) e o "
      "passo a passo em docs/preparacao.md.", tam=9.5)

    # ---------------------------------------------------------------- 2. quem são
    doc.add_heading("2. Quem são os assinantes", level=1)
    figura("eda", "04_como_treina", 16, "Fig. 1. Como os assinantes treinam de julho a setembro de 2026, com todas as origens.")
    lado_a_lado(("eda", "02_como_chegou"), ("eda", "03_o_que_declarou"),
                "Fig. 2. Como chegaram: canal de aquisição, cobrança e tempo de casa.",
                "Fig. 3. O que declararam ao entrar: objetivo, nível e dias pretendidos.")
    for neg, txt in [
        ("Treino: ", f"corrida é a modalidade principal de {br(eda['modalidade_pct']['corrida'], 0)}%, funcional/HIIT de "
                     f"{br(eda['modalidade_pct']['funcional/hiit'], 0)}%; quase todos treinam de manhã ou à noite "
                     f"(só {br(eda['periodo_pct']['tarde'], 0)}% à tarde)."),
        ("Ambiente: ", f"o app tem dois públicos: {br(eda['ar_livre_ate20_pct'], 0)}% treinam quase só em vídeo e "
                       f"{br(eda['ar_livre_60mais_pct'], 0)}% quase só na rua."),
        ("Promessa e prática: ", f"{br(eda['treina_menos_que_declarou_pct'], 0)}% treinam menos do que disseram que treinariam ao "
                                 "entrar; quem pretendia 7 dias por semana faz cerca de 20 treinos por mês."),
        ("Chegada: ", f"{br(eda['aquisicao_pct']['organico'], 0)}% chegaram sozinhos (orgânico); metade assina há menos de "
                      f"{br(eda['meses_casa_mediana'], 0)} meses."),
    ]:
        bullet(txt, neg)
    nota("A exploração completa, com a distribuição de cada variável, está em notebooks/eda.ipynb e docs/exploracao.md.")

    # ---------------------------------------------------------------- 3. como formamos
    doc.add_heading("3. Como formamos os segmentos", level=1)
    p("Os grupos foram formados por um algoritmo de agrupamento (K-Means), que junta assinantes parecidos sem saber quem saiu "
      "nem quanto paga. Ele usou só três comportamentos: treinos por mês, % dos treinos ao ar livre e meses de casa. O plano e a "
      "data de renovação ficaram de fora de propósito: dizem quando agir, não quem é a pessoa. Na semana 5, o plano entrava no "
      "agrupamento e os grupos saíam divididos por plano.")
    p("Para escolher quantos grupos usar, testamos de 2 a 8, com três perguntas:", depois=2)
    tabela(["Pergunta", "O que medimos", "Resultado"], [
        ("Os grupos se repetem?", "Rodar de novo com 80% dos assinantes, 10 vezes, e ver se as mesmas pessoas caem juntas (0 a 1)",
         f"Só com 3, 4 ou 5 grupos (≥ {br(min(k[3]['ari_min'], k[4]['ari_min'], k[5]['ari_min']), 2)}). Com 6, cai para {br(k[6]['ari_min'], 2)} no pior caso"),
        ("Os grupos são distintos?", "Quanto cada pessoa está mais perto do próprio grupo do que do vizinho (−1 a 1)",
         f"Perto de 0,33 em todos; o maior entre 3 e 5 é o de 4 grupos ({br(k[4]['silhueta'], 3)})"),
        ("Vale ter mais um grupo?", "Quanto a distância dentro dos grupos cai a cada grupo a mais",
         f"Cai {br(-k[3]['queda_inercia_pct'], 0)}% e {br(-k[4]['queda_inercia_pct'], 0)}% até 4; depois, {br(-k[5]['queda_inercia_pct'], 0)}% ou menos"),
        ("Cada grupo pede uma ação diferente?", "Leitura de negócio",
         "Com 3, quem quase parou se mistura com quem chegou; com 5, quem chega se divide em rua e vídeo, com a mesma ação"),
    ], [3.5, 7.5, 6.0], tam=8.5)
    p("Escolhemos 4 grupos: é a opção estável com grupos mais distintos e a menor que separa quem está desistindo de quem está "
      "começando. Os grupos não têm fronteira nítida (o comportamento varia de forma contínua), mas são estáveis: rodando de novo, "
      f"praticamente as mesmas pessoas caem nos mesmos grupos. Quem não treinou no trimestre ({inteiro(seg['sem_treino'])}) ficou à "
      "parte, porque para essas pessoas as medidas de treino não existem.")
    lado_a_lado(("seg", "03_plano"), ("seg", "04_calendario"),
                "Fig. 4. Os quatro grupos têm anuais e mensais: o plano não define os grupos.",
                f"Fig. 5. De 31/07 para 30/09, {br(seg['calendario']['mesmo_segmento_pct'], 0)}% ficam no mesmo segmento: os grupos não "
                "mudam com o calendário.")
    nota("Detalhes técnicos em docs/segmentacao.md e notebooks/segmentacao.ipynb.")

    # ---------------------------------------------------------------- 4. personas
    doc.add_heading("4. Os segmentos: quem são as pessoas", level=1)
    figura("seg", "02_segmentos", 16.5, "Fig. 6. Tamanho de cada segmento e as três medidas que o formam.")
    p("Os cartões descrevem as pessoas e o que muda para produto, conteúdo e comunicação. Não falam de saída: ela entra na seção 5. "
      "Plano, canal de cobrança, relógio e região ficam perto da base em quase todos os grupos: o que separa as pessoas é "
      "como treinam. A exceção é o plano: quem está chegando é mais mensal, e quem desacelerou ou não treina é quase todo "
      "anual (no mensal, quem para de treinar cancela).",
      depois=6)
    m = lambda s, c, d=1: br(med[s][c], d)
    cartao("Rua · constante", f"{PERSONA['Rua · constante']} · Rua · constante",
           f"{inteiro(tam['Rua · constante']['assinantes'])} assinantes ({pct('Rua · constante')}%) · {m('Rua · constante', 'treinos por mês', 0)} treinos por mês · {m('Rua · constante', 'meses de casa', 0)} meses de casa", [
               ("Como treina", f"Corrida ({br(mod['Rua · constante']['corrida'], 0)}%), caminhada e pedal, quase tudo ao ar livre; faz {br(100 * med['Rua · constante']['treinos reais ÷ pretendidos'], 0)}% do que pretendia."),
               ("O que declarou", f"Pretendia {m('Rua · constante', 'dias por semana pretendidos', 0)} dias por semana, o maior entre os grupos; performance um pouco acima da base."),
               ("Produto", "Planilhas de prova e de evolução; integração com o relógio."),
               ("Conteúdo", "Treinos de ritmo, provas, metas de distância."),
               ("Comunicação", "Celebrar marcas (distância, sequência); convite a desafios."),
           ])
    cartao("Vídeo · constante", f"{PERSONA['Vídeo · constante']} · Vídeo · constante",
           f"{inteiro(tam['Vídeo · constante']['assinantes'])} assinantes ({pct('Vídeo · constante')}%) · {m('Vídeo · constante', 'treinos por mês')} treinos por mês · {m('Vídeo · constante', 'meses de casa', 0)} meses de casa", [
               ("Como treina", f"Funcional/HIIT ({br(mod['Vídeo · constante']['funcional/hiit'], 0)}%) e força ({br(mod['Vídeo · constante']['forca'], 0)}%) em vídeo, de manhã ou à noite."),
               ("O que declarou", f"Mais saúde ({sinal(dec['objetivo declarado · saúde']['Vídeo · constante'], 0)} pontos contra a base) e menos performance ou evento com data ({sinal(dec['objetivo declarado · performance']['Vídeo · constante'], 0)} e {sinal(dec['objetivo declarado · evento com data']['Vídeo · constante'], 0)})."),
               ("Produto", "Catálogo variado e programas de várias semanas."),
               ("Conteúdo", "Aulas novas, força e mobilidade; aulas curtas para a noite."),
               ("Comunicação", "Novidades do catálogo; lembrete no horário de costume."),
           ])
    cartao("Chegando", f"{PERSONA['Chegando']} · Chegando",
           f"{inteiro(tam['Chegando']['assinantes'])} assinantes ({pct('Chegando')}%) · {m('Chegando', 'treinos por mês')} treinos por mês · {m('Chegando', 'meses de casa')} mês de casa", [
               ("Como treina", f"Dois terços na rua, um terço em vídeo; faz {br(100 * med['Chegando']['treinos reais ÷ pretendidos'], 0)}% do que pretendia; metade ainda não tem nenhum seguidor no app."),
               ("Como chegou", f"Mais por influenciador que os outros grupos ({sinal(dec['aquisição · influenciador']['Chegando'], 0)} pontos contra a base)."),
               ("Produto", "Primeiras semanas guiadas, com uma meta realista, menor do que a declarada."),
               ("Conteúdo", "Plano de início; conteúdo dos influenciadores que trouxeram a pessoa."),
               ("Comunicação", "Acompanhar as primeiras semanas; ajustar a meta ao que a pessoa consegue."),
           ])
    cartao("Rua · quase parou", f"{PERSONA['Rua · quase parou']} · Rua · quase parou",
           f"{inteiro(tam['Rua · quase parou']['assinantes'])} assinantes ({pct('Rua · quase parou')}%) · {m('Rua · quase parou', 'treinos por mês')} treinos por mês · {m('Rua · quase parou', 'meses de casa', 0)} meses de casa", [
               ("Como treina", f"Corrida e caminhada, mas só 1 a 2 vezes por mês: {br(100 * med['Rua · quase parou']['treinos reais ÷ pretendidos'], 0)}% do que pretendia; treina mais de manhã que a base ({sinal(dec['horário principal · manhã']['Rua · quase parou'], 0)} pontos)."),
               ("O que declarou", f"Mais gente que entrou por um evento com data, como uma prova ({sinal(dec['objetivo declarado · evento com data']['Rua · quase parou'], 0)} pontos)."),
               ("Produto", "Plano de retomada curto e gradual."),
               ("Conteúdo", "Treinos curtos para voltar; o próximo evento como objetivo."),
               ("Comunicação", "Convite para retomar, sem cobrança; sugerir um novo objetivo com data."),
           ])
    cartao("Sem treino no trimestre", f"{PERSONA['Sem treino no trimestre']} · Sem treino no trimestre",
           f"{inteiro(tam['Sem treino no trimestre']['assinantes'])} assinantes ({pct('Sem treino no trimestre')}%) · nenhum treino de julho a setembro · {m('Sem treino no trimestre', 'meses de casa', 0)} meses de casa", [
               ("Quem é", f"Quase todos no anual ({inteiro(eda['sem_treino_por_plano']['anual'])} de {inteiro(eda['sem_treino'])}): no mensal, quem para de treinar cancela."),
               ("O que declarou", f"Mais gente que entrou por um evento com data ({sinal(dec['objetivo declarado · evento com data']['Sem treino no trimestre'], 0)} pontos)."),
               ("Comunicação", "Não contatar perto da renovação (seção 6)."),
           ])

    # ---------------------------------------------------------------- 5. risco e valor
    doc.add_heading("5. Só agora: saída e valor de cada segmento", level=1)
    p("A saída é medida em quem estava ativo em 31/07/2026 e saiu até 29/09/2026 (60 dias), classificado pelo mesmo modelo. "
      "Em 30/09 ainda não se sabe quem vai sair. O anual só sai na renovação, por isso ele aparece também entre quem renovava.")
    tabela(["Segmento", "Saída em 60 dias · mensal", "Anual: não renovou", "% da receita", "% da receita que saiu"],
           [((s,), f"{br(sai['por_plano'][s]['mensal'])}%" if sai["n_por_plano"][s].get("mensal", 0) >= 100 else "—",
             f"{br(ren[s], 0)}%" if ren[s] == ren[s] else "—", f"{br(val[s]['pct_receita'], 0)}%",
             f"{br(val[s]['pct_da_receita_perdida'], 0)}%") for s in ORDEM],
           [4.6, 3.4, 3.0, 2.8, 3.2], tam=8.5)
    nota(f"Receita líquida mensal de 30/09: R$ {inteiro(car['receita_mensal_total'] / 1000)} mil (preço menos a taxa do canal). "
         f"Na base, {br(sai['base'])}% saíram em 60 dias. \"—\": menos de 100 assinantes, ou nenhum anual renovando na janela.")
    for neg, txt in [
        ("Quem quase parou ou não treina ", f"é {br(risco_rec[0], 0)}% da receita, mas {br(risco_rec[1], 0)}% da receita que saiu."),
        ("Quem treina em casa ", f"é o grupo de maior receita ({br(val['Vídeo · constante']['pct_receita'], 0)}%) e, no anual, "
                                 f"{br(ren['Vídeo · constante'], 0)}% não renovaram, apesar de treinarem com regularidade. É o ponto a "
                                 "investigar no modelo de churn e no plano da semana 10."),
        ("Quem está chegando no mensal ", f"sai mais ({br(sai['por_plano']['Chegando']['mensal'], 0)}% em 60 dias): as primeiras "
                                         "semanas são o momento de agir."),
    ]:
        bullet(txt, neg)

    # ---------------------------------------------------------------- 6. quando agir
    doc.add_heading("6. A campanha de agosto e quando agir", level=1)
    figura("car", "05_campanha", 14, "Fig. 7. Efeito de cada ação da campanha sorteada de agosto, por segmento, contra o controle "
                                     "(intervalo de 95%). Azul reduz, laranja aumenta, cinza sem efeito claro.")
    rq = g["Rua · quase parou"]
    tabela(["Segmento", "Quando", "O que os dados apoiam"], [
        (("Quem corre com rotina",), "mensal: todo mês · anual: 60 dias antes da renovação", "Mensal: cupom. Anual: nada sólido (só o desafio, com efeito frágil); manter o produto"),
        (("Quem treina em casa",), "mensal: todo mês · anual: 60 dias antes", "Mensal: cupom ou desafio. Anual: investigar por que um terço não renova"),
        (("Quem está chegando",), "primeiras semanas", "Mensal: cupom ou desafio. Anual: desafio. Meta realista no começo"),
        (("Quem corria e desacelerou",), "assim que começa a desacelerar",
         f"Na janela de 60 dias, {inteiro(rq['desses, já desligaram a renovação'])} dos {inteiro(rq['renovam até 29/11'])} anuais que renovam "
         "até 29/11 já desligaram a renovação. Nenhuma oferta teve efeito; testar retomada mais cedo, com controle"),
        (("Quem paga e não treina",), "—", f"Não contatar perto da renovação: o contato aumentou de {br(sem[0]['efeito_pp'], 0)} a {br(sem[1]['efeito_pp'], 0)} pontos quem desligou"),
    ], [3.8, 4.2, 9.0], tam=8.5)
    p("A regra \"não contatar\" da semana 5 (anual com pouco uso) tem apoio nos dados só para quem não treinou no trimestre. "
      "A proposta é mantê-la só para esse grupo; a decisão é do grupo e está registrada no decisoes.md.")

    # ---------------------------------------------------------------- 7. próximos passos
    doc.add_heading("7. Próximos passos: da segmentação à ação (semana 10)", level=1)
    for neg, txt in [
        ("Modelo de churn: ", "o risco de cada assinante dentro do seu segmento, com a contagem de treinos corrigida."),
        ("Limite de risco: ", "a partir de que risco a Vitaliza age, escolhido pelo custo de errar para cada lado."),
        ("Recomendação: ", "a ação de cada segmento (tabela acima) para quem passar do limite, no momento certo."),
        ("Mensagem do app: ", "gerada com o segmento, o risco e o comportamento de cada pessoa."),
        ("Acompanhamento: ", "saída por segmento contra um grupo de controle, retorno sobre o custo da ação e o limite do CRM."),
    ]:
        bullet(txt, neg)

    # ---------------------------------------------------------------- 8. limitações
    doc.add_heading("8. Limitações", level=1)
    for neg, txt in [
        ("Associação, não causa. ", "Só a campanha sorteada mede efeito. São 24 comparações: efeitos com o intervalo encostando no zero podem ser acaso."),
        ("Fronteiras suaves. ", "Os segmentos são estáveis, mas não têm fronteira nítida; quem está perto da fronteira pode mudar de grupo de um mês para outro."),
        ("Quem treina pouco em vídeo ", "não tem grupo próprio: fica em \"Quem treina em casa\" ou \"Quem está chegando\"."),
        ("Tempo de casa. ", "A entrada de assinantes salta no 3º trimestre de 2024, quando começa o registro de eventos. O salto está em todo o arquivo de assinaturas, não só nos ativos, então não é efeito da reconstrução; os dados não dizem se a empresa era menor antes ou se o arquivo guarda só parte desse histórico."),
        ("Motivo da saída. ", "A maior parte das saídas não tem motivo registrado."),
    ]:
        bullet(txt, neg)

    doc.add_heading("Anexo · Conferência dos totais", level=2)
    p("Todo número deste relatório vem de um só arquivo (saidas/entrega_final/numeros_entrega.json), e o script que o monta para "
      "se algum total não for a soma das partes. Contagens têm de bater exatamente; na receita, a diferença de até R$ 1 vem "
      "do arredondamento de cada segmento em reais:", tam=9.5)
    tabela(["Conferência", "Total", "Soma das partes"],
           [(c["conferencia"], inteiro(c["total"]), inteiro(c["soma_das_partes"])) for c in n["conferencias"]], [10.5, 3.2, 3.3], tam=8)

    doc.add_heading("Anexo · Como reproduzir", level=2)
    p(f"Repositório {REPO}, branch main (os dados brutos não vão para o Git). Na raiz do projeto: src/build_base_30set.py, "
      "src/build_eda.py, src/build_segmentacao.py, src/build_caracterizacao.py e, para este relatório, src/entrega/dados.py, "
      "relatorio.py e apresentacao.py. Documentos técnicos: docs/preparacao.md, docs/exploracao.md, docs/segmentacao.md e "
      "docs/caracterizacao.md.", tam=9.5)

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    doc.save(SAIDA)
    print("gravado:", SAIDA.relative_to(SAIDA.parents[2]))


if __name__ == "__main__":
    main()
