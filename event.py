from dataclasses import dataclass
from typing import Literal, Any

@dataclass
class Event:
    pass

@dataclass
class MarketDataEvent(Event):
    symbol: str
    data_type: str
    data: Any

@dataclass
class SignalEvent(Event):
    symbol: str
    action: Literal['BUY', 'SELL']
    quantity: float
    order_type: Literal['MARKET', 'LIMIT'] = 'MARKET'
    price: float | None = None

@dataclass
class OrderEvent(Event):
    symbol: str
    action: Literal['BUY', 'SELL']
    quantity: float
    order_type: Literal['MARKET', 'LIMIT']
    price: float | None = None

@dataclass
class FillEvent(Event):
    timestamp: Any
    symbol: str
    action: Literal['BUY', 'SELL']
    quantity: float
    price: float
    commission: float = 0.0