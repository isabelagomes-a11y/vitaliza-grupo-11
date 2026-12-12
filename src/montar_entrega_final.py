"""Monta a pasta da entrega final (revisão da semana 5) para o Google Drive, só com o que vai ser entregue.

Uso (na raiz do projeto, depois de salvar os PDFs pelo Word e pelo PowerPoint em saidas/entrega_final/):
    python src/montar_entrega_final.py [pasta_de_destino]
Padrão: ~/Downloads/Vitaliza_G10_Entrega_Final. Não copia dados, .venv nem .env.
"""
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads" / "Vitaliza_G10_Entrega_Final"
ENT = RAIZ / "saidas" / "entrega_final"

pdfs = sorted(ENT.glob("Vitaliza_G10_*.pdf"))
if len(pdfs) < 2:
    sys.exit("Faltam os PDFs: salve o relatório (Word) e a apresentação (PowerPoint) como PDF em saidas/entrega_final/.")

if DEST.exists():
    shutil.rmtree(DEST)
(DEST / "EDA" / "codigo").mkdir(parents=True)

for pdf in pdfs:
    shutil.copy2(pdf, DEST / pdf.name)
shutil.copy2(RAIZ / "decisoes.md", DEST / "decisoes.md")
for nb in ("eda.ipynb", "segmentacao.ipynb", "caracterizacao.ipynb"):
    shutil.copy2(RAIZ / "notebooks" / nb, DEST / "EDA" / nb)
for doc in ("preparacao.md", "exploracao.md", "segmentacao.md", "caracterizacao.md"):
    shutil.copy2(RAIZ / "docs" / doc, DEST / "EDA" / doc)
for pasta in ("graficos_eda", "graficos_segmentacao", "graficos_caracterizacao"):
    shutil.copytree(RAIZ / "saidas" / pasta, DEST / "EDA" / pasta)
shutil.copytree(RAIZ / "src" / "vitaliza", DEST / "EDA" / "codigo" / "vitaliza", ignore=shutil.ignore_patterns("__pycache__"))
for script in ("build_base_30set.py", "build_eda.py", "build_segmentacao.py", "build_caracterizacao.py",
               "recontagem_treinos.py", "conferencia_enunciado.py", "completude.py", "completude_config.json"):
    shutil.copy2(RAIZ / "src" / script, DEST / "EDA" / "codigo" / script)
shutil.copy2(RAIZ / "requirements.txt", DEST / "EDA" / "codigo" / "requirements.txt")

(DEST / "LEIA-ME.md").write_text("""# Vitaliza · G10 · Entrega final (revisão da semana 5)

Igor Moreira · Isabela Gomes · Lucas Murta · Roberto Fernandes Fortes Neto

| Artefato | Arquivo |
|---|---|
| Negócios: Customer Segmentation Report | `Vitaliza_G10_Relatorio_Segmentacao.pdf` |
| Tecnologia: apresentação executiva (6 slides) | `Vitaliza_G10_Apresentacao.pdf` |
| Tecnologia: documentação das decisões | `decisoes.md` (cada decisão com motivo, critério e linhas afetadas) |
| Tecnologia: EDA, segmentação e caracterização (código e visualizações) | `EDA/*.ipynb` (executados), `EDA/*.md`, `EDA/graficos_*/`, `EDA/codigo/` |

Repositório: github.com/isabelagomes-a11y/vitaliza-grupo-11 (branch main). O nome do repositório é antigo; o grupo é o G10.
Os dados do case não estão nesta pasta. Para rodar o código: colocar os arquivos do data room em `dados/brutos/`
(ou indicar a pasta na variável `VITALIZA_DADOS`), instalar `EDA/codigo/requirements.txt` e rodar, a partir da raiz
do projeto, `build_base_30set.py`, `build_eda.py`, `build_segmentacao.py` e `build_caracterizacao.py`, nessa ordem.
""", encoding="utf-8")

for p in sorted(DEST.rglob("*")):
    if p.is_file():
        print(p.relative_to(DEST))
