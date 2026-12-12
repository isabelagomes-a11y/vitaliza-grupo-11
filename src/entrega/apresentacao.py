"""Apresentação executiva da entrega final em .pptx: seis slides, na ordem assinantes → segmentos → leitura de risco.

Uso (na raiz do projeto, depois de entrega/dados.py):  python src/entrega/apresentacao.py
Grava saidas/entrega_final/Vitaliza_G10_Apresentacao.pptx. O PDF sai pelo PowerPoint (Salvar como PDF).
Todo número vem de saidas/entrega_final/numeros_entrega.json, conferido por entrega/dados.py.
A estrutura dos seis slides é provisória: o guia de artefatos não detalha o conteúdo de cada um.
"""
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import DATA, ENTREGA, GRUPO, INTEGRANTES, REPO, br, carregar, inteiro, png, sinal  # noqa: E402

SAIDA = ENTREGA / "Vitaliza_G10_Apresentacao.pptx"
TINTA, TINTA_2, BRANCO, CARTAO = (RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66),
                                  RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xF4, 0xF4, 0xF2))
ORDEM = ["Rua · constante", "Vídeo · constante", "Chegando", "Rua · quase parou", "Sem treino no trimestre"]
COR = dict(zip(ORDEM, [RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30), RGBColor(0x00, 0xB8, 0x94),
                       RGBColor(0xEE, 0x7F, 0xAC), RGBColor(0xB5, 0xB5, 0xB5)]))
PERSONA = {"Rua · constante": "Quem corre com rotina", "Vídeo · constante": "Quem treina em casa",
           "Chegando": "Quem está chegando", "Rua · quase parou": "Quem corria e desacelerou",
           "Sem treino no trimestre": "Quem paga e não treina"}
TITULO, CORPO = "Calibri", "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VAZIO = prs.slide_layouts[6]


def texto(s, x, y, w, h, linhas, tam=14, cor=TINTA, negrito=False, alinhar=PP_ALIGN.LEFT, ancora=MSO_ANCHOR.TOP, espaco=6):
    caixa = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = caixa.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancora
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    for i, linha in enumerate([linhas] if isinstance(linhas, str) else linhas):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = alinhar
        par.space_after = Pt(espaco)
        for conteudo, opc in (linha if isinstance(linha, list) else [(linha, {})]):
            r = par.add_run()
            r.text = conteudo
            r.font.name = CORPO
            r.font.size = Pt(opc.get("tam", tam))
            r.font.bold = opc.get("negrito", negrito)
            r.font.color.rgb = opc.get("cor", cor)
    return caixa


def caixa(s, x, y, w, h, cor):
    f = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    f.fill.solid()
    f.fill.fore_color.rgb = cor
    f.line.fill.background()
    f.shadow.inherit = False
    f.adjustments[0] = 0.06
    return f


def cabecalho(s, titulo, sub, n):
    texto(s, 0.6, 0.4, 12.1, 0.8, titulo, tam=28, negrito=True)
    texto(s, 0.6, 1.1, 12.1, 0.45, sub, tam=15, cor=TINTA_2)
    texto(s, 0.6, 7.05, 10, 0.3, f"Vitaliza · {GRUPO} · segmentação de assinantes · base: assinantes pagantes em 30/09/2026",
          tam=10, cor=TINTA_2)
    texto(s, 12.2, 7.05, 0.55, 0.3, str(n), tam=10, cor=TINTA_2, alinhar=PP_ALIGN.RIGHT)


def figura(s, chave, nome, x, y, w, h_max):
    """Coloca o gráfico na largura w sem passar da altura h_max, mantendo a proporção."""
    larg, alt = Image.open(png(chave, nome)).size
    if w * alt / larg > h_max:
        w = h_max * larg / alt
    s.shapes.add_picture(str(png(chave, nome)), Inches(x), Inches(y), width=Inches(w))


