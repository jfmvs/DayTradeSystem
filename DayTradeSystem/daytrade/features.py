"""Leitura dos dados e montagem das features diárias usadas pelo Random Forest.

Mesma lógica de create_df (Predicao_RandomForest.ipynb, célula 23), num lugar testável.
Regra: as features do dia D só podem usar a abertura de D e dados até D-1.
"""
import os

import pandas as pd

from . import PASTA_DADOS
from .indicadores import calculateEMA, calculateBB, addPreviousDays, getPeriod

COLUNAS_DIARIO = ['date', 'open', 'high', 'low', 'close', 'tickvol', 'volume', 'spread']
COLUNAS_M15 = ['date', 'time', 'open', 'high', 'low', 'close', 'tickvol', 'volume', 'spread']
COLUNAS_PRECO = ['open', 'high', 'low', 'close']
ALVOS = ['high', 'low']
# Colunas do próprio dia que o modelo não pode ver (só conhecidas no fim do pregão).
COLUNAS_DO_DIA = ['date', 'high', 'low', 'close']
DIAS = 5


def carregar_diario(ativo, pasta=PASTA_DADOS):
    df = pd.read_csv(os.path.join(pasta, f'{ativo}_Daily.csv'), sep='\t')
    df.columns = COLUNAS_DIARIO
    return df.drop(columns=['tickvol', 'volume', 'spread'])


def carregar_m15(ativo, pasta=PASTA_DADOS):
    df = pd.read_csv(os.path.join(pasta, f'{ativo}_M15.csv'), sep='\t')
    df.columns = COLUNAS_M15
    return df.drop(columns=['tickvol', 'volume', 'spread'])


def criar_features(diario, dias=DIAS):
    """Devolve o diário com EMA, Bollinger e os `dias` anteriores como colunas."""
    df = diario.copy()
    df = calculateEMA(df, dias, COLUNAS_PRECO)
    df = calculateBB(df, dias, COLUNAS_PRECO)
    df = addPreviousDays(df, dias, COLUNAS_PRECO)
    return df


def colunas_entrada(df):
    """Colunas que o modelo usa como entrada: tudo menos data e o que só se sabe no fim do dia."""
    return [c for c in df.columns if c not in COLUNAS_DO_DIA]


def criar_df(ativo, inicio='2017.06.01', fim='2021.06.01', pasta=PASTA_DADOS):
    """Equivalente a create_df(fundo) do notebook."""
    return getPeriod(criar_features(carregar_diario(ativo, pasta)), inicio, fim, True)
