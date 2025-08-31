from abc import ABC, abstractmethod
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from collections import deque

# 导入技术分析库
try:
    import pandas_ta as ta
except ImportError:
    print("警告: pandas_ta库未安装，某些技术指标可能无法使用")

from event import SignalEvent, MarketDataEvent
from state_manager import update_position
from abc import ABC, abstractmethod

class Strategy(ABC):
    """策略基类，所有具体策略都应继承此类"""
    
    def __init__(self, symbol: str, params: Dict):
        self.symbol = symbol
        self.params = params
        self.bars = pd.DataFrame()
        self.position = 0  # 当前持仓量
        
    @abstractmethod
    def on_bar(self, event) -> Optional[SignalEvent]:
        """处理新的K线数据并生成交易信号"""
        pass
    
    def update_bars(self, data: Dict) -> None:
        """更新K线数据"""
        # 转换数据格式并添加到bars DataFrame
        timestamp = datetime.fromtimestamp(data['timestamp'] / 1000)
        new_bar = pd.DataFrame({
            'timestamp': [timestamp],
            'open': [float(data['open'])],
            'high': [float(data['high'])],
            'low': [float(data['low'])],
            'close': [float(data['close'])],
            'volume': [float(data['volume'])]
        }).set_index('timestamp')
        
        if self.bars.empty:
            self.bars = new_bar
        else:
            self.bars = pd.concat([self.bars, new_bar]).last('1d')  # 只保留最近1天的数据

class MovingAverageCrossover(Strategy):
    """移动平均线交叉策略"""
    
    def __init__(self, symbol: str, params: Dict = None):
        # 设置默认参数
        default_params = {
            'short_window': 5,
            'long_window': 20,
            'trade_size': 1.0
        }
        if params:
            default_params.update(params)
        
        super().__init__(symbol, default_params)
        self.name = "移动平均线交叉策略"
    
    def on_bar(self, event) -> Optional[SignalEvent]:
        # 更新K线数据
        self.update_bars(event.data)
        
        # 数据不足时不生成信号
        if len(self.bars) < self.params['long_window']:
            return None
        
        # 计算移动平均线
        short_ma = self.bars['close'].rolling(window=self.params['short_window']).mean()
        long_ma = self.bars['close'].rolling(window=self.params['long_window']).mean()
        
        # 生成交易信号：金叉买入，死叉卖出
        if short_ma.iloc[-1] > long_ma.iloc[-1] and short_ma.iloc[-2] <= long_ma.iloc[-2]:
            # 金叉，买入信号
            if self.position <= 0:
                action = "BUY"
                self.position = self.params['trade_size']
                return SignalEvent(
                    timestamp=datetime.now(),
                    symbol=self.symbol,
                    action=action,
                    quantity=self.params['trade_size']
                )
        elif short_ma.iloc[-1] < long_ma.iloc[-1] and short_ma.iloc[-2] >= long_ma.iloc[-2]:
            # 死叉，卖出信号
            if self.position >= 0:
                action = "SELL"
                self.position = -self.params['trade_size']
                return SignalEvent(
                    timestamp=datetime.now(),
                    symbol=self.symbol,
                    action=action,
                    quantity=self.params['trade_size']
                )
        
        return None

class RSI_Strategy(Strategy):
    """RSI相对强弱指标策略"""
    
    def __init__(self, symbol: str, params: Dict = None):
        default_params = {
            'rsi_period': 14,
            'overbought': 70,
            'oversold': 30,
            'trade_size': 1.0
        }
        if params:
            default_params.update(params)
            
        super().__init__(symbol, default_params)
        self.name = "RSI策略"
    
    def on_bar(self, event) -> Optional[SignalEvent]:
        self.update_bars(event.data)
        
        if len(self.bars) < self.params['rsi_period'] + 1:
            return None
        
        # 计算RSI
        try:
            # 使用pandas_ta计算RSI
            if 'ta' in globals():
                rsi = ta.rsi(self.bars['close'], length=self.params['rsi_period'])
                self.bars['rsi'] = rsi
            else:
                # 手动计算RSI作为备选
                delta = self.bars['close'].diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=self.params['rsi_period']).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=self.params['rsi_period']).mean()
                rs = gain / loss
                rsi = 100 - (100 / (1 + rs))
                self.bars['rsi'] = rsi
        except Exception as e:
            print(f"计算RSI时出错: {e}")
            return None
        
        # 生成交易信号
        if self.bars['rsi'].iloc[-1] < self.params['oversold'] and self.position <= 0:
            # 超卖，买入信号
            self.position = self.params['trade_size']
            return SignalEvent(
                timestamp=datetime.now(),
                symbol=self.symbol,
                action="BUY",
                quantity=self.params['trade_size']
            )
        elif self.bars['rsi'].iloc[-1] > self.params['overbought'] and self.position >= 0:
            # 超买，卖出信号
            self.position = -self.params['trade_size']
            return SignalEvent(
                timestamp=datetime.now(),
                symbol=self.symbol,
                action="SELL",
                quantity=self.params['trade_size']
            )
        
        return None