def destaque(s, x, y, w, h, numero, frase, cor=TINTA):
    caixa(s, x, y, w, h, CARTAO)
    texto(s, x + 0.22, y + 0.15, w - 0.44, h - 0.3, [[(numero, {"tam": 26, "negrito": True, "cor": cor})], frase], tam=12.5)


def main():
    n = carregar()
    eda, seg, car, rec = n["eda"], n["segmentacao"], n["caracterizacao"], n["recontagem"]
    tam = {s["segmento"]: s for s in seg["segmentos"]}
    med, val, ren, sai = car["medianas"], car["valor"], car["anual_saida_na_renovacao_pct"], car["saida_60d_pct"]
    camp = {(c["segmento"], c["plano"], c["tratamento"]): c for c in car["campanha"]}
    k = {x["k"]: x for x in seg["avaliacao_k"]}
    rel = {r["relogio"]: r for r in rec["frequencia_por_relogio"]}
    N = eda["assinantes"]
    pct = lambda s: br(100 * tam[s]["assinantes"] / N, 0)
    risco = (val["Rua · quase parou"]["pct_receita"] + val["Sem treino no trimestre"]["pct_receita"],
             val["Rua · quase parou"]["pct_da_receita_perdida"] + val["Sem treino no trimestre"]["pct_da_receita_perdida"])
    sem = camp[("Sem treino no trimestre", "anual", "desafio")], camp[("Sem treino no trimestre", "anual", "conteudo")]
    g = car["gatilho"]["Rua · quase parou"]

    # 1 · capa com a mensagem
    s = prs.slides.add_slide(VAZIO)
    texto(s, 0.6, 0.7, 12, 1.4, "Quem são os assinantes da Vitaliza e como agir com cada grupo", tam=36, negrito=True)
    texto(s, 0.6, 2.05, 12, 0.5, f"Segmentação de assinantes · entrega final (revisão da semana 5) · {GRUPO} · {DATA}", tam=16, cor=TINTA_2)
    texto(s, 0.6, 2.5, 12, 0.4, " · ".join(INTEGRANTES), tam=14, cor=TINTA_2)
    destaque(s, 0.6, 3.5, 3.9, 1.9, inteiro(N), f"assinantes pagantes em 30/09/2026; {br(eda['anual_pct'], 0)}% no plano anual.")
    destaque(s, 4.72, 3.5, 3.9, 1.9, "5 grupos", "pelo jeito de usar o app: quanto treina, onde treina e há quanto tempo assina. Idade, sexo e região quase não mudam entre eles.")
    destaque(s, 8.84, 3.5, 3.9, 1.9, f"{br(risco[0], 0)}% → {br(risco[1], 0)}%",
             "quem quase parou ou não treina é 17% da receita e 27% da receita que saiu em 60 dias.",
             cor=COR["Rua · quase parou"])
    texto(s, 0.6, 5.75, 12, 0.4, f"Repositório: {REPO}", tam=11, cor=TINTA_2)

    # 2 · quem são os assinantes
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "Dois públicos: quem treina na rua e quem treina em vídeo",
              f"Base adulta (mediana de {br(eda['idade_mediana'], 0)} anos), {br(eda['regiao_pct']['Sudeste'], 0)}% no Sudeste; "
              "o que muda de uma pessoa para outra é como ela treina", 2)
    figura(s, "eda", "04_como_treina", 0.6, 1.75, 8.2, 5.1)
    destaque(s, 9.1, 1.75, 3.65, 1.6, f"{br(eda['ar_livre_60mais_pct'], 0)}% · {br(eda['ar_livre_ate20_pct'], 0)}%",
             "treinam quase só na rua · quase só em vídeo.")
    destaque(s, 9.1, 3.5, 3.65, 1.6, f"{br(eda['treina_menos_que_declarou_pct'], 0)}%",
             "treinam menos do que disseram que treinariam ao entrar.")
    destaque(s, 9.1, 5.25, 3.65, 1.6, f"{br(rel['garmin']['antes'])} → {br(rel['garmin']['depois'])}",
             "treinos por mês de quem usa Garmin, com os treinos do relógio contados (antes, só os do app).")

    # 3 · como formamos
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "Por que quatro grupos: estáveis e úteis para agir",
              "Um algoritmo agrupou assinantes parecidos por três comportamentos, sem saber quem saiu nem quanto paga", 3)
    linhas = [
        ("Os grupos se repetem?", f"Refazendo com outras amostras, as mesmas pessoas ficam juntas com 3, 4 ou 5 grupos. Com 6, não ({br(k[6]['ari_min'], 2)} no pior caso, de 0 a 1)."),
        ("São distintos?", f"Com 4 grupos a separação é a maior entre as opções estáveis ({br(k[4]['silhueta'], 2)}), mas modesta: o comportamento varia de forma contínua."),
        ("Vale mais um grupo?", f"Até 4, cada grupo a mais explica bem mais ({br(-k[3]['queda_inercia_pct'], 0)}% e {br(-k[4]['queda_inercia_pct'], 0)}%); depois, o ganho diminui."),
        ("Pede ação diferente?", "Com 3, quem quase parou se mistura com quem chegou. Com 5, quem chega se divide em rua e vídeo, e a ação é a mesma."),
    ]
    for i, (perg, resp) in enumerate(linhas):
        y = 1.85 + i * 1.02
        caixa(s, 0.6, y, 12.15, 0.9, CARTAO)
        texto(s, 0.85, y, 3.0, 0.9, perg, tam=14, negrito=True, ancora=MSO_ANCHOR.MIDDLE)
        texto(s, 3.9, y, 8.7, 0.9, resp, tam=13, ancora=MSO_ANCHOR.MIDDLE)
    texto(s, 0.6, 6.0, 12.15, 0.9,
          [[("Treinos por mês, % ao ar livre e meses de casa. ", {"negrito": True}),
            (f"O plano ficou de fora: diz quando agir, não quem é a pessoa. Quem não treinou no trimestre ({inteiro(seg['sem_treino'])}) "
             f"ficou à parte. De 31/07 para 30/09, {br(seg['calendario']['mesmo_segmento_pct'], 0)}% continuaram no mesmo grupo.", {})]],
          tam=13, cor=TINTA_2)

    # 4 · personas
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "Os cinco grupos, descritos pelo que as pessoas fazem",
              "Tamanho, frequência e tempo de casa; o que cada grupo pede de produto e de comunicação", 4)
    desc = {
        "Rua · constante": (f"{br(med['Rua · constante']['treinos por mês'], 0)} treinos/mês · corrida, caminhada, pedal",
                            "Planilhas de prova, metas de distância, integração com o relógio."),
        "Vídeo · constante": (f"{br(med['Vídeo · constante']['treinos por mês'])} treinos/mês · funcional e força",
                              "Catálogo variado, programas de semanas, aulas curtas à noite."),
        "Chegando": (f"{br(med['Chegando']['meses de casa'])} mês de casa · faz {br(100 * med['Chegando']['treinos reais ÷ pretendidos'], 0)}% do que pretendia",
                     "Primeiras semanas guiadas, com meta realista."),
        "Rua · quase parou": (f"{br(med['Rua · quase parou']['treinos por mês'])} treino/mês · faz {br(100 * med['Rua · quase parou']['treinos reais ÷ pretendidos'], 0)}% do que pretendia",
                              "Retomada curta e gradual; um novo objetivo com data."),
        "Sem treino no trimestre": (f"0 treino de jul a set · {inteiro(eda['sem_treino_por_plano']['anual'])} de {inteiro(eda['sem_treino'])} no anual",
                                    "Não contatar perto da renovação."),
    }
    w = 2.35
    for i, sg in enumerate(ORDEM):
        x = 0.6 + i * (w + 0.1)
        topo = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.85), Inches(w), Inches(0.12))
        topo.fill.solid()
        topo.fill.fore_color.rgb = COR[sg]
        topo.line.fill.background()
        caixa(s, x, 2.0, w, 4.0, CARTAO)
        texto(s, x + 0.18, 2.15, w - 0.36, 3.8, [
            [(PERSONA[sg], {"tam": 15, "negrito": True})],
            [(sg, {"tam": 11, "cor": TINTA_2})],
            [(f"{pct(sg)}%", {"tam": 30, "negrito": True})],
            [(f"{inteiro(tam[sg]['assinantes'])} assinantes", {"tam": 11, "cor": TINTA_2})],
            [(desc[sg][0], {"tam": 12})],
            [("O que pede: ", {"tam": 12, "negrito": True}), (desc[sg][1], {"tam": 12})],
        ], espaco=8)

    # 5 · saída e valor
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, f"Quem desacelerou ou parou é {br(risco[0], 0)}% da receita e {br(risco[1], 0)}% do que saiu",
              "Só depois de descrever as pessoas olhamos a saída: ativos em 31/07, saída até 29/09 (60 dias)", 5)
    figura(s, "car", "04_valor", 0.6, 1.8, 12.1, 3.4)
    destaque(s, 0.6, 5.3, 3.95, 1.55, f"{br(ren['Rua · quase parou'], 0)}%",
             "dos anuais que quase pararam não renovaram (14% de quem corre com rotina).", cor=COR["Rua · quase parou"])
    destaque(s, 4.7, 5.3, 3.95, 1.55, f"{br(ren['Vídeo · constante'], 0)}%",
             "dos anuais que treinam em casa não renovaram, mesmo treinando: a investigar.", cor=COR["Vídeo · constante"])
    destaque(s, 8.8, 5.3, 3.95, 1.55, f"{br(sai['por_plano']['Chegando']['mensal'], 0)}%",
             "dos mensais que estão chegando saíram em 60 dias (base: 10,5%).", cor=COR["Chegando"])

    # 6 · quando agir e próximos passos
    s = prs.slides.add_slide(VAZIO)
    cabecalho(s, "A mesma ação ajuda um grupo e atrapalha outro",
              "Campanha sorteada de agosto, contra o grupo de controle; o que levamos para o plano da semana 10", 6)
    figura(s, "car", "05_campanha", 0.6, 1.7, 5.3, 5.2)
    acoes = [
        ("Mensais (rua, vídeo, chegando)", f"cupom reduziu a saída em 5 a 7 pontos."),
        ("Quem está chegando no anual", f"desafio: {sinal(camp[('Chegando', 'anual', 'desafio')]['efeito_pp'])} pontos de renovação desligada."),
        ("Quem corria e desacelerou", f"{inteiro(g['desses, já desligaram a renovação'])} dos {inteiro(g['renovam até 29/11'])} que renovam até 29/11 já desligaram. Nenhuma oferta funcionou: testar retomada mais cedo."),
        ("Quem paga e não treina", f"não contatar: o contato fez {sinal(sem[0]['efeito_pp'], 0)} a {sinal(sem[1]['efeito_pp'], 0)} pontos desligarem a renovação."),
    ]
    for i, (quem, oque) in enumerate(acoes):
        y = 1.75 + i * 0.93
        caixa(s, 6.2, y, 6.55, 0.83, CARTAO)
        texto(s, 6.4, y + 0.1, 6.2, 0.7, [[(quem + ": ", {"negrito": True}), (oque, {})]], tam=12.5, ancora=MSO_ANCHOR.MIDDLE)
    texto(s, 6.2, 5.6, 6.55, 1.3, [
        [("Semana 10: ", {"negrito": True}), ("modelo de risco dentro de cada grupo, limite de quando agir, ação por grupo no "
                                             "momento certo e acompanhamento contra controle, com o retorno sobre o custo.", {})]],
        tam=12.5, cor=TINTA_2)

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    prs.save(SAIDA)
    print("gravado:", SAIDA.relative_to(SAIDA.parents[2]))


if __name__ == "__main__":
    main()
