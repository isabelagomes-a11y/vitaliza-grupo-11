# Caracterização dos segmentos · Vitaliza

Documento da frente D do plano da entrega final (`docs/plano_entrega_final.md`). Responde quem são as pessoas
de cada segmento e o que isso muda para produto, conteúdo e comunicação. Só depois: quanto cada segmento sai,
quanto vale, como reagiu à campanha de agosto e quando agir.

- **Notebook:** `notebooks/caracterizacao.ipynb`, gerado e executado por `src/build_caracterizacao.py`.
- **Código:** `src/vitaliza/caracterizacao.py`. Os segmentos vêm da frente C (`src/vitaliza/segmentacao.py`).
- **Gráficos e tabelas:** `saidas/graficos_caracterizacao/` (SVG, PNG, `perfil_diferencas.csv`,
  `campanha_por_segmento.csv` e `caracterizacao.json`).
- **Decisões:** `decisoes.md`, entradas de 09/12.

**Bases.**
- **30/09/2026:** o perfil e o gatilho de renovação.
- **31/07/2026:** a saída em 60 dias e a campanha. Essa base é classificada pelo mesmo modelo, sem reajuste,
  por dois motivos: em 30/09 ainda não se sabe quem vai sair, e o segmento de 31/07 é anterior à campanha.

## 1. Quem a pessoa é não separa os segmentos

Sexo, região, relógio, canal de cobrança e nível declarado ficam a no máximo 4 pontos da base em todos os
grupos, e a idade mediana fica em 46–47 anos. Os segmentos são jeitos de usar o app, não perfis demográficos.
A comunicação deve falar com o comportamento (o que, quanto e desde quando a pessoa treina), não com a idade
ou a região.

O que diferencia, além do próprio treino (`01_modalidade`, `02_declaracoes`):

| Diferença contra a base | Onde |
| --- | --- |
| Influenciador: +10 pontos | Chegando (27%, contra 17%) |
| Evento com data: +5 a +6 pontos | Rua · quase parou e Sem treino no trimestre |
| Saúde +4 e performance −3 pontos | Vídeo · constante |
| Manhã: +11 pontos | Rua · quase parou |
| Treinos reais ÷ pretendidos | 0,77 e 0,69 nos grupos "constante"; 0,35 em Chegando; 0,12 em Rua · quase parou |

## 2. Personas

| Segmento | Persona | Quem é | O que muda (produto · conteúdo · comunicação) |
| --- | --- | --- | --- |
| Rua · constante (30%) | **Quem corre com rotina** | Corre (64%), caminha ou pedala cerca de 3 vezes por semana; pretendia 4 dias e chega perto | Planilhas de prova e de evolução · treinos de ritmo e metas de distância · celebrar marcas e convidar para desafios |
| Vídeo · constante (32%) | **Quem treina em casa** | Funcional/HIIT (68%) e força (27%), mais de 2 vezes por semana; saúde é o objetivo mais citado | Programas de várias semanas · aulas novas, força e mobilidade · lembrete no horário de costume |
| Chegando (18%) | **Quem está chegando** | Primeiro ou segundo mês; treina um terço do que pretendia; veio mais por influenciador | Primeiras semanas guiadas, com meta realista · plano de início · acompanhar as primeiras semanas |
| Rua · quase parou (15%) | **Quem corria e desacelerou** | Treina na rua 1 a 2 vezes por mês, há quase um ano; mais gente que entrou por um evento e que corria de manhã | Retomada curta e gradual · treinos curtos para voltar · sugerir um novo objetivo com data |
| Sem treino no trimestre (5%) | **Quem paga e não treina** | Nenhum treino em três meses; quase todos no anual | Não contatar perto da renovação (seção 5) |

## 3. Só agora: saída e valor

| Segmento | Saída em 60 dias · mensal | Saída em 60 dias · anual | Anual: saída entre quem renovava | % da receita | % da receita que saiu |
| --- | --- | --- | --- | --- | --- |
| Rua · constante | 13,9% | 2,0% | 14% | 31% | 25% |
| Vídeo · constante | 11,8% | 6,3% | 38% | 32% | 27% |
| Chegando | 19,3% | 0,3% | — | 20% | 21% |
| Rua · quase parou | 18,0% | 15,5% | 66% | 13% | 19% |
| Sem treino no trimestre | (7 mensais) | 18,9% | 67% | 4% | 7% |
| **Base** | | | | R$ 410 mil/mês | 10,5% saíram |

