"""Garante que as features do dia D não usam a máxima, a mínima nem o fechamento de D
(nem nada de D+1 em diante). Foi esse vazamento que inflou os resultados do TCC."""
import numpy as np
import pandas as pd
import pytest

from daytrade import ATIVOS
from daytrade.features import carregar_diario, criar_features, colunas_entrada


def _perturba_a_partir_de(diario, t, rng):
    """Troca por lixo tudo o que só se sabe depois da abertura do dia t."""
    df = diario.copy()
    depois = df.index > t
    df.loc[t, ['high', 'low', 'close']] = rng.uniform(1, 1000, 3)
    df.loc[depois, ['open', 'high', 'low', 'close']] = rng.uniform(1, 1000, (depois.sum(), 4))
    return df


@pytest.mark.parametrize('ativo', ATIVOS)
def test_features_do_dia_nao_usam_o_futuro(ativo):
    diario = carregar_diario(ativo)
    base = criar_features(diario)
    entradas = colunas_entrada(base)
    rng = np.random.default_rng(0)
    # Dias espalhados pela série, depois do aquecimento dos indicadores.
    for t in np.linspace(30, len(diario) - 2, 12).astype(int):
        mexido = criar_features(_perturba_a_partir_de(diario, t, rng))
        pd.testing.assert_series_equal(
            base.loc[t, entradas], mexido.loc[t, entradas], check_names=False,
            obj=f'{ativo} dia {diario.loc[t, "date"]}')


def test_a_abertura_do_dia_e_permitida():
    """A abertura de D é conhecida antes do primeiro candle, então pode ser entrada."""
    base = criar_features(carregar_diario('PETR4'))
    assert 'open' in colunas_entrada(base)
    assert not {'high', 'low', 'close'} & set(colunas_entrada(base))


def test_ema_e_bollinger_usam_ate_a_vespera():
    diario = pd.DataFrame({'date': [f'2020.01.{d:02d}' for d in range(1, 11)],
                           'open': np.arange(10.0), 'high': np.arange(10.0),
                           'low': np.arange(10.0), 'close': np.arange(10.0)})
    f = criar_features(diario, dias=3)
    esperado = diario['close'].ewm(span=3, adjust=False).mean().shift(1)
    pd.testing.assert_series_equal(f['EMA_close'], esperado, check_names=False)
    assert f.loc[5, 'UB_close'] == pytest.approx(
        diario['close'][2:5].mean() + 2 * diario['close'][2:5].std())
