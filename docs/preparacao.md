# Preparação dos dados · Vitaliza

Documento da frente A do plano da entrega final (`docs/plano_entrega_final.md`). Explica como a base
é montada e o que cada tratamento muda. Cada decisão tem motivo, critério e quantidade de linhas no
`decisoes.md`. O código está em `src/vitaliza/`.

**Situação:** as três seções estão prontas para revisão. Duas decisões ficam com o revisor do PR:
juntar ou não os treinos sobrepostos (seção 1) e rever a regra "não contatar o anual com pouco uso"
com a camada nova (seção 1).

## 1. Treinos: todas as origens, sem cópias

### O problema

Os treinos chegam por três caminhos: o próprio app, o relógio Garmin e o Apple Health. Até a semana 5,
a frequência de treino vinha do `uso_mensal.csv`, que conta só os treinos do app. Com isso, quem treina
com relógio aparecia como parado.

| Relógio declarado (base de 31/07) | Assinantes | Treinos/mês antes (só app, mediana) | Treinos/mês agora (todas as origens, mediana) |
| --- | ---: | ---: | ---: |
| Garmin | 2.738 | 1,0 | 7,3 |
| Apple Watch | 2.623 | 2,3 | 8,0 |
| Nenhum | 8.671 | 7,7 | 7,7 |

Quem não tem relógio fica igual, como esperado. Quem tem relógio passa a treinar tanto quanto os demais.

### O que foi feito (`src/vitaliza/treinos.py`)

| Passo | Linhas antes | Linhas depois | Afetadas |
| --- | ---: | ---: | ---: |
| Tipos em inglês traduzidos (run, walk, strength, ride) | 1.254.475 | 1.254.475 | 376.930 |
| HIIT e funcional unificados em "funcional/hiit" | 1.254.475 | 1.254.475 | 255.410 |
| Horário do Garmin de UTC para Brasília (−3h) | 1.254.475 | 1.254.475 | 207.954 |
| Cópias relógio + app juntadas num treino | 1.254.475 | 1.245.083 | 9.392 removidas |
| Registros repetidos de qualquer origem juntados | 1.245.083 | 1.244.971 | 112 removidas |

- **HIIT e funcional.** O relógio não tem o tipo HIIT e grava esse treino como "funcional": o funcional
  do relógio tem a mesma duração mediana (32 min) e a mesma frequência cardíaca (141) do HIIT do app, e
  HIIT + funcional somam 20% dos treinos em todas as origens. Sem unificar, a modalidade dependeria da
  origem e a cópia de um HIIT do app no relógio não seria reconhecida. Encontrado na exploração (frente B).
- **Fuso do Garmin.** Sem a correção, os treinos do Garmin aparecem 3 horas depois dos das outras
  origens, hora a hora. Com −3h, as três distribuições ficam iguais.
- **Cópias.** Um treino é cópia quando o mesmo usuário tem o mesmo tipo de treino no relógio e no app,
  com início até 2 minutos de diferença e duração até 1 minuto de diferença. Nesses pares, a duração é
  idêntica em 90% dos casos. Com 3 minutos ou mais, a duração já muda em mais de 10 minutos, então são
  treinos diferentes. Fica o registro do relógio, que traz a frequência cardíaca.
- **Registros repetidos.** Depois das cópias, sobram registros do mesmo usuário e tipo, com início até
  2 minutos de diferença e a mesma duração, em qualquer origem (duas vezes no app, por exemplo). Por
  decisão do grupo, viram um treino só: a mesma pessoa não faz dois treinos iguais começando no mesmo
  minuto. Os dados não mostram um pico desses casos, como mostravam para as cópias do relógio, mas o
  efeito é desprezível (112 registros).
- **Uma contagem só.** `treinos_mes` (média de maio a julho) e o % ao ar livre vêm agora da mesma base
  limpa. Antes, as duas variáveis do K-Means contavam treinos diferentes para quem usa relógio.

### O que ficou separado, e por quê

Pares de treinos do mesmo usuário e tipo que continuam como dois treinos, pela diferença de início
(tabela completa em `saidas/recontagem_treinos/pares_nao_juntados.csv`):

| Diferença de início | app + app | relógio + app | relógio + relógio | Diferença de duração (mediana) |
| --- | ---: | ---: | ---: | --- |
| 0 min | 375 | 85 | 180 | 13 a 17 min |
| 1–2 min | 1.399 | 309 | 571 | 14 a 16 min |
| 3–5 min | 2.295 | 431 | 857 | 12 a 14 min |
| 6–15 min | 7.286 | 1.519 | 2.664 | 13 a 14 min |
| 16–30 min | 9.936 | 2.079 | 3.631 | 13 min |
| 31–60 min | 16.667 | 3.470 | 6.236 | 13 min |

