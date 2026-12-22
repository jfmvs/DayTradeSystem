"""Fase 0: quanto o resultado muda quando a simulação fica mais realista.

Roda o backtest (daytrade/backtest.py) com as previsões sem normalização e sem filtro
de incerteza, de 06/04 a 01/06/2021, em quatro versões acumulativas:

  1. legado            igual ao runStrategy do TradeSystem.ipynb
  2. entrada seguinte  ordem executa na abertura do candle depois do sinal
  3. stop no candle    stop e alvo conferidos pela máxima e mínima de cada candle
  4. com custos        + 0,025% por lado (estimativa de emolumentos) e 0,02% de slippage

Os custos são estimativas para medir sensibilidade; os valores vigentes da B3 e da
corretora precisam ser conferidos antes da Fase 1.

Uso (de dentro de DayTradeSystem/Joao):  python fase0_efeito_execucao.py
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from daytrade import ATIVOS, PASTA_DADOS  # noqa: E402
from daytrade.backtest import Config, rodar  # noqa: E402
from daytrade.features import carregar_m15  # noqa: E402
from daytrade.metricas import resumo  # noqa: E402

INICIO, FIM = '2021.04.06', '2021.06.01'
CAPITAL = 500_000
SAIDA = os.path.join(os.path.dirname(__file__), 'Resultados', 'fase0')

VERSOES = {
    '1 legado': Config(capital=CAPITAL),
    '2 entrada seguinte': Config(capital=CAPITAL, entrada='proxima_abertura'),
    '3 stop no candle': Config(capital=CAPITAL, entrada='proxima_abertura', stop_no_candle=True),
    '4 com custos': Config(capital=CAPITAL, entrada='proxima_abertura', stop_no_candle=True,
                           custo_por_lado=0.00025, slippage=0.0002),
}


def main():
    os.makedirs(SAIDA, exist_ok=True)
    linhas = []
    for ativo in ATIVOS:
        prev = pd.read_pickle(os.path.join(PASTA_DADOS, f'{ativo}_Pred_with_confidence_and_valid_.pkl'))
        m15 = carregar_m15(ativo)
        m15 = m15[(m15['date'] >= INICIO) & (m15['date'] <= FIM)].reset_index(drop=True)
        for nome, cfg in VERSOES.items():
            r = resumo(rodar(prev, m15, cfg), CAPITAL)
            r.update({'ativo': ativo, 'versao': nome})
            linhas.append(r)
    df = pd.DataFrame(linhas)[['ativo', 'versao', 'operacoes', 'retorno_pct', 'acerto_pct',
                               'fator_lucro', 'max_drawdown_pct', 'stops']]
    df.to_csv(os.path.join(SAIDA, 'efeito_execucao.csv'), index=False)
    tabela = df.pivot(index='ativo', columns='versao', values='retorno_pct')
    tabela.loc['Média'] = tabela.mean()
    print(tabela.round(2).to_string())
    print()
    print(df.groupby('versao')[['fator_lucro', 'max_drawdown_pct', 'acerto_pct', 'stops']].mean().round(2).to_string())
    return df, tabela


if __name__ == '__main__':
    main()
