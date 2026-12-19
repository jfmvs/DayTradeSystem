"""
Reexecuta as previsões (Predicao_RandomForest.ipynb) e o backtest (TradeSystem.ipynb)
depois das correções da revisão, e compara com os resultados que estão na main.

Correções aplicadas no código (este script só as executa):
  1. Utils.calculateEMA / calculateBB usam só dados até a véspera (shift de 1 dia).
  2. exp041 desfaz a normalização das previsões e da incerteza antes de devolvê-las.
  7. pdb.set_trace() removido de exp041.
  8. calculateEMA usa ewm(span=n, adjust=False), que funciona em qualquer pandas.

Uso (de dentro de DayTradeSystem/Joao):
    python reexecutar_correcoes.py

O que ele faz:
  - Roda exp041 (copiado do próprio notebook) para cada ativo e normalização e
    regrava ../Data/{ATIVO}_Pred_with_confidence_and_valid_{normalização}.pkl.
  - Roda runStrategy (copiado do TradeSystem.ipynb) com os .pkl antigos (lidos da
    main via git) e com os novos, cada ativo com as SUAS previsões.
  - Salva as tabelas em Resultados/correcoes/.

Nada aqui fala com corretora: é só leitura dos CSVs do repositório e simulação.
"""

import io
import json
import math
import os
import subprocess

import numpy as np
import pandas as pd

import Utils
from Utils import calculateEMA, calculateBB, addPreviousDays, removeColumns, getPeriod, mape, mae, createDate, getDate, printResult

from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler, MinMaxScaler, PowerTransformer

import warnings
warnings.filterwarnings('ignore')

SEED = 42
ATIVOS = ['ABEV3', 'BBDC4', 'EGIE3', 'ITUB4', 'JBSS3', 'PETR4', 'VALE3']
NORMALIZACOES = ["minmax", "standard", "power", ""]
NOME_NORM = {"": "none", "minmax": "minmax", "standard": "standard", "power": "power"}
SAIDA = os.path.join('Resultados', 'correcoes')
GIT_REF_ANTIGA = os.environ.get('GIT_REF_ANTIGA', 'origin/main')


def celula(notebook, marcador):
    """Devolve o código da célula do notebook que contém o marcador (exatamente uma)."""
    nb = json.load(open(notebook, encoding='utf-8'))
    achadas = [''.join(c['source']) for c in nb['cells']
               if c['cell_type'] == 'code' and marcador in ''.join(c['source'])]
    assert len(achadas) == 1, (notebook, marcador, len(achadas))
    return achadas[0]


# ---------------------------------------------------------------- previsões
ns_pred = dict(globals())
exec(celula('Predicao_RandomForest.ipynb', "dfColumns = ['date','open'"), ns_pred)
exec(celula('Predicao_RandomForest.ipynb', 'def exp041(df, normalizer'), ns_pred)
exec(celula('Predicao_RandomForest.ipynb', 'def create_df(fundo)'), ns_pred)
exp041, create_df = ns_pred['exp041'], ns_pred['create_df']
TEST_BEGIN, TEST_END = ns_pred['TEST_BEGIN'], ns_pred['TEST_END']


def ema_antiga(df, n, columns):
    """EMA como o código antigo calculava num pandas onde a atribuição encadeada funcionava
    (semente = média de iloc[0:n-2], inclui o próprio dia). Só para medir o efeito do vazamento."""
    k = 2 / (n + 1)
    for column in columns:
        x = df[column].to_numpy(dtype=float)
        e = x.copy()
        e[n - 1] = x[0:n - 2].mean()
        for i in range(n, len(x)):
            e[i] = (x[i] - e[i - 1]) * k + e[i - 1]
        df['EMA_' + column] = e
    return df


def create_df_antigo(fundo):
    df = pd.read_csv(f'../Data/{fundo}_Daily.csv', sep="\t")
    df.columns = ns_pred['dfColumns']
    df = removeColumns(df, ['tickvol', 'volume', 'spread'])
    df = ema_antiga(df, ns_pred['DAYS'], ns_pred['newColumns'])
    df = calculateBB(df, ns_pred['DAYS'], ns_pred['newColumns'], shift=0)
    df = addPreviousDays(df, ns_pred['DAYS'], ns_pred['newColumns'])
    return getPeriod(df, '2017.06.01', '2021.06.01', True)