Em todas as faixas, a duração dos dois treinos difere em cerca de 13 a 17 minutos, e a quantidade de
pares por minuto de diferença é parecida. Não há sinal de cópia: são treinos diferentes.

**Treinos do relógio sem registro no app.** Para cada treino do relógio (já sem as cópias), o registro do
app mais próximo do mesmo usuário e tipo:

| Registro do app mais próximo | Apple Health | Garmin | Total | % |
| --- | ---: | ---: | ---: | ---: |
| Até 60 min | 4.947 | 3.111 | 8.058 | 2,2 |
| De 1h a 24h | 13.125 | 8.481 | 21.606 | 5,8 |
| Só em outro dia | 133.744 | 163.041 | 296.785 | 79,6 |
| Nenhum treino desse tipo no app em 2026 | 12.990 | 33.297 | 46.287 | 12,4 |

92% dos treinos do relógio não têm nenhum registro do app no mesmo dia. São treinos que o `uso_mensal`
não contava. Entre maio e julho de 2026, 8.192 usuários registraram treinos pelo relógio, e 2.140 deles
treinaram só pelo relógio, sem nenhum treino no app.

### Treinos sobrepostos: marcados, decisão pendente

Olhando os pares de perto, muitos não são o mesmo treino, mas também não são dois treinos possíveis: o
segundo começa antes de o primeiro terminar.

| Usuário | Início | Tipo | Duração | Distância | Origem |
| --- | --- | --- | ---: | ---: | --- |
| u_c58e97e8 | 02/03 12:01 | corrida | 40,7 min | 8,2 km | app |
| u_c58e97e8 | 02/03 12:01 | corrida | 69,1 min | 13,4 km | app |
| u_4deaf22e | 09/01 05:08 | corrida | 56,5 min | 9,3 km | app |
| u_4deaf22e | 09/01 05:10 | corrida | 89,2 min | 14,3 km | app |
| u_67737704 | 02/03 20:27 | pedal | 69,0 min | — | Apple Health |
| u_67737704 | 02/03 20:46 | pedal | 44,3 min | — | Apple Health |

- 48.096 treinos (3,9%) começam antes de terminar outro do mesmo tipo do mesmo usuário; contra qualquer
  tipo, 103.300 (8,3%).
- 86,9% são da mesma origem, quase sempre app com app. Não vêm da recontagem com o relógio.
- A taxa cresce com o volume de treinos do usuário: 0,3% em quem treina pouco e 4,6% em quem treina
  muito. É o padrão de registros independentes que se cruzam, não de cópias.
- O `uso_mensal` da empresa conta os dois registros.

**O que foi feito:** só marcar (`sobreposto` e `sobreposto_qualquer_tipo`). Os treinos continuam na
contagem.

**Para o revisor decidir:** juntar ou não os sobrepostos do mesmo tipo. Se forem juntados, a média de
treinos por mês (maio a julho) vai de 5,99 para 5,76, a mediana fica em 4,0, e 71 de 22.030 usuários
cairiam abaixo de 2 treinos por mês.

### O que muda na análise

**Camada de pouco uso do anual (menos de 2 treinos por mês).**

| Antes (só app) | Agora (todas as origens) |
| --- | --- |
| 3.342 assinantes | 2.135 assinantes |

1.207 dos 3.342 (36,1%) treinam 2 vezes ou mais por mês contando o relógio: 900 com Garmin e 298 com
Apple Watch. A saída em 60 dias desses 1.207 é de 4,5%, contra 21,5% de quem continua com pouco uso.

**Campanha de agosto, desligamento da renovação.**

| Grupo | Assinantes | Controle | Desafio | Cupom | Conteúdo |
| --- | ---: | ---: | --- | --- | --- |
| Pouco uso, contagem antiga | 3.391 | 6,3% | +2,4 pp | **+5,9 pp** | **+4,7 pp** |
| Pouco uso, contagem nova | 2.187 | 5,1% | **+6,0 pp** | **+8,7 pp** | **+8,3 pp** |
| Treinam com relógio (saíram do pouco uso) | 1.204 | 8,5% | **−4,0 pp** | +0,5 pp | −1,5 pp |

Em negrito, os efeitos com intervalo de 95% sem o zero. O efeito do desafio nos que treinam com relógio
fica no limite (intervalo de −7,9 a −0,1 pp).

**Leitura.** Para quem de fato não treina, o contato aumenta ainda mais o desligamento da renovação. Os
1.207 que treinam com relógio se comportam como assinantes ativos. A regra "não contatar o anual com
pouco uso" deixava esse grupo sem contato, e nele o desafio pode ter ajudado. **A regra precisa ser
revista pelo grupo** com a camada nova, como pede o item 3.5 da correção.

