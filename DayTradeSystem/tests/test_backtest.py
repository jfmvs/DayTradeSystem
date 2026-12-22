import json
import math
import os

import numpy as np
import pandas as pd
import pytest

from daytrade import ATIVOS, PASTA_DADOS
from daytrade.backtest import Config, rodar
from daytrade.features import carregar_m15
from daytrade.metricas import max_drawdown, resumo

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


# ------------------------------------------------------------------ casos sintéticos

def _dia(candles, low_pred=9.0, high_pred=11.0, data='2021.04.06'):
    m15 = pd.DataFrame([dict(date=data, time=f'{10 + i // 4:02d}:{15 * (i % 4):02d}:00',
                             open=o, high=h, low=l, close=c)
                        for i, (o, h, l, c) in enumerate(candles)])
    prev = pd.DataFrame([dict(date=data, high_pred=high_pred, low_pred=low_pred, uncertainty_mean=0.1)])
    return prev, m15


def test_compra_e_sai_no_alvo():
    # nível de compra 9*1,01 = 9,09; alvo 11*0,99 = 10,89
    prev, m15 = _dia([(9.5, 9.6, 9.0, 9.05), (9.1, 10.0, 9.1, 9.9), (9.9, 11.0, 9.9, 10.95), (10.9, 11, 10.8, 10.9)])
    ops = rodar(prev, m15, Config(capital=10_000, margem=0.01))
    assert len(ops) == 1
    o = ops.iloc[0]
    assert (o.lado, o.preco_entrada, o.preco_saida, o.motivo_saida) == ('compra', 9.05, 10.95, 'alvo')
    assert o.quantidade == 1100  # floor(10000 / 905) lotes de 100
    assert o.resultado_liquido == pytest.approx(1100 * 1.9)


def test_stop_no_fechamento_deixa_perder_mais_que_2_porcento():
    # Entra a 9,05; o candle seguinte fecha a 8,50 (-6%). O legado só vê o fechamento.
    prev, m15 = _dia([(9.5, 9.6, 9.0, 9.05), (9.0, 9.0, 8.4, 8.5), (8.5, 8.6, 8.4, 8.5)])
    legado = rodar(prev, m15, Config(capital=10_000)).iloc[0]
    no_candle = rodar(prev, m15, Config(capital=10_000, stop_no_candle=True)).iloc[0]
    assert legado.preco_saida == 8.5 and legado.motivo_saida == 'stop'
    assert no_candle.preco_saida == pytest.approx(9.05 * 0.98) and no_candle.motivo_saida == 'stop'


def test_stop_com_gap_executa_na_abertura():
    prev, m15 = _dia([(9.5, 9.6, 9.0, 9.05), (8.0, 8.2, 7.9, 8.1), (8.1, 8.2, 8.0, 8.1)])
    o = rodar(prev, m15, Config(capital=10_000, stop_no_candle=True)).iloc[0]
    assert o.preco_saida == 8.0


def test_stop_e_alvo_no_mesmo_candle_conta_o_stop():
    prev, m15 = _dia([(9.5, 9.6, 9.0, 9.05), (9.05, 11.5, 8.5, 10.0), (10, 10, 10, 10)])
    o = rodar(prev, m15, Config(capital=10_000, stop_no_candle=True)).iloc[0]
    assert o.motivo_saida == 'stop'


def test_venda_a_descoberto_ganha_quando_o_preco_cai():
    # nível de venda 10,89; alvo de recompra 9,09
    prev, m15 = _dia([(10.5, 11.0, 10.5, 10.9), (10.9, 10.9, 9.0, 9.05), (9, 9, 9, 9)])
    o = rodar(prev, m15, Config(capital=10_000)).iloc[0]
    assert o.lado == 'venda' and o.motivo_saida == 'alvo'
    assert o.resultado_liquido == pytest.approx(o.quantidade * (10.9 - 9.05))
    assert o.capital == pytest.approx(10_000 + o.resultado_liquido)