class MACD_Strategy(Strategy):
    """MACD指标策略"""
    
    def __init__(self, symbol: str, params: Dict = None):
        default_params = {
            'fast_period': 12,
            'slow_period': 26,
            'signal_period': 9,
            'trade_size': 1.0
        }
        if params:
            default_params.update(params)
            
        super().__init__(symbol, default_params)
        self.name = "MACD策略"
    
    def on_bar(self, event) -> Optional[SignalEvent]:
        self.update_bars(event.data)
        
        if len(self.bars) < self.params['slow_period'] + self.params['signal_period']:
            return None
        
        # 计算MACD
        try:
            if 'ta' in globals():
                macd = ta.macd(
                    self.bars['close'], 
                    fast=self.params['fast_period'],
                    slow=self.params['slow_period'],
                    signal=self.params['signal_period']
                )
                self.bars['macd'] = macd[f'MACD_{self.params["fast_period"]}_{self.params["slow_period"]}_{self.params["signal_period"]}']
                self.bars['signal'] = macd[f'MACDs_{self.params["fast_period"]}_{self.params["slow_period"]}_{self.params["signal_period"]}']
                self.bars['histogram'] = macd[f'MACDh_{self.params["fast_period"]}_{self.params["slow_period"]}_{self.params["signal_period"]}']
            else:
                # 手动计算MACD作为备选
                exp1 = self.bars['close'].ewm(span=self.params['fast_period'], adjust=False).mean()
                exp2 = self.bars['close'].ewm(span=self.params['slow_period'], adjust=False).mean()
                self.bars['macd'] = exp1 - exp2
                self.bars['signal'] = self.bars['macd'].ewm(span=self.params['signal_period'], adjust=False).mean()
                self.bars['histogram'] = self.bars['macd'] - self.bars['signal']
        except Exception as e:
            print(f"计算MACD时出错: {e}")
            return None
        
        # 生成交易信号：MACD线金叉信号线买入，死叉卖出
        if (self.bars['macd'].iloc[-1] > self.bars['signal'].iloc[-1] and 
            self.bars['macd'].iloc[-2] <= self.bars['signal'].iloc[-2] and 
            self.position <= 0):
            # 金叉，买入信号
            self.position = self.params['trade_size']
            return SignalEvent(
                timestamp=datetime.now(),
                symbol=self.symbol,
                action="BUY",
                quantity=self.params['trade_size']
            )
        elif (self.bars['macd'].iloc[-1] < self.bars['signal'].iloc[-1] and 
              self.bars['macd'].iloc[-2] >= self.bars['signal'].iloc[-2] and 
              self.position >= 0):
            # 死叉，卖出信号
            self.position = -self.params['trade_size']
            return SignalEvent(
                timestamp=datetime.now(),
                symbol=self.symbol,
                action="SELL",
                quantity=self.params['trade_size']
            )
        
        return None

class BollingerBands_Strategy(Strategy):
    """布林带策略"""
    
    def __init__(self, symbol: str, params: Dict = None):
        default_params = {
            'window': 20,
            'std_dev': 2,
            'trade_size': 1.0
        }
        if params:
            default_params.update(params)
            
        super().__init__(symbol, default_params)
        self.name = "布林带策略"
    
    def on_bar(self, event) -> Optional[SignalEvent]:
        self.update_bars(event.data)
        
        if len(self.bars) < self.params['window']:
            return None
        
        # 计算布林带
        try:
            if 'ta' in globals():
                bbands = ta.bbands(
                    self.bars['close'], 
                    length=self.params['window'],
                    std=self.params['std_dev']
                )
                self.bars['upper_band'] = bbands[f'BBU_{self.params["window"]}_{self.params["std_dev"]}']
                self.bars['middle_band'] = bbands[f'BBM_{self.params["window"]}_{self.params["std_dev"]}']
                self.bars['lower_band'] = bbands[f'BBL_{self.params["window"]}_{self.params["std_dev"]}']
            else:
                # 手动计算布林带
                self.bars['middle_band'] = self.bars['close'].rolling(window=self.params['window']).mean()
                self.bars['std'] = self.bars['close'].rolling(window=self.params['window']).std()
                self.bars['upper_band'] = self.bars['middle_band'] + (self.bars['std'] * self.params['std_dev'])
                self.bars['lower_band'] = self.bars['middle_band'] - (self.bars['std'] * self.params['std_dev'])
        except Exception as e:
            print(f"计算布林带时出错: {e}")
            return None
        
        # 生成交易信号：价格跌破下轨买入，突破上轨卖出
        if (self.bars['close'].iloc[-1] < self.bars['lower_band'].iloc[-1] and 
            self.bars['close'].iloc[-2] >= self.bars['lower_band'].iloc[-2] and 
            self.position <= 0):
            # 跌破下轨，买入信号
            self.position = self.params['trade_size']
            return SignalEvent(
                timestamp=datetime.now(),
                symbol=self.symbol,
                action="BUY",
                quantity=self.params['trade_size']
            )
        elif (self.bars['close'].iloc[-1] > self.bars['upper_band'].iloc[-1] and 
              self.bars['close'].iloc[-2] <= self.bars['upper_band'].iloc[-2] and 
              self.position >= 0):
            # 突破上轨，卖出信号
            self.position = -self.params['trade_size']
            return SignalEvent(
                timestamp=datetime.now(),
                symbol=self.symbol,
                action="SELL",
                quantity=self.params['trade_size']
            )
        
        return None

