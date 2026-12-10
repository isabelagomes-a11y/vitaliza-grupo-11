# Vitaliza · G10

Projeto do MBA Inteli (módulo 2) sobre o case Vitaliza, um app de assinatura para quem treina.
Nesta etapa (entrega parcial, revisada para a final) o grupo prepara a base, descreve quem são os assinantes e os
segmenta com o K-Means, sem usar a informação de quem saiu. Saída e valor entram depois, como leitura dos segmentos;
o modelo de churn e o plano de ação são da semana 10.

As regras de trabalho do grupo (e do agente) estão em [AGENTS.md](AGENTS.md).

## Pastas

- `docs/`: enunciado do case, dicionário de dados e premissas.
- `dados/brutos/`: arquivos originais do data room, somente leitura. Não vão para o GitHub.
- `dados/processados/`: tabelas intermediárias geradas pelas análises. Não vão para o GitHub.
- `notebooks/`: notebooks Jupyter de análise.
- `src/`: código Python reutilizável.
- `saidas/`: resultados (tabelas, gráficos, relatórios).

## Arquivos

- `AGENTS.md`: regras do projeto, lidas pelo agente no início de cada conversa.
- `CLAUDE.md`: aponta o Claude Code para o AGENTS.md.
- `decisoes.md`: registro de todas as decisões de limpeza de dados.
- `.gitignore`: mantém dados, ambiente Python e `.env` fora do GitHub.

## Como rodar do zero

Testado num clone limpo em 10/12/2026 (Windows, Python 3.12): ambiente novo, só o `requirements.txt`, e os
sete passos abaixo em cerca de 6 minutos. Todos os números (JSON e CSV em `saidas/`) saíram idênticos aos do
repositório; nos notebooks mudam só os ids das células e os horários de execução.

1. Clonar o repositório e criar o ambiente (Python 3.12):
   `python -m venv .venv` e `.venv\Scripts\python -m pip install -r requirements.txt`
   (macOS: `.venv/bin/python`; sem `pywinpty`, que é só do Windows).
2. Colocar os arquivos do data room em `dados/brutos/` (não vão para o Git) ou indicar a pasta na variável
   `VITALIZA_DADOS`.
3. Na raiz do projeto, nesta ordem: `src/build_base_30set.py` → `src/build_eda.py` → `src/build_segmentacao.py` →
   `src/build_caracterizacao.py` → `src/entrega/dados.py` → `src/entrega/relatorio.py` e
   `src/entrega/apresentacao.py`. O `entrega/dados.py` para se algum total não bater com a soma das partes.
4. Os PDFs saem pelo Word e pelo PowerPoint (Salvar como PDF).

## Entrega final (revisão da semana 5)

| Onde | O quê |
|---|---|
| `saidas/entrega_final/` | **entrega final** (G10: Igor Moreira, Isabela Gomes, Lucas Murta, Roberto Fernandes Fortes Neto): relatório de segmentação (Word) e apresentação de 6 slides (PowerPoint); os PDFs saem pelo Word e pelo PowerPoint |
| `src/entrega/` | gera os dois documentos: `dados.py` junta e confere os números (`numeros_entrega.json`) → `relatorio.py`, `apresentacao.py` |
| `src/build_base_30set.py` | base descritiva de 30/09/2026 (`saidas/base_30set/`, `docs/preparacao.md`) |
| `src/build_eda.py` → `notebooks/eda.ipynb` | exploração da base, sem saída nem valor (`saidas/graficos_eda/`, `docs/exploracao.md`) |
| `src/build_segmentacao.py` → `notebooks/segmentacao.ipynb` | K-Means com k = 4 e o grupo sem treino (`saidas/graficos_segmentacao/`, `docs/segmentacao.md`) |
| `src/build_caracterizacao.py` → `notebooks/caracterizacao.ipynb` | personas, saída, valor e campanha por segmento (`saidas/graficos_caracterizacao/`, `docs/caracterizacao.md`) |
| `src/recontagem_treinos.py` | treinos com todas as origens (app, Garmin, Apple Watch) (`saidas/recontagem_treinos/`) |
| `src/vitaliza/` | código: leitura, limpeza, status de cada assinatura, variáveis, segmentação e caracterização |
| `src/montar_entrega_final.py` | monta a pasta para o Google Drive só com o que vai ser entregue |
| `src/conferencia_enunciado.py` | confere a reconstrução das assinaturas contra o enunciado (`saidas/conferencia_enunciado.csv`, 17 de 17) |
| `src/completude.py` · `.claude/skills/avaliar-completude/` | completude e criticidade de cada base (`saidas/completude_*`) |
| `saidas/entrega_semana5/` · `notebooks/segmentacao_kmeans.ipynb` · `notebooks/leitura_saida_semana5.ipynb` | entrega da semana 5 como foi avaliada, para comparação |
| tag `pipeline-s3` | scripts originais de limpeza e os notebooks de EDA e segmentação anteriores à unificação |
| `ROADMAP.md` · `ACOMPANHAMENTO.md` | caminho até 15/11 e 20/12; decisões e status |

Ordem, na raiz do projeto (Windows: `.venv\Scripts\python src\...`): `build_base_30set.py` → `build_eda.py` →
`build_segmentacao.py` → `build_caracterizacao.py` → `entrega/dados.py` → `entrega/relatorio.py` e `entrega/apresentacao.py`.
