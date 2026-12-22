"""Backtest da estratégia intraday sobre as previsões de máxima e mínima.

Estratégia (a mesma de runStrategy, TradeSystem.ipynb):
  - compra quando o fechamento de um candle de 15 min chega à mínima prevista + margem;
  - vende a descoberto quando chega à máxima prevista - margem;
  - sai no alvo (o outro extremo previsto), no stop ou no último candle do dia.

Com Config() padrão (modo "legado") o resultado é idêntico ao runStrategy original;
tests/test_backtest.py confere isso com os dados do repositório. As opções abaixo
deixam a simulação mais próxima do que aconteceria de verdade:

  entrada='proxima_abertura'  o sinal só é conhecido no fechamento do candle, então a
                              ordem executa na abertura do candle seguinte.
  stop_no_candle=True         stop e alvo conferidos pela máxima e mínima de cada candle,
                              não só pelo fechamento. Se os dois forem tocados no mesmo
                              candle, conta o stop (hipótese conservadora). Com gap, a
                              execução é na abertura.
  custo_por_lado              fração do valor negociado paga na entrada e na saída
                              (emolumentos, corretagem). Ex.: 0.00025 = 0,025%.
  slippage                    fração de piora no preço das ordens a mercado
                              (entradas, stops e saída no fim do dia). O alvo é tratado
                              como ordem limitada, sem slippage.
"""
import math
from dataclasses import dataclass
from typing import Optional

import pandas as pd

COLUNAS_OPERACAO = ['date', 'lado', 'hora_entrada', 'preco_entrada', 'hora_saida', 'preco_saida',
                    'quantidade', 'motivo_saida', 'resultado_bruto', 'custos', 'resultado_liquido',
                    'capital', 'incerteza']


@dataclass
class Config:
    capital: float = 500_000.0
    stop: float = 0.02
    margem: float = 0.01
    limite_incerteza: Optional[float] = None
    entrada: str = 'fechamento'          # 'fechamento' (legado) ou 'proxima_abertura'
    stop_no_candle: bool = False
    custo_por_lado: float = 0.0
    slippage: float = 0.0
    lote: int = 100

    def __post_init__(self):
        if self.entrada not in ('fechamento', 'proxima_abertura'):
            raise ValueError(f'entrada inválida: {self.entrada}')


def _piora(preco, lado_ordem, slippage):
    """Preço de uma ordem a mercado com slippage contra quem executa."""
    return preco * (1 + slippage) if lado_ordem == 'compra' else preco * (1 - slippage)


def _saida(pos, c, ultimo, cfg):
    """Devolve (preço, motivo) se a posição sai neste candle, senão None."""
    compra = pos['lado'] == 'compra'
    preco_stop = pos['preco'] * (1 - cfg.stop) if compra else pos['preco'] * (1 + cfg.stop)
    alvo = pos['alvo']
    ordem_saida = 'venda' if compra else 'compra'

    if cfg.stop_no_candle:
        if (c['low'] <= preco_stop) if compra else (c['high'] >= preco_stop):
            bruto = min(c['open'], preco_stop) if compra else max(c['open'], preco_stop)
            return _piora(bruto, ordem_saida, cfg.slippage), 'stop'
        if (c['high'] >= alvo) if compra else (c['low'] <= alvo):
            return (max(c['open'], alvo) if compra else min(c['open'], alvo)), 'alvo'
    else:
        if (c['close'] < preco_stop) if compra else (c['close'] > preco_stop):
            return _piora(c['close'], ordem_saida, cfg.slippage), 'stop'
        if (c['close'] >= alvo) if compra else (c['close'] <= alvo):
            return c['close'], 'alvo'
    if ultimo:
        return _piora(c['close'], ordem_saida, cfg.slippage), 'fim_do_dia'
    return None


def rodar(previsoes, m15, cfg=None):
    """Simula a estratégia. `previsoes` tem date, high_pred, low_pred e uncertainty_mean;
    `m15` tem date, time, open, high, low, close. Devolve um DataFrame de operações."""
    cfg = cfg or Config()
    capital = cfg.capital
    operacoes = []
    por_dia = {d: g.to_dict('records') for d, g in m15.groupby('date', sort=False)}

    for p in previsoes.to_dict('records'):
        incerteza = p.get('uncertainty_mean')
        if cfg.limite_incerteza is not None and incerteza > cfg.limite_incerteza:
            continue
        candles = por_dia.get(p['date'])
        if not candles:
            continue
        nivel_compra = p['low_pred'] * (1 + cfg.margem)
        nivel_venda = p['high_pred'] * (1 - cfg.margem)
        n = len(candles)
        pos = None
        pendente = None  # lado de um sinal à espera da abertura do próximo candle

        for i, c in enumerate(candles):
            ultimo = i == n - 1
            abriu_agora = False

            if pendente is not None:
                pos = _abrir(pendente, _piora(c['open'], pendente, cfg.slippage), c, capital, cfg,
                             nivel_compra, nivel_venda, incerteza)
                pendente = None
                abriu_agora = True

            if pos is not None:
                s = _saida(pos, c, ultimo, cfg)
                if s is not None:
                    capital = _fechar(pos, s, c, capital, cfg, operacoes)
                    pos = None
                continue
            if abriu_agora:
                continue

            # Sem posição: procura sinal no fechamento deste candle.
            if c['close'] <= nivel_compra:
                lado = 'compra'
            elif c['close'] >= nivel_venda:
                lado = 'venda'
            else:
                continue

            if cfg.entrada == 'fechamento':
                if i < n - 1:
                    pos = _abrir(lado, _piora(c['close'], lado, cfg.slippage), c, capital, cfg,
                                 nivel_compra, nivel_venda, incerteza)
            elif i < n - 2:  # o candle de entrada não pode ser o último do dia
                pendente = lado

    ops = pd.DataFrame(operacoes, columns=COLUNAS_OPERACAO)
    return ops


def _abrir(lado, preco, c, capital, cfg, nivel_compra, nivel_venda, incerteza):
    lotes = math.floor(capital / (preco * cfg.lote))
    return {'lado': lado, 'preco': preco, 'hora': c['time'], 'date': c['date'],
            'quantidade': lotes * cfg.lote, 'incerteza': incerteza,
            'alvo': nivel_venda if lado == 'compra' else nivel_compra}


def _fechar(pos, saida, c, capital, cfg, operacoes):
    preco_saida, motivo = saida
    q = pos['quantidade']
    sinal = 1 if pos['lado'] == 'compra' else -1
    bruto = sinal * (preco_saida - pos['preco']) * q
    custos = cfg.custo_por_lado * q * (pos['preco'] + preco_saida)
    liquido = bruto - custos
    capital += liquido
    operacoes.append([pos['date'], pos['lado'], pos['hora'], pos['preco'], c['time'], preco_saida,
                      q, motivo, bruto, custos, liquido, capital, pos['incerteza']])
    return capital