class BaseStrategy:
    def __init__(self, symbols: List[str]):
        self.symbols = symbols
        
    def on_data(self, market_event: MarketDataEvent) -> List[SignalEvent]:
        raise NotImplementedError

class MovingAverageCrossStrategy(BaseStrategy):
    def __init__(self, symbols: List[str], ma_short=10, ma_long=30):
        super().__init__(symbols)
        self.ma_short = ma_short
        self.ma_long = ma_long
        self.prices: dict[str, deque] = {s: deque(maxlen=ma_long) for s in symbols}
        self.invested: dict[str, bool] = {s: False for s in symbols}
        
    def on_data(self, market_event: MarketDataEvent) -> List[SignalEvent]:
        if market_event.data_type != 'ticker':
            return []
        
        symbol = market_event.symbol
        price = float(market_event.data['last'])
        
        self.prices[symbol].append(price)
        
        if len(self.prices[symbol]) < self.ma_long:
            return []
        
        series = pd.Series(list(self.prices[symbol]))
        short_ma = series.rolling(self.ma_short).mean().iloc[-1]
        long_ma = series.rolling(self.ma_long).mean().iloc[-1]
        
        signals = []
        if short_ma > long_ma and not self.invested[symbol]:
            signals.append(SignalEvent(symbol=symbol, action='BUY', quantity=0.001))
            self.invested[symbol] = True
        elif short_ma < long_ma and self.invested[symbol]:
            signals.append(SignalEvent(symbol=symbol, action='SELL', quantity=0.001))
            self.invested[symbol] = False
        
        return signals

