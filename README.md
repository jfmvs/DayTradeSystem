# DayTrade System

Repository for sharing result of my final assignment experiments.

It consists in validate the use of Random Forest for predicting the Maximum and Minimum value that a Stock can reach in BOVESPA. Then, based on these predictions, suggest the a moment to execute the Buy/Sell operation.

It's based on the approach studyied and suggested by Martinez (https://www.researchgate.net/publication/221533996_From_an_artificial_neural_network_to_a_stock_market_day-trading_system_A_case_study_on_the_BMF_BOVESPA).

You can check my proposal here: https://www.cin.ufpe.br/~tg/2020-2/propostas_EC/prop_acaf2.pdf

### Experiments

The experiments were made over the two historically most negotiated stocks in Bobvespa: Petrobras(PETR4) and Vale (VALE3). They are structured in the following way:

1st Part - Predictions:
  1. Benchmarks;
  2. Martinez Experiment Reproduction;
  3. Improving the proposed MLP;
  4. Evaluating Random Forest for this problem;
  5. Running Random Forest for any stock.

2nd Part - Suggestions:
  1. [None]

### Código reutilizável e testes

O código usado pelos notebooks e scripts fica em `DayTradeSystem/daytrade/`:

- `indicadores.py`: EMA, Bollinger e funções auxiliares (os `Utils.py` só reexportam daqui);
- `features.py`: leitura dos CSVs e montagem das features diárias;
- `backtest.py`: a estratégia intraday, com opções de entrada no candle seguinte, stop dentro do candle, custos e slippage;
- `metricas.py`: retorno, acerto, fator de lucro e drawdown.

Para instalar e rodar os testes:

```
pip install -r requirements.txt
cd DayTradeSystem
python -m pytest tests
```

`tests/test_features.py` falha se alguma feature do dia usar a máxima, a mínima ou o fechamento desse dia. `tests/test_backtest.py` confere o backtest em casos montados à mão e garante que o modo padrão dá exatamente o mesmo resultado do `runStrategy` do `TradeSystem.ipynb`.