def test_entrada_na_abertura_do_candle_seguinte():
    prev, m15 = _dia([(9.5, 9.6, 9.0, 9.05), (9.2, 9.3, 9.1, 9.2), (9.2, 9.3, 9.1, 9.25), (9.3, 9.4, 9.2, 9.3)])
    o = rodar(prev, m15, Config(capital=10_000, entrada='proxima_abertura')).iloc[0]
    assert o.preco_entrada == 9.2 and o.hora_entrada == '10:15:00'
    assert o.motivo_saida == 'fim_do_dia' and o.preco_saida == 9.3


def test_sinal_no_penultimo_candle_nao_entra_na_abertura_do_ultimo():
    prev, m15 = _dia([(9.5, 9.6, 9.2, 9.5), (9.5, 9.6, 9.0, 9.05), (9.05, 9.1, 9.0, 9.05)])
    assert rodar(prev, m15, Config(entrada='proxima_abertura')).empty
    assert len(rodar(prev, m15, Config())) == 1


def test_custos_e_slippage():
    prev, m15 = _dia([(9.5, 9.6, 9.0, 9.05), (9.1, 10.0, 9.1, 9.9), (9.9, 11.0, 9.9, 10.95), (10.9, 11, 10.8, 10.9)])
    o = rodar(prev, m15, Config(capital=10_000, custo_por_lado=0.001, slippage=0.002)).iloc[0]
    assert o.preco_entrada == pytest.approx(9.05 * 1.002)
    assert o.preco_saida == 10.95  # alvo é ordem limitada
    assert o.custos == pytest.approx(0.001 * o.quantidade * (o.preco_entrada + 10.95))
    assert o.resultado_liquido == pytest.approx(o.resultado_bruto - o.custos)


def test_filtro_de_incerteza():
    prev, m15 = _dia([(9.5, 9.6, 9.0, 9.05), (9.1, 10.0, 9.1, 9.9)])
    assert rodar(prev, m15, Config(limite_incerteza=0.05)).empty
    assert len(rodar(prev, m15, Config(limite_incerteza=0.5))) == 1


def test_max_drawdown():
    assert max_drawdown([100, 120, 90, 130, 117]) == pytest.approx(25.0)
    assert max_drawdown([100, 101, 102]) == 0.0


# ------------------------------------------------------- equivalência com o notebook

def _run_strategy_do_notebook():
    """Carrega runStrategy do TradeSystem.ipynb sem mudar nada."""
    nb = json.load(open(os.path.join(RAIZ, 'Joao', 'TradeSystem.ipynb'), encoding='utf-8'))
    ns = {'pd': pd, 'np': np, 'math': math}
    for c in nb['cells']:
        s = ''.join(c['source'])
        if c['cell_type'] != 'code':
            continue
        if 'def getPeriod2(' in s:
            exec(s[s.index('def getPeriod2('):], ns)
        elif 'def buy(value' in s or 'def runStrategy(' in s:
            exec(s, ns)
    return ns['runStrategy']


@pytest.mark.parametrize('ativo', ATIVOS)
def test_modo_legado_igual_ao_runstrategy_do_notebook(ativo):
    run_strategy = _run_strategy_do_notebook()
    prev = pd.read_pickle(os.path.join(PASTA_DADOS, f'{ativo}_Pred_with_confidence_and_valid_.pkl'))
    m15 = carregar_m15(ativo)
    m15 = m15[(m15['date'] >= '2021.04.06') & (m15['date'] <= '2021.06.01')].reset_index(drop=True)

    antigo, _ = run_strategy(prev, m15, 500000, 0.02, 0.01, False, 0)
    novo = rodar(prev, m15, Config())
    assert len(novo) == len(antigo)
    np.testing.assert_allclose(novo['capital'], antigo['Amount'], rtol=1e-9)
    np.testing.assert_array_equal(novo['motivo_saida'] == 'stop', antigo['stop'].astype(bool))

    limite = prev['uncertainty_valid_mean'].median()
    antigo_f, _ = run_strategy(prev, m15, 500000, 0.02, 0.01, True, limite)
    novo_f = rodar(prev, m15, Config(limite_incerteza=limite))
    if antigo_f.empty:
        assert novo_f.empty
    else:
        np.testing.assert_allclose(novo_f['capital'], antigo_f['Amount'], rtol=1e-9)
    assert resumo(novo, 500000)['operacoes'] == len(antigo)
