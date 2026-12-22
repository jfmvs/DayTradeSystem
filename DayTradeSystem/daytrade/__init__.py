"""Código reutilizável do DayTradeSystem: indicadores, features, backtest e métricas."""
import os

PASTA_DADOS = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Data'))
ATIVOS = ['ABEV3', 'BBDC4', 'EGIE3', 'ITUB4', 'JBSS3', 'PETR4', 'VALE3']