- **O anual só sai na renovação.** Fora dela, foram 5 saídas em 60 dias.
- **"Vídeo · constante" perde mais de um terço na renovação**, apesar de treinar com regularidade. Nenhuma ação
  de agosto mudou isso. É o principal ponto para a F1 e a F3 investigarem.
- **"Rua · quase parou" e "Sem treino" pesam mais na saída do que na receita:** são 17% da receita e 27% do que saiu.

## 4. A campanha de agosto por segmento

Fonte: `05_campanha` e `campanha_por_segmento.csv`. No mensal, mede-se a saída; no anual, quem desligou a
renovação automática.

| Segmento · plano | Desafio | Cupom | Conteúdo |
| --- | --- | --- | --- |
| Rua · constante · mensal | −1,9 | **−5,4** | −1,1 |
| Rua · constante · anual | **−2,9** (frágil) | +0,3 | +1,5 |
| Vídeo · constante · mensal | **−4,1** | **−5,2** | +1,0 |
| Vídeo · constante · anual | −0,7 | +2,3 | +0,7 |
| Chegando · mensal | **−5,9** (frágil) | **−7,3** | −4,3 |
| Chegando · anual | **−7,6** | +0,8 | −2,6 |
| Rua · quase parou · anual | +1,7 | +2,6 | +0,6 |
| Sem treino no trimestre · anual | **+18,3** | **+20,3** | **+21,0** |

Em negrito, os efeitos cujo intervalo de 95% não cruza o zero. Os valores estão em pontos percentuais
contra o controle do mesmo segmento e plano. São 24 comparações, então efeitos com o intervalo encostando
no zero podem ser acaso. Regra do "frágil": o lado do intervalo mais perto de zero fica a menos de 0,5 ponto
dele (−0,2 no anual de Rua · constante; −0,1 no desafio de Chegando · mensal). O desafio de Vídeo · constante ·
mensal (−7,7 a −0,6) passa da regra e não é marcado.

## 5. A renovação como gatilho e a regra "não contatar"

| Segmento | Anuais que renovam até 29/11 | Desses, já desligaram a renovação | Mensais |
| --- | --- | --- | --- |
| Rua · constante | 339 | 17 | 2.150 |
| Vídeo · constante | 447 | 118 | 2.140 |
| Chegando | 0 | 0 | 1.621 |
| Rua · quase parou | 406 | 303 | 361 |
| Sem treino no trimestre | 187 | 103 | 3 |

| Segmento | Quando | O que os dados apoiam |
| --- | --- | --- |
| Rua · constante | mensal: todo mês · anual: 60 dias antes | Mensal: cupom. Anual: nada sólido (só o desafio, com efeito frágil); manter o produto |
| Vídeo · constante | mensal: todo mês · anual: 60 dias antes | Mensal: cupom ou desafio. Anual: investigar por que um terço não renova |
| Chegando | primeiras semanas | Mensal: cupom ou desafio. Anual: desafio. Meta realista no começo |
| Rua · quase parou | assim que começa a desacelerar, bem antes da renovação | Na janela de 60 dias, 3 em cada 4 já desligaram. Nenhuma oferta teve efeito, e não há evidência de que contatar atrapalhou. Testar retomada mais cedo, com controle |
| Sem treino no trimestre | — | **Não contatar perto da renovação**: o contato aumentou em 18 a 21 pontos quem desligou |

**Decisão para o grupo:** a regra "não contatar" do anual com pouco uso (semana 5) tem apoio nos dados para
"Sem treino no trimestre", mas não para "Rua · quase parou". A proposta é mantê-la só para o primeiro grupo.

## 6. Limites

- **Saída medida em quem estava ativo em 31/07,** classificado pelo modelo de 30/09. Os segmentos de 31/07 e de
  30/09 coincidem em 76% (`docs/segmentacao.md`).
- **Receita líquida** = preço do plano menos a taxa do canal de cobrança (mesmas premissas da semana 5). LTV,
  custo da ação e retorno são da frente F3.
- **"Renovação desligada"** foi o desfecho do anual na campanha, porque o anual não sai antes da renovação. Desligar
  não é o mesmo que sair, mas na renovação 66% a 67% dos grupos que quase pararam ou não treinam de fato saíram.

## Como refazer

```powershell
.venv\Scripts\python src\build_caracterizacao.py
```

Precisa de `dados/processados/base_30set.parquet`. Leva cerca de 4 minutos.