def roda_exp041(df, normalization, semente):
    np.random.seed(semente)  # RandomForestRegressor sem random_state usa o gerador global
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        a, b, c, d, e, f = exp041(df, normalizer=normalization)
    r = pd.DataFrame()
    r['date'] = getPeriod(df, TEST_BEGIN, TEST_END)['date']
    r['high_pred'] = c[:, 0]
    r['low_pred'] = c[:, 1]
    r['uncertainty_high'] = e[:, 0]
    r['uncertainty_low'] = e[:, 1]
    r['uncertainty_mean'] = (r['uncertainty_high'] + r['uncertainty_low']) / 2
    r['uncertainty_valid_mean'] = (f[:, 0] + f[:, 1]) / 2
    r['high'] = d[:, 0] if normalization != "" else d['high']
    r['low'] = d[:, 1] if normalization != "" else d['low']
    return r


def pkl_antigo(fundo, normalization):
    caminho = f'DayTradeSystem/Data/{fundo}_Pred_with_confidence_and_valid_{normalization}.pkl'
    raiz = subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip()
    dados = subprocess.check_output(['git', '-C', raiz, 'show', f'{GIT_REF_ANTIGA}:{caminho}'])
    return pd.read_pickle(io.BytesIO(dados))


def erros(r):
    return (mape(r['high'], r['high_pred'])[0], mape(r['low'], r['low_pred'])[0])


# ---------------------------------------------------------------- backtest
ns_ts = dict(globals())
_c1 = celula('TradeSystem.ipynb', 'def getPeriod2(')
exec(_c1[_c1.index('def getPeriod2('):], ns_ts)  # só a função (a célula também importa mplfinance)
exec(celula('TradeSystem.ipynb', "dfColumns = ['date','time'"), ns_ts)
exec(celula('TradeSystem.ipynb', 'def buy(value'), ns_ts)
exec(celula('TradeSystem.ipynb', 'def runStrategy('), ns_ts)
exec(celula('TradeSystem.ipynb', 'def calcular_score('), ns_ts)
exec(celula('TradeSystem.ipynb', 'def calculateDrawdown('), ns_ts)
runStrategy, calculateDrawdown, calcular_score, getPeriod2 = (
    ns_ts['runStrategy'], ns_ts['calculateDrawdown'], ns_ts['calcular_score'], ns_ts['getPeriod2'])


def backtest(fundo, df_pred, m15):
    """Mesma lógica da célula 17 do TradeSystem, mas com as previsões do próprio ativo."""
    primeiro_candle = m15.groupby('date')['time'].first()
    linhas = []
    min_u, max_u = df_pred["uncertainty_valid_mean"].min(), df_pred["uncertainty_valid_mean"].max()
    steps = np.append(np.linspace(min_u, max_u, num=20), 0)
    for index, incerteza in enumerate(steps):
        if incerteza == 0:
            usado = "Incerteza não utilizada"
            ordens, dias = runStrategy(df_pred, m15, 500000, 0.02, 0.01, False, 0)
        else:
            usado = f"Intervalo: {(index + 1) * 5:.2f}%"
            ordens, dias = runStrategy(df_pred, m15, 500000, 0.02, 0.01, True, incerteza)
        if not ordens.empty:
            final = ordens.tail(1)['Amount'].iloc[0]
            acuracia = round(100 * len(ordens[ordens['profit'] > 0].index) / len(ordens.index), 2)
            vendas = int((ordens['op1'] == 'Sell').sum())
            vendas_1o = int(((ordens['op1'] == 'Sell') &
                             (ordens['time_op1'] == ordens['date'].map(primeiro_candle))).sum())
            n_ops = len(ordens)
        else:
            final, acuracia, dias, vendas, vendas_1o, n_ops = 500000, 0, 0, 0, 0, 0
        curva = pd.concat([pd.DataFrame([{'date': TEST_BEGIN, 'Amount': 500000}]),
                           ordens[['date', 'Amount']] if not ordens.empty else pd.DataFrame()],
                          ignore_index=True)
        if TEST_END not in curva['date'].astype(str).values:
            curva = pd.concat([curva, pd.DataFrame([{'date': TEST_END, 'Amount': final}])], ignore_index=True)
        _, max_dd = calculateDrawdown(curva)
        linhas.append({
            "Fundo": fundo, "Incerteza Threshold": usado, "Capital Final": round(final, 2),
            "Acurácia (%)": acuracia, "TradedDays": dias, "Operações": n_ops,
            "Vendas a descoberto": vendas, "Vendas no 1º candle": vendas_1o,
            "MaxDD": max_dd, "FinalScore": calcular_score(final, acuracia, max_dd),
        })
    return linhas


