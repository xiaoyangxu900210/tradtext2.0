import pandas as pd
import pandas_ta as ta
from collections import deque
from typing import List, Any
from event import SignalEvent, MarketDataEvent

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