### Como refazer

```powershell
.venv\Scripts\python src\recontagem_treinos.py
```

O script imprime as linhas de cada passo, grava `dados/processados/atividades_limpo.parquet` e salva os
números em `saidas/recontagem_treinos/recontagem_treinos.json`.

### Limites

- Registros do mesmo tipo com até 2 minutos de diferença, mas com duração diferente, ficam como dois
  treinos (tabela acima).
- Quem declara relógio "nenhum" tem 9 casos que mudam de camada: podem ter conectado o relógio depois do
  cadastro.
- O relatório, o mini deck, a EDA e o notebook do K-Means da semana 5 ainda usam a contagem antiga. Eles
  mudam quando forem rodados de novo, nas frentes B a E.

## 2. Idades impossíveis

**O problema.** A decisão de 01/11 era deixar vazia a idade fora de 0 a 100 anos, mas o código passou a
limitá-la entre 14 e 90. Limitar transforma o erro num valor plausível: quem informou nascimento em
01/01/1900 virava um assinante de 90 anos, e entrava nas médias e nas faixas etárias como se fosse real.

**O que os dados mostram.** Entre os 14.753 assinantes de 30/09, as idades reais vão de 18 a 74 anos. As
impossíveis vêm só de dois nascimentos-padrão:

| Nascimento informado | Assinantes | Idade calculada |
| --- | ---: | --- |
| 01/01/1900 | 86 | 126 anos |
| 12/05/2031 | 47 | negativa |

**O que foi feito.** A idade fora de 0 a 100 anos fica vazia (`features.idade_em`), e o assinante
continua na base. Vale para a base de 31/07, usada pelo modelo de churn, e para a de 30/09.

| | Assinantes |
| --- | ---: |
| Sem nascimento informado | 764 |
| Idade impossível, agora vazia | 133 |
| **Idade vazia na base de 30/09** | **897 (6,1%)** |

## 3. Base de 30/09/2026

**Por que uma base nova.** A semana 5 usou a base de 31/07, escolhida para medir a saída: ela já nascia
com o rótulo de saída e com as variáveis de valor. A segmentação precisa descrever os assinantes na data
a partir da qual as ações acontecem, sem olhar quem saiu.

**Quem entra.** Todo pagante ativo no fim de 30/09/2026: **14.753 assinantes**, o número do enunciado,
com 57,5% no plano anual. As junções com o cadastro e com o questionário de entrada não perdem nem
duplicam linhas (14.753 → 14.753).

**O que não entra, de propósito.** O rótulo de saída e qualquer variável de valor ou receita. O código
confere isso. Saída e valor entram só na frente D, como leitura dos segmentos.

**As variáveis**, com o resumo completo em `saidas/base_30set/resumo_variaveis.csv`:

| Grupo | Variáveis | Destaques |
| --- | --- | --- |
| Quem é | idade, sexo, UF, região, sistema | idade mediana 47 anos; 52% mulheres; 68% no Sudeste, 49% em SP |
| Como chegou | canal de aquisição, canal de cobrança, meses de casa | 31% orgânico; 71% pagam pela loja; mediana de 8,7 meses de casa |
| O que declarou | objetivo, nível, dias por semana pretendidos | 30% sem objetivo útil; saúde 21%, evento com data 16% |
| Como treina (jul–set) | treinou no período, treinos/mês, dias ativos/mês, % ao ar livre, modalidade e horário principais, duração mediana, % com companhia, relógio, % de treinos pelo relógio | mediana de 7,7 treinos/mês; corrida é a modalidade principal de 38%; manhã 48% e noite 49%; 38% com relógio |
| Rede | seguidores, seguindo | mediana de 1 e 1 |
| Contrato (gatilho, fora do K-Means) | plano, dias até a renovação, renovação desligada | serve para decidir quando agir, não para formar os segmentos |

**Vazios que são de propósito.**

- **Quem não treinou de julho a setembro** (737 assinantes, 5,0%) fica com % ao ar livre, modalidade,
  horário, duração, % com companhia e % pelo relógio **vazios, e não zero**. Na semana 5, o zero juntava
  quem não usa o app com quem treina só em vídeo. Como tratar esse grupo no K-Means é decisão da frente C.
- **Dias até a renovação** fica vazio no mensal (6.275), em vez de zero. Na semana 5, o zero fazia essa
  variável carregar o plano para dentro do K-Means.
- **Nível** (1.029) e **dias por semana pretendidos** (1.491) ficaram em branco no questionário.

### Como refazer

```powershell
.venv\Scripts\python src\build_base_30set.py
```

O script imprime as linhas de cada junção, confere os 14.753 assinantes do enunciado, grava
`dados/processados/base_30set.parquet` e o resumo por variável em `saidas/base_30set/`.