def main():
    os.makedirs(SAIDA, exist_ok=True)
    linhas_erro, linhas_vaz, linhas_bt = [], [], []

    for i, fundo in enumerate(ATIVOS):
        df_novo = create_df(fundo)
        df_vazado = create_df_antigo(fundo)
        m15 = pd.read_csv(f'../Data/{fundo}_M15.csv', sep="\t")
        m15.columns = ns_ts['dfColumns']
        m15 = removeColumns(m15, ['tickvol', 'volume', 'spread'])
        m15 = getPeriod2(m15, TEST_BEGIN, TEST_END)

        for j, norm in enumerate(NORMALIZACOES):
            semente = SEED + 10 * i + j
            novo = roda_exp041(df_novo, norm, semente)
            novo.to_pickle(f'../Data/{fundo}_Pred_with_confidence_and_valid_{norm}.pkl')
            antigo = pkl_antigo(fundo, norm)

            ea, en = erros(antigo), erros(novo)
            linhas_erro.append({
                "Fundo": fundo, "Normalização": NOME_NORM[norm],
                "MAPE máxima antigo (%)": ea[0], "MAPE máxima novo (%)": en[0],
                "MAPE mínima antigo (%)": ea[1], "MAPE mínima novo (%)": en[1],
                "high_pred médio antigo": antigo['high_pred'].mean(),
                "high_pred médio novo": novo['high_pred'].mean(),
                "high real médio": novo['high'].mean(),
            })

            if norm == "":
                # Mesmo código e mesma semente, só trocando os indicadores: isola o vazamento
                vazado = roda_exp041(df_vazado, norm, semente)
                ev = erros(vazado)
                linhas_vaz.append({"Fundo": fundo,
                                   "MAPE máxima com vazamento (%)": ev[0], "MAPE máxima sem vazamento (%)": en[0],
                                   "MAPE mínima com vazamento (%)": ev[1], "MAPE mínima sem vazamento (%)": en[1]})

            for versao, pred in (("antigo", antigo), ("novo", novo)):
                for linha in backtest(fundo, pred, m15):
                    linha.update({"Versão": versao, "Normalização": NOME_NORM[norm]})
                    linhas_bt.append(linha)
            print(f'{fundo} {NOME_NORM[norm]}: MAPE máx {ea[0]:.2f}% -> {en[0]:.2f}%, mín {ea[1]:.2f}% -> {en[1]:.2f}%', flush=True)

    erro = pd.DataFrame(linhas_erro)
    vaz = pd.DataFrame(linhas_vaz)
    bt = pd.DataFrame(linhas_bt)
    erro.to_csv(os.path.join(SAIDA, 'erro_previsao_antigo_vs_novo.csv'), index=False)
    vaz.to_csv(os.path.join(SAIDA, 'efeito_vazamento_mesma_semente.csv'), index=False)
    bt.to_csv(os.path.join(SAIDA, 'backtest_antigo_vs_novo.csv'), index=False)

    sem_filtro = bt[bt['Incerteza Threshold'] == "Incerteza não utilizada"]
    resumo = sem_filtro.pivot_table(index=['Fundo', 'Normalização'], columns='Versão',
                                    values=['Capital Final', 'Acurácia (%)', 'Operações', 'Vendas no 1º candle', 'MaxDD'])
    resumo.to_csv(os.path.join(SAIDA, 'backtest_sem_filtro_resumo.csv'))
    print(resumo.round(2).to_string())


if __name__ == '__main__':
    main()
