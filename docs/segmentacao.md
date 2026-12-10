# Segmentação dos assinantes · Vitaliza

Documento da frente C do plano da entrega final (`docs/plano_entrega_final.md`). Responde em que grupos
de comportamento os 14.753 assinantes de 30/09/2026 se dividem.

- **Notebook:** `notebooks/segmentacao.ipynb`, gerado e executado por `src/build_segmentacao.py`.
- **Código:** `src/vitaliza/segmentacao.py` (variáveis, avaliação do k, ajuste, nomes, aplicação em outra data).
- **Resultado:** `dados/processados/segmentos_30set.parquet` (`user_id`, `segmento`), para a frente D.
- **Gráficos e números:** `saidas/graficos_segmentacao/` (SVG, PNG, `avaliacao_k.csv` e `segmentacao.json`).
- **Decisões:** `decisoes.md`, entradas de 08/12.

## 1. O que entra e o que fica fora

| | O quê | Por quê |
| --- | --- | --- |
| Entra | Treinos por mês (raiz), % ao ar livre, meses de casa (log(1 + x), `np.log1p`), padronizados | Variáveis escolhidas e transformadas na exploração (`docs/exploracao.md`, seção 4) |
| Fica fora | Saída e valor | Os grupos se formam sem saber quem saiu nem quanto paga; a leitura de saída vem na frente D |
| Fica fora | Plano e renovação | Dizem quando agir, não quem é a pessoa; voltam como gatilho na frente D. Na semana 5, o plano 0/1 dividiu os grupos sozinho (correção, 3.3) |
| Fica fora | Duração mediana e seguidores | Testadas: baixam a silhueta de 0,33 para 0,29 e 0,27 (seção 2.2 do notebook) |
| Fica fora | Demografia, aquisição, objetivo | Descrevem os grupos depois de formados |
| À parte | 737 que não treinaram de julho a setembro | Para eles as variáveis de treino não existem; viram um segmento próprio, antes do K-Means |

## 2. A escolha do k: por que 4

| k | Silhueta | Estabilidade (ARI médio) | Pior subamostra | Queda da inércia |
| --- | --- | --- | --- | --- |
| 2 | 0,334 | 0,902 | 0,017 | — |
| 3 | 0,327 | 0,994 | 0,991 | −24,9% |
| **4** | **0,334** | **0,986** | **0,976** | **−18,7%** |
| 5 | 0,331 | 0,979 | 0,965 | −17,5% |
| 6 | 0,323 | 0,878 | 0,540 | −13,5% |
| 7 | 0,325 | 0,938 | 0,897 | −14,9% |
| 8 | 0,329 | 0,881 | 0,601 | −11,1% |

1. **Estabilidade define a faixa: k de 3 a 5.** Só nela até a pior subamostra repete os grupos (ARI acima
   de 0,96). Com k = 2, ou com 6 ou mais, há amostras em que o K-Means divide a base de outro jeito.
2. **Silhueta: dentro da faixa, k = 4 tem a maior** (0,334). A diferença é pequena e não deve ser vendida
   como grande: a silhueta fica perto de 0,33 em todos os k.
3. **Inércia: o ganho perde força a partir do 4.** A queda é de 25% de 2 para 3 e de 19% de 3 para 4; dali
   em diante, fica entre 11% e 17% por grupo a mais. O cotovelo é suave.
4. **Negócio: o 4 é o menor k que separa quem quase parou de quem está chegando.**
   - Com k = 3, as duas pessoas ficam no mesmo grupo (mediana de 2,7 treinos por mês e 3,6 meses de casa),
     e não há uma ação que sirva às duas.
   - Com k = 5, "Chegando" se divide em rua e vídeo: a separação é estável, mas a ação é a mesma (acolher
     no começo), com conteúdo diferente.

**Para a apresentação:** "Entre os k estáveis (3 a 5), o 4 tem a melhor silhueta, e é o menor que separa
quem está desistindo de quem está começando."

**Em linguagem de negócio:** silhueta de 0,33 quer dizer grupos distintos, mas sem fronteira nítida (o
comportamento varia de forma contínua). Estabilidade de 0,99 quer dizer que, rodando de novo com outra
amostra, praticamente as mesmas pessoas caem nos mesmos grupos.

## 3. Os segmentos

| Segmento | Assinantes | % da base | Treinos/mês (mediana) | % ao ar livre (mediana) | Meses de casa (mediana) | % anual |
| --- | --- | --- | --- | --- | --- | --- |
| Rua · constante | 4.495 | 30,5 | 12,0 | 81 | 11,0 | 52 |
| Vídeo · constante | 4.655 | 31,6 | 9,3 | 14 | 10,8 | 54 |
| Chegando | 2.664 | 18,1 | 4,7 | 71 | 1,2 | 39 |
| Rua · quase parou | 2.202 | 14,9 | 1,7 | 88 | 11,4 | 84 |
| Sem treino no trimestre | 737 | 5,0 | 0 | — | 15,7 | 100 |

- **"Constante" é treinar com regularidade, não tempo de casa.** Cada grupo "constante" tem cerca de
  1.100 recém-chegados que já treinam bem.
- **"Chegando" mistura os dois ambientes:** 1.744 na rua e 920 em vídeo (2.664), todos menos um com menos de 6 meses.
- **Os nomes saem do perfil mediano de cada grupo**, não do número do cluster. Os limites usados para
  nomear (menos de 3 treinos por mês, menos de 6 meses de casa, 50% ao ar livre) não formam os grupos:
  quem forma é o K-Means.

## 4. Conferências

- **Plano** (`03_plano`): os quatro grupos do K-Means têm anuais e mensais (de 39% a 84% anual).
  "Rua · quase parou" e "Sem treino" são quase todos anuais por um motivo real: o mensal que para de
  treinar cancela.
- **Calendário** (`04_calendario`): o modelo de 30/09, aplicado sem reajuste à base de 31/07, coloca 76% dos
  12.538 assinantes ativos nas duas datas no mesmo segmento.
  - Os grupos "constante" quase não mudam: 86% e 96% continuam neles.
  - "Chegando" é uma fase: só 28% continuam nele, e a maioria passa para um grupo "constante".
  - Entre treinar e quase parar há troca nos dois sentidos, uma mudança real de comportamento.
  - Trocar de rua para vídeo é raro.

## 5. Limites e pontos para o revisor

- **Quem treina pouco em vídeo não tem grupo próprio.** As 409 pessoas que treinam pouco em vídeo ficam em
  "Vídeo · constante", e quem treina pouco e acabou de chegar fica em "Chegando". A frente D separa essas
  pessoas dentro dos grupos pela frequência.
- **k = 4 foi escolha do grupo** entre os k estáveis (3, 4 e 5). A seção 2.1 do notebook mostra os perfis
  de k = 3 e k = 5, para quem quiser defender outro.
- **Plano fora do K-Means** foi a opção escolhida entre as duas do plano. A outra era rodar o K-Means dentro
  de cada plano. O revisor confirma ou pede a outra.
- **O K-Means da semana 5** (`src/build_kmeans.py`, `notebooks/segmentacao_kmeans.ipynb`) continua no
  repositório porque o relatório da semana 5 ainda lê os números dele. A frente E troca o relatório para
  estes segmentos e aposenta o antigo.

## Como refazer

```powershell
.venv\Scripts\python src\build_segmentacao.py
```

Precisa de `dados/processados/base_30set.parquet` (`src/build_base_30set.py`). Leva cerca de 4 minutos:
avalia os k, ajusta o modelo, recalcula a base de 31/07 para a conferência do calendário e grava os segmentos.
