# Exploração dos assinantes · Vitaliza

Documento da frente B do plano da entrega final (`docs/plano_entrega_final.md`). Responde quem são os
14.753 assinantes pagantes em 30/09/2026 e quais variáveis devem formar os segmentos do K-Means.

- **Notebook:** `notebooks/eda.ipynb`, gerado e executado por `src/build_eda.py`.
- **Gráficos:** `saidas/graficos_eda/` (SVG e PNG). Os números citados aqui estão em
  `saidas/graficos_eda/numeros_eda.json`.
- **Base:** `base_descritiva` (`src/vitaliza/base_descritiva.py`), descrita em `docs/preparacao.md`.
- **Decisões:** `decisoes.md`, entradas de 08/12.

**O que não está aqui, de propósito.** Nenhuma taxa de saída nem valor. A exploração da semana 5 era toda
sobre quem sai (correção, 3.2). Ela foi guardada em `src/build_leitura_saida_semana5.py`, porque o
relatório da semana 5 ainda lê os números dela, e volta na frente D, como leitura dos segmentos.

## 1. Quem são os assinantes

| Grupo | O que a base mostra | Gráfico |
| --- | --- | --- |
| Quem é | Adultos: mediana de 47 anos, quase ninguém com menos de 30 (3%). Metade mulheres. Dois terços no Sudeste, metade só em SP | `01_quem_e` |
| Como chegou | 31% orgânico; influenciador, Meta Ads e indicação com 15% a 17% cada. 71% pagam pela loja do celular. Metade assina há menos de 9 meses | `02_como_chegou` |
| O que declarou | 30% não escreveram um objetivo útil. Entre quem escreveu, saúde (21%) e evento com data (16%) lideram. 76% se dizem iniciantes ou intermediários; a maioria pretende treinar de 2 a 4 dias por semana | `03_o_que_declarou` |
| Como treina | Mediana de 7,7 treinos por mês (jul–set). Corrida é a modalidade principal de 36%, funcional/HIIT de 25%. Quase todos treinam de manhã (45%) ou à noite (46%), só 4% à tarde. 38% usam relógio | `04_como_treina` |
| Contrato | 57% no anual. As renovações do anual estão espalhadas pelo ano | `05_contrato` |

## 2. As candidatas ao K-Means

| Achado | Consequência para o K-Means | Gráfico |
| --- | --- | --- |
| Treinos por mês tem cauda longa (assimetria 1,02 entre quem treinou). A raiz quadrada deixa simétrica (−0,08); o log passa do ponto (−0,72) | Usar a raiz quadrada | `06_transformacoes` |
| Meses de casa tem cauda longa (2,13). O log deixa quase simétrica (−0,13) | Usar o log | `06_transformacoes` |
| % ao ar livre não tem meio: 32% treinam até 20% ao ar livre (vídeo) e 58% treinam 60% ou mais (rua) | Boa variável: separa dois jeitos de usar o app | `07_ar_livre_e_sem_treino` |
| 737 assinantes não treinaram de julho a setembro, e 734 deles são anuais. Para eles, o % ao ar livre não existe | Grupo à parte, fora do K-Means. Na semana 5 eles viravam 0% e se misturavam a quem treina em vídeo | `07_ar_livre_e_sem_treino` |
| Duração mediana: a maioria entre 30 e 65 min, mas há extremos de mais de 8 horas | Se entrar, cortar em p1–p99 | `08_extremos_e_zeros` |
| 92% nunca marcaram companhia; 25% não têm seguidores | Variam pouco: servem para descrever | `08_extremos_e_zeros` |
| 9 em cada 10 donos de relógio registram mais da metade dos treinos por ele | Equivale a "tem relógio", uma binária: descreve, não entra | `08_extremos_e_zeros` |
| Treinos/mês e dias ativos/mês têm correlação de 0,99; seguidores e seguindo, 0,79 | Levar só uma de cada par | `09_correlacoes` |
| Entre quem treina 4+ vezes por mês, anual e mensal são iguais (mediana 10 e 9,7). Mas 28% dos anuais treinam menos de 2 vezes por mês, contra 4% dos mensais | O plano não precisa entrar: a diferença já está na frequência. Um grupo de pouco uso sairá quase todo anual, e isso é real | `10_plano` |

## 3. Cruzamentos

- **Relógio × modalidade** (`11_cruzamentos`): com ou sem relógio, as modalidades são as mesmas. Isso só
  aparece depois de unificar funcional e HIIT. O relógio grava HIIT como "funcional", e antes parecia
  que quem tem relógio nunca fazia HIIT. A correção foi para a limpeza (`decisoes.md`) e entrou também
  no PR da frente A.
- **Declarado × real** (`11_cruzamentos`): quem pretendia treinar mais dias treina mais (correlação de
  0,41), então o questionário diz algo sobre a pessoa. Mas 87% de quem respondeu treinam menos do que
  declararam: quem pretendia 7 dias por semana faz cerca de 20 treinos por mês, não 30.

## 4. Proposta para a frente C

| Variável | Entra? | Tratamento |
| --- | --- | --- |
| Treinos por mês | sim | raiz quadrada, padronizada |
| % ao ar livre | sim | padronizada |
| Meses de casa | sim | log, padronizada |
| Duração mediana | a testar | corte em p1–p99, padronizada |
| Seguidores | a testar | log(1 + x), padronizada |
| Dias ativos/mês, seguindo | não | repetem treinos/mês e seguidores |
| % com companhia, relógio | não, descrevem | quase tudo zero, ou binária |
| Plano, dias até a renovação, renovação desligada | não, gatilho | dizem quando agir, não quem é a pessoa |
| Idade, sexo, região, aquisição, objetivo, nível | não, descrevem | servem para o perfil de cada grupo |

Quem não treinou no período (737) forma um grupo à parte. Todas as variáveis que entrarem são
padronizadas. A frente C confirma ou muda esta proposta e registra a decisão no `decisoes.md`.

## 5. Para o revisor conferir

- **Tempo de casa.** A entrada de assinantes hoje ativos sobe de cerca de 80 por trimestre até meados
  de 2024 para 472 no 3º trimestre de 2024 (`numeros_eda.json`, `entradas_por_trimestre_ativos`).
  Coincide com o crescimento descrito no enunciado e com o início do log de eventos (01/07/2024).
  **Conferido na revisão do PR #7 (sugestão do Igor):** o salto aparece também em todos os assinantes do
  `assinaturas.csv` (de cerca de 350 por trimestre até 2024T2 para 2.489 em 2024T3), e o tempo de casa vem
  desse arquivo, não da reconstrução. Não é efeito da reconstrução; o tempo de casa fica como está. O que
  os dados não dizem é se antes de 2024 a empresa era menor ou se o arquivo guarda só parte desse histórico
  (`entradas_por_trimestre_todos` em `numeros_eda.json`).
- **Gráficos estáticos.** Os gráficos são imagens no notebook, sem interação. As tabelas por trás de
  cada um saem das células do notebook.

## Como refazer

```powershell
.venv\Scripts\python src\build_eda.py
```

Leva cerca de 3 minutos: recarrega o data room, monta a base de 30/09, executa o notebook e grava os
gráficos e os números.
