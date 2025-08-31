import asyncio
import time
from datetime import datetime
from typing import Dict, Optional

from event import Event, OrderEvent, FillEvent, MarketDataEvent, SignalEvent
from okx_connector import OKXConnector
from state_manager import record_fill, update_position, log_message
import config

class ExecutionHandler:
    """执行引擎，负责处理订单执行"""
    
    def __init__(self, event_bus, loop: asyncio.AbstractEventLoop):
        self.event_bus = event_bus
        self.loop = loop
        self.okx_connector = OKXConnector(loop)
        self.positions: Dict[str, float] = {}
        self.avg_prices: Dict[str, float] = {}
        
        # 订阅事件
        self.event_bus.subscribe(SignalEvent, self.on_signal)
        self.event_bus.subscribe(OrderEvent, self.on_order)
        
        # 启动WebSocket连接
        self.loop.create_task(self.okx_connector.connect_ws())
        
    async def on_signal(self, event: SignalEvent):
        """处理交易信号，生成订单"""
        log_message("INFO", f"接收到信号: {event.symbol}, {event.action}, {event.quantity}")
        
        # 根据信号生成订单事件
        order_event = OrderEvent(
            timestamp=datetime.now(),
            symbol=event.symbol,
            action=event.action,
            quantity=event.quantity,
            order_type="MARKET",  # 使用市价单
            price=None  # 市价单不需要指定价格
        )
        
        # 发布订单事件
        self.event_bus.publish(order_event)
    
    async def on_order(self, event: OrderEvent):
        """处理订单事件，执行订单"""
        log_message("INFO", f"执行订单: {event.symbol}, {event.action}, {event.quantity}")
        
        try:
            # 构建订单详情
            order_details = {
                "symbol": event.symbol,
                "side": "buy" if event.action == "BUY" else "sell",
                "type": event.order_type.lower(),
                "quantity": event.quantity,
                "price": event.price
            }
            
            # 通过OKX连接器下单
            if config.IS_DEMO_TRADING:
                # 模拟交易模式
                result = await self.okx_connector.place_order(order_details)
                log_message("INFO", f"模拟下单结果: {result}")
                
                # 模拟成交事件
                fill_price = 0  # 简单起见，实际应用中应获取真实价格
                fill_quantity = event.quantity
                commission = 0.01  # 假设手续费率为1%
                
                # 生成成交事件
                fill_event = FillEvent(
                    timestamp=datetime.now(),
                    symbol=event.symbol,
                    action=event.action,
                    quantity=fill_quantity,
                    price=fill_price if fill_price > 0 else 1.0,  # 默认价格为1.0
                    commission=commission * fill_quantity
                )
                
                # 更新仓位
                self._update_position(event.symbol, event.action, fill_quantity, fill_price)
                
                # 记录成交
                record_fill(fill_event)
                
                # 发布成交事件
                self.event_bus.publish(fill_event)
            else:
                # 实盘交易模式（待实现）
                # result = await self.okx_connector.place_order(order_details)
                log_message("INFO", "实盘交易模式，此功能尚未实现")
        except Exception as e:
            log_message("ERROR", f"下单失败: {str(e)}")
    
    def _update_position(self, symbol: str, action: str, quantity: float, price: float):
        """更新持仓信息"""
        # 计算新的持仓量
        if symbol not in self.positions:
            self.positions[symbol] = 0
            self.avg_prices[symbol] = 0
        
        current_qty = self.positions[symbol]
        new_qty = current_qty + (quantity if action == "BUY" else -quantity)
        
        # 计算平均价格
        if new_qty != 0:
            # 如果方向相同或从空仓变为持仓，计算新的平均价格
            if (current_qty > 0 and action == "BUY") or (current_qty < 0 and action == "SELL") or current_qty == 0:
                total_value = current_qty * self.avg_prices[symbol] + quantity * price
                self.avg_prices[symbol] = total_value / new_qty
            # 如果方向相反，部分平仓，平均价格不变
        else:
            # 平仓，平均价格重置为0
            self.avg_prices[symbol] = 0
        
        # 更新持仓量
        self.positions[symbol] = new_qty
        
        # 更新数据库中的持仓信息
        update_position(symbol, new_qty, self.avg_prices[symbol])
        
        log_message("INFO", f"更新持仓: {symbol}, 数量: {new_qty}, 均价: {self.avg_prices[symbol]}")

class DataHandler:
    """数据处理器，负责获取和处理市场数据"""
    
    def __init__(self, event_bus, loop: asyncio.AbstractEventLoop, symbols: list):
        self.event_bus = event_bus
        self.loop = loop
        self.symbols = symbols
        self.okx_connector = OKXConnector(loop)
        
        # 为每个交易对订阅K线数据
        public_channels = []
        for symbol in symbols:
            # 订阅1分钟K线
            public_channels.append({"channel": "candle1m", "instId": symbol})
        
        self.okx_connector.public_channels = public_channels
        
        # 启动数据获取任务
        self.loop.create_task(self._fetch_data())
    
    async def _fetch_data(self):
        """获取市场数据并发布事件"""
        # 连接WebSocket
        await self.okx_connector.connect_ws()
        
        # 持续从队列中获取数据
        while True:
            try:
                data = await self.okx_connector.data_queue.get()
                if 'data' in data and data['arg']['channel'] == 'candle1m':
                    # 解析K线数据
                    for candle in data['data']:
                        # 构建K线数据事件
                        market_data_event = MarketDataEvent(
                            timestamp=datetime.now(),
                            symbol=data['arg']['instId'],
                            data={
                                'timestamp': int(candle[0]),
                                'open': candle[1],
                                'high': candle[2],
                                'low': candle[3],
                                'close': candle[4],
                                'volume': candle[5]
                            }
                        )
                        
                        # 发布市场数据事件
                        self.event_bus.publish(market_data_event)
            except Exception as e:
                log_message("ERROR", f"处理市场数据时出错: {str(e)}")
            
            # 短暂暂停避免CPU占用过高
            await asyncio.sleep(0.01)