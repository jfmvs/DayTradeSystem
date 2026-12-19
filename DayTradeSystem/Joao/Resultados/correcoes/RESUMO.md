# Correções da revisão: resultados antes e depois

Gerado por `../../reexecutar_correcoes.py` (pandas 3.1.2, scikit-learn 1.10, semente fixa por ativo e normalização).
"Antigo" são os `.pkl` da `main`; "novo" são os `.pkl` regravados neste branch.

Correções aplicadas:
1. `Utils.calculateEMA` e `Utils.calculateBB` usam só dados até a véspera (antes incluíam a máxima, a mínima e o fechamento do dia previsto).
2. `exp041` desfaz a normalização das previsões e da incerteza (antes os `.pkl` minmax, standard e power guardavam previsões em escala normalizada, perto de 0,5, contra preços de R$ 15 a R$ 110).
7. `pdb.set_trace()` removido de `exp041`.
8. `calculateEMA` usa `ewm(span=n, adjust=False)`; o laço antigo deixava a EMA igual ao preço no pandas atual.

## Erro de previsão (MAPE da máxima, sem normalização)

Mesmo código e mesma semente, só trocando os indicadores (`efeito_vazamento_mesma_semente.csv`):

| Ativo | Com vazamento | Sem vazamento |
|---|---|---|
| ABEV3 | 0,84% | 0,84% |
| BBDC4 | 0,64% | 0,81% |
| EGIE3 | 0,53% | 0,61% |
| ITUB4 | 0,67% | 0,77% |
| JBSS3 | 2,91% | 2,66% |
| PETR4 | 0,86% | 1,02% |
| VALE3 | 13,71% | 14,38% |

Com normalização, o MAPE dos `.pkl` antigos era de 94% a 101% (escala errada); agora fica no mesmo nível da versão sem normalização (`erro_previsao_antigo_vs_novo.csv`).

## Backtest sem filtro de incerteza (resultado em R$, capital inicial R$ 500 mil por ativo, sem custos)

Cada ativo roda com as suas próprias previsões (a célula 17 do `TradeSystem.ipynb` usa as do ITUB4 para todos; isso não foi corrigido no notebook).

| Ativo | Sem normalização antigo | novo | Minmax antigo | novo |
|---|---|---|---|---|
| ABEV3 | +41.123 | +36.021 | -81.453 | +17.582 |
| BBDC4 | +52.403 | -39.097 | -47.607 | -35.936 |
| EGIE3 | +100.915 | +17.446 | -1.319 | +23.570 |
| ITUB4 | -6.934 | -30.826 | -45.449 | -35.123 |
| JBSS3 | +445 | +73.152 | +2.304 | +75.714 |
| PETR4 | +6.076 | -45.225 | +3.311 | -34.823 |
| VALE3 | +29.570 | +29.570 | +29.570 | +29.570 |
| Soma | +223.598 | +41.041 | -140.643 | +40.554 |

VALE3 não muda porque a previsão (média R$ 95) fica bem abaixo do preço do teste (média R$ 111): a estratégia vende no primeiro candle em 40 de 48 operações em qualquer versão.

Tabelas completas: `backtest_antigo_vs_novo.csv` (todas as faixas de incerteza) e `backtest_sem_filtro_resumo.csv`.
