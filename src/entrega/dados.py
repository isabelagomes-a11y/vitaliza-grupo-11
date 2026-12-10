"""Junta os números da entrega final num só arquivo e confere que os totais batem com as partes.

Uso (na raiz do projeto, depois de build_eda.py, build_segmentacao.py e build_caracterizacao.py):
    python src/entrega/dados.py
Lê saidas/graficos_eda/numeros_eda.json, saidas/graficos_segmentacao/segmentacao.json,
saidas/graficos_caracterizacao/caracterizacao.json, saidas/recontagem_treinos/recontagem_treinos.json e
saidas/conferencia_enunciado.csv. Grava saidas/entrega_final/numeros_entrega.json.

Todo número do relatório e da apresentação vem deste arquivo. A conferência (pedido do Prof. Fabio: o total do
cartão A não batia com os subconjuntos) para o script se algum total não for a soma das partes.
"""
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import ENTREGA, NUMEROS, SAIDAS  # noqa: E402

ORDEM = ["Rua · constante", "Vídeo · constante", "Chegando", "Rua · quase parou", "Sem treino no trimestre"]


def ler(caminho):
    return json.loads((SAIDAS / caminho).read_text(encoding="utf-8"))


def perfil():
    """% de cada segmento e da base por categoria (plano de cobrança, relógio, região...), de perfil_diferencas.csv."""
    out = {}
    with open(SAIDAS / "graficos_caracterizacao" / "perfil_diferencas.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v = out.setdefault(f"{r['variavel']} · {r['categoria']}", {"base": float(r["pct_base"])})
            v[r["segmento"]] = float(r["pct_segmento"])
    return out


def conferir(n):
    """Cada total tem de ser a soma das partes. Devolve a lista de conferências feitas."""
    feitas = []

    def igual(nome, total, partes, tolerancia=0):
        # contagens têm de bater exatamente; em reais, cada segmento vem arredondado, então aceita até R$ 1
        assert math.isclose(total, sum(partes), abs_tol=tolerancia), f"{nome}: total {total} ≠ soma {sum(partes)}"
        feitas.append({"conferencia": nome, "total": total, "soma_das_partes": sum(partes)})

    seg, car = n["segmentacao"], n["caracterizacao"]
    tam = {s["segmento"]: s["assinantes"] for s in seg["segmentos"]}
    igual("assinantes de 30/09 = soma dos segmentos", n["eda"]["assinantes"], [tam[s] for s in ORDEM])
    igual("assinantes no K-Means + sem treino = base", n["eda"]["assinantes"], [seg["no_kmeans"], seg["sem_treino"]])
    igual("sem treino (EDA) = segmento sem treino", n["eda"]["sem_treino"], [tam["Sem treino no trimestre"]])
    igual("sem treino = anuais + mensais", n["eda"]["sem_treino"], list(n["eda"]["sem_treino_por_plano"].values()))
    g = car["gatilho"]
    igual("assinantes de 30/09 = anuais + mensais dos segmentos", n["eda"]["assinantes"],
          [g[s]["anuais"] + g[s]["mensais"] for s in ORDEM])
    for s in ORDEM:
        assert g[s]["desses, já desligaram a renovação"] <= g[s]["renovam até 29/11"] <= g[s]["anuais"], s
    igual("receita mensal = soma dos segmentos", car["receita_mensal_total"],
          [car["valor"][s]["receita_mensal_30set"] for s in ORDEM], tolerancia=1)
    igual("receita que saiu = soma dos segmentos", car["receita_perdida_total"],
          [car["valor"][s]["receita_mensal_que_saiu_em_60d_desde_31jul"] for s in ORDEM], tolerancia=1)
    igual("31/07: base = soma dos segmentos", sum(car["tamanho"]["31/07"].values()), [car["tamanho"]["31/07"][s] for s in ORDEM])
    for s in ORDEM:
        npp = car["saida_60d_pct"]["n_por_plano"][s]
        igual(f"31/07 · {s}: anual + mensal", car["tamanho"]["31/07"][s], [npp.get("anual", 0), npp.get("mensal", 0)])
    cam = n["recontagem"]["camada_anual"]
    igual("anual pouco uso antes = depois + viraram ativos", cam["pouco_uso_antes"], [cam["pouco_uso_depois"], cam["viraram_ativos"]])
    return feitas


def main():
    with open(SAIDAS / "conferencia_enunciado.csv", encoding="utf-8") as f:
        enunciado = list(csv.DictReader(f))
    n = {"eda": ler("graficos_eda/numeros_eda.json"), "segmentacao": ler("graficos_segmentacao/segmentacao.json"),
         "caracterizacao": ler("graficos_caracterizacao/caracterizacao.json"),
         "recontagem": ler("recontagem_treinos/recontagem_treinos.json"), "enunciado": enunciado,
         "perfil": perfil()}
    n["conferencias"] = conferir(n)
    ENTREGA.mkdir(parents=True, exist_ok=True)
    NUMEROS.write_text(json.dumps(n, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    for c in n["conferencias"]:
        print(f"ok · {c['conferencia']}: {c['total']:,.0f}")
    print(f"enunciado: {sum(float(c['diferenca']) == 0 for c in enunciado)} de {len(enunciado)} números batem")
    print("gravado:", NUMEROS.relative_to(SAIDAS.parent))


if __name__ == "__main__":
    main()
