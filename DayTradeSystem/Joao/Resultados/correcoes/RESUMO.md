# Correções da revisão: resultados antes e depois

Gerado por `../../reexecutar_correcoes.py` (pandas 3.0.5, scikit-learn 1.9.1). As florestas usam `random_state` fixo (`exp041(..., seed=...)`, uma semente por ativo e normalização), então rodar o script de novo dá os mesmos números.
"Antigo" são os `.pkl` da `main`; "novo" são os `.pkl` regravados neste branch.

Correções aplicadas:
1. `calculateEMA` e `calculateBB` usam só dados até a véspera (antes incluíam a máxima, a mínima e o fechamento do dia previsto). Hoje o código fica em `daytrade/indicadores.py`, e `tests/test_features.py` falha se o vazamento voltar.
2. `exp041` desfaz a normalização das previsões e da incerteza (antes os `.pkl` minmax, standard e power guardavam previsões em escala normalizada, perto de 0,5, contra preços de R$ 15 a R$ 110).
7. `pdb.set_trace()` removido de `exp041`.
8. `calculateEMA` usa `ewm(span=n, adjust=False)`; o laço antigo deixava a EMA igual ao preço no pandas atual.

## Erro de previsão (MAPE da máxima, sem normalização)

Mesmo código e mesma semente, só trocando os indicadores (`efeito_vazamento_mesma_semente.csv`):

| Ativo | Com vazamento | Sem vazamento |
|---|---|---|
| ABEV3 | 0,84% | 0,83% |
| BBDC4 | 0,64% | 0,79% |
| EGIE3 | 0,52% | 0,61% |
| ITUB4 | 0,66% | 0,79% |
| JBSS3 | 3,01% | 2,69% |
| PETR4 | 0,89% | 1,00% |
| VALE3 | 13,75% | 14,26% |

Com normalização, o MAPE dos `.pkl` antigos era de 94% a 101% (escala errada); agora fica no mesmo nível da versão sem normalização (`erro_previsao_antigo_vs_novo.csv`).

## Backtest sem filtro de incerteza (resultado em R$, capital inicial R$ 500 mil por ativo, sem custos)

Cada ativo roda com as suas próprias previsões. A célula 17 do `TradeSystem.ipynb` usava as do ITUB4 para todos; isso foi corrigido no notebook.

| Ativo | Sem normalização antigo | novo | Minmax antigo | novo |
|---|---|---|---|---|
| ABEV3 | +41.123 | +23.638 | -81.453 | +28.550 |
| BBDC4 | +52.403 | -26.775 | -47.607 | -27.175 |
| EGIE3 | +100.915 | +28.951 | -1.319 | +29.427 |
| ITUB4 | -6.934 | -36.703 | -45.449 | -32.794 |
| JBSS3 | +445 | +78.449 | +2.304 | +73.373 |
| PETR4 | +6.076 | -36.755 | +3.311 | -30.429 |
| VALE3 | +29.570 | +29.570 | +29.570 | +29.570 |
| Soma | +223.598 | +60.375 | -140.643 | +70.522 |

Na primeira versão destas correções (semente global do numpy, sem `random_state`), a soma sem normalização deu +41.041. Só a troca de semente muda o total em uns R$ 19 mil, então diferenças desse tamanho entre configurações não querem dizer nada.

VALE3 não muda porque a previsão fica bem abaixo do preço do teste: a estratégia vende no primeiro candle em 40 de 48 operações em qualquer versão.

Tabelas completas: `backtest_antigo_vs_novo.csv` (todas as faixas de incerteza) e `backtest_sem_filtro_resumo.csv`. O efeito do preço de entrada, do stop dentro do candle e dos custos está em `../fase0/RESUMO.md`.
