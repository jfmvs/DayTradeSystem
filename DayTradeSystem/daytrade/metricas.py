"""Métricas de resultado de um backtest."""
import numpy as np
import pandas as pd


def max_drawdown(capital):
    """Maior queda, em %, de um pico até um fundo posterior da curva de capital."""
    x = np.asarray(capital, dtype=float)
    if len(x) == 0:
        return 0.0
    picos = np.maximum.accumulate(x)
    return float(((picos - x) / picos).max() * 100)


def resumo(operacoes, capital_inicial):
    """Retorno, acerto, fator de lucro e drawdown de uma lista de operações."""
    if operacoes.empty:
        return {'operacoes': 0, 'retorno_pct': 0.0, 'acerto_pct': 0.0,
                'fator_lucro': float('nan'), 'max_drawdown_pct': 0.0, 'stops': 0}
    r = operacoes['resultado_liquido']
    ganhos, perdas = r[r > 0].sum(), -r[r < 0].sum()
    curva = np.concatenate([[capital_inicial], operacoes['capital'].to_numpy()])
    return {
        'operacoes': len(operacoes),
        'retorno_pct': (curva[-1] / capital_inicial - 1) * 100,
        'acerto_pct': (r > 0).mean() * 100,
        'fator_lucro': ganhos / perdas if perdas > 0 else float('inf'),
        'max_drawdown_pct': max_drawdown(curva),
        'stops': int((operacoes['motivo_saida'] == 'stop').sum()),
    }
