# Fase 0: efeito de simular a execução com mais realismo

Gerado por `../../fase0_efeito_execucao.py`. Previsões sem normalização, sem filtro de incerteza, teste de 06/04 a 01/06/2021, R$ 500 mil por ativo. Cada versão acumula a anterior.

Com stop dentro do candle e custos estimados, o retorno médio por ativo vai de +1,7% para −5,1%, e só JBSS3 e VALE3 continuam positivos.

| Ativo | 1 legado | 2 entrada no candle seguinte | 3 stop dentro do candle | 4 com custos |
|---|---|---|---|---|
| ABEV3 | +4,7% | +3,6% | +1,7% | −5,7% |
| BBDC4 | −5,4% | −4,6% | −3,8% | −9,6% |
| EGIE3 | +5,8% | +6,2% | +6,5% | −2,5% |
| ITUB4 | −7,3% | −7,2% | −9,6% | −13,9% |
| JBSS3 | +15,7% | +15,6% | +15,2% | +10,4% |
| PETR4 | −7,4% | −7,7% | −9,5% | −16,8% |
| VALE3 | +5,9% | +5,8% | +6,5% | +2,4% |
| Média | +1,7% | +1,7% | +1,0% | −5,1% |

Médias dos 7 ativos: fator de lucro 1,09 → 1,08 → 1,07 → 0,85 e drawdown máximo 8,7% → 8,7% → 9,5% → 11,6%.

- **Entrada no candle seguinte:** muda pouco. Usar o fechamento do candle do sinal não era a maior distorção.
- **Stop dentro do candle:** com o stop conferido só no fechamento, perdas passavam dos 2%. Conferido pela máxima e mínima, o número de operações sobe (ex.: PETR4 de 87 para 111), porque as saídas mais cedo liberam novas entradas no mesmo dia.
- **Custos:** 0,025% por lado de emolumentos e 0,02% de slippage são estimativas para medir sensibilidade. Os valores vigentes da B3 e da corretora precisam ser conferidos antes da Fase 1. Imposto ainda não entra.
- VALE3 e JBSS3 seguem positivos pelos motivos já descritos em `../correcoes/RESUMO.md` (previsão muito abaixo do preço na VALE3), não por acerto do modelo.

Tabela completa, com fator de lucro, acerto, drawdown e stops por ativo e versão: `efeito_execucao.csv`.