class RegimeFilteredStrategy(BaseStrategy): 
    def __init__(self, symbols: List[str], ma_short=10, ma_long=30, bbands_len=20, adx_len=14, regime_threshold=25): 
        super().__init__(symbols) 
        self.ma_short, self.ma_long = ma_short, ma_long 
        self.bbands_len, self.adx_len = bbands_len, adx_len 
        self.regime_threshold = regime_threshold 
        self.klines: dict[str, pd.DataFrame] = {s: pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume']) for s in symbols} 
        self.invested: dict[str, Union[str, None]] = {s: None for s in symbols} 

    def on_data(self, market_event: MarketDataEvent) -> List[SignalEvent]: 
        if market_event.data_type != 'kline_1m': 
            return [] 
        symbol = market_event.symbol 
        new_kline = market_event.data 
        df = self.klines[symbol] 
        df.loc[len(df)] = list(new_kline.values()) 
        if len(df) > 100: 
            self.klines[symbol] = df.iloc[-100:].reset_index(drop=True) 
        if len(df) < self.ma_long: 
            return [] 
            
        df.ta.adx(length=self.adx_len, append=True) 
        df.ta.bbands(length=self.bbands_len, append=True) 
        df.ta.ema(length=self.ma_short, append=True) 
        df.ta.ema(length=self.ma_long, append=True) 
        latest = df.iloc[-1] 
        signals = [] 

        if latest[f'ADX_{self.adx_len}'] > self.regime_threshold: 
            if self.invested[symbol] == 'REVERSION': 
                signals.append(SignalEvent(symbol=symbol, action='SELL', quantity=0.001)) 
                self.invested[symbol] = None 
                return signals 
            if latest[f'EMA_{self.ma_short}'] > latest[f'EMA_{self.ma_long}'] and not self.invested[symbol]: 
                signals.append(SignalEvent(symbol=symbol, action='BUY', quantity=0.001)) 
                self.invested[symbol] = 'TREND' 
            elif latest[f'EMA_{self.ma_short}'] < latest[f'EMA_{self.ma_long}'] and self.invested[symbol]: 
                signals.append(SignalEvent(symbol=symbol, action='SELL', quantity=0.001)) 
                self.invested[symbol] = None 
        else: 
            if self.invested[symbol] == 'TREND': 
                signals.append(SignalEvent(symbol=symbol, action='SELL', quantity=0.001)) 
                self.invested[symbol] = None 
                return signals 
            price, lower_band, upper_band = latest['close'], latest[f'BBL_{self.bbands_len}_2.0'], latest[f'BBU_{self.bbands_len}_2.0'] 
            if price < lower_band and not self.invested[symbol]: 
                signals.append(SignalEvent(symbol=symbol, action='BUY', quantity=0.001)) 
                self.invested[symbol] = 'REVERSION' 
            elif price > upper_band and self.invested[symbol]: 
                signals.append(SignalEvent(symbol=symbol, action='SELL', quantity=0.001)) 
                self.invested[symbol] = None 
        return signals 

class OrderBookImbalanceStrategy(BaseStrategy): 
    def __init__(self, symbols: List[str], depth: int = 10, obi_threshold: float = 0.4): 
        super().__init__(symbols) 
        self.depth = depth 
        self.obi_threshold = obi_threshold 
        self.invested: dict[str, bool] = {s: False for s in symbols} 

    def on_data(self, market_event: MarketDataEvent) -> List[SignalEvent]: 
        if market_event.data_type != 'order_book': 
            return [] 
        symbol, data = market_event.symbol, market_event.data 
        bids = data['bids'] 
        asks = data['asks'] 
        bid_volume = sum(float(p) * float(q) for p, q, _, _ in bids[:self.depth]) 
        ask_volume = sum(float(p) * float(q) for p, q, _, _ in asks[:self.depth]) 
        if (bid_volume + ask_volume) == 0: 
            return [] 
        obi = (bid_volume - ask_volume) / (bid_volume + ask_volume) 
        signals = [] 
        if obi > self.obi_threshold and not self.invested[symbol]: 
            print(f"[{symbol}] OBI: {obi:.2f} > {self.obi_threshold}. BUY Signal.") 
            signals.append(SignalEvent(symbol=symbol, action='BUY', quantity=0.001)) 
            self.invested[symbol] = True 
        elif obi < -self.obi_threshold and self.invested[symbol]: 
            print(f"[{symbol}] OBI: {obi:.2f} < {-self.obi_threshold}. SELL Signal (Exit).") 
            signals.append(SignalEvent(symbol=symbol, action='SELL', quantity=0.001)) 
            self.invested[symbol] = False

# 策略工厂，用于根据策略名称创建策略实例
def create_strategy(strategy_name: str, symbol: str, params: Dict = None) -> Strategy:
    """
    根据策略名称创建策略实例
    
    参数:
        strategy_name: 策略名称，支持 'ma_crossover', 'rsi', 'macd', 'bollinger_bands'
        symbol: 交易对
        params: 策略参数
    
    返回:
        策略实例
    """
    strategies = {
        'ma_crossover': MovingAverageCrossover,
        'rsi': RSI_Strategy,
        'macd': MACD_Strategy,
        'bollinger_bands': BollingerBands_Strategy
    }
    
    if strategy_name.lower() not in strategies:
        raise ValueError(f"不支持的策略名称: {strategy_name}. 支持的策略: {list(strategies.keys())}")
    
    return strategies[strategy_name.lower()](symbol, params)

# 创建一个新的策略工厂函数，支持新的策略类型
def create_base_strategy(strategy_name: str, symbols: List[str], params: Dict = None) -> BaseStrategy:
    """
    根据策略名称创建BaseStrategy类型的策略实例
    
    参数:
        strategy_name: 策略名称，支持 'base_ma_crossover', 'regime_filtered', 'order_book_imbalance'
        symbols: 交易对列表
        params: 策略参数
    
    返回:
        BaseStrategy实例
    """
    strategies = {
        'base_ma_crossover': MovingAverageCrossStrategy,
        'regime_filtered': RegimeFilteredStrategy,
        'order_book_imbalance': OrderBookImbalanceStrategy
    }
    
    if strategy_name.lower() not in strategies:
        raise ValueError(f"不支持的策略名称: {strategy_name}. 支持的策略: {list(strategies.keys())}")
    
    if params:
        return strategies[strategy_name.lower()](symbols, **params)
    else:
        return strategies[strategy_name.lower()](symbols)