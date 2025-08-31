from datetime import datetime
import asyncio  # 添加这一行
from event import OrderEvent, FillEvent

class ExecutionHandler:
    def __init__(self, connector, event_queue: asyncio.Queue):
        self.connector = connector
        self.event_queue = event_queue

    async def execute_order(self, order_event: OrderEvent, latest_price: float):
        # 模拟订单执行，不实际连接交易所
        print(f"[模拟执行] 订单: {order_event.symbol} {order_event.action} {order_event.quantity}")
        
        # 模拟成功执行
        fill_price = latest_price
        commission = fill_price * order_event.quantity * 0.0005
        fill = FillEvent(
            timestamp=datetime.now(), symbol=order_event.symbol,
            action=order_event.action, quantity=order_event.quantity,
            price=fill_price, commission=commission
        )
        
        print(f"[EXECUTION] 订单成交: {fill.symbol} {fill.action} {fill.quantity} @ {fill.price}")
        await self.event_queue.put(fill)