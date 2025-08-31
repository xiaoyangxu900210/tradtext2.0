import asyncio  # 添加这一行
import random
from datetime import datetime

class OKXConnector:
    def __init__(self, loop, public_channels=None):
        self.loop = loop
        self.public_channels = public_channels or []
        self.data_queue = None
        self.connected = False
    
    async def connect_ws(self):
        # 模拟WebSocket连接
        print("[OKX] 正在连接WebSocket...")
        await asyncio.sleep(1)
        self.connected = True
        print("[OKX] WebSocket连接成功 (模拟)")
        
        # 启动模拟数据流
        self.loop.create_task(self._simulate_data_flow())
    
    async def _simulate_data_flow(self):
        # 模拟市场数据
        while self.connected:
            if self.data_queue and random.random() < 0.2:  # 20%概率发送数据
                symbol = "BTC-USDT-SWAP"
                price = 40000 + random.uniform(-1000, 1000)
                data = {
                    'arg': {'channel': 'tickers', 'instId': symbol},
                    'data': [{
                        'instId': symbol,
                        'last': str(price),
                        'high24h': str(price + 2000),
                        'low24h': str(price - 2000),
                        'vol24h': str(random.uniform(1000, 5000))
                    }]
                }
                await self.data_queue.put(data)
            await asyncio.sleep(2)  # 每2秒检查一次
    
    async def place_order(self, order_details):
        # 模拟下单
        print(f"[OKX] 下单请求: {order_details}")
        await asyncio.sleep(0.5)
        
        # 模拟成功响应
        return {
            'status': 'success',
            'data': [{
                'ordId': f"ord_{random.randint(100000, 999999)}",
                'clOrdId': '',
                'tag': '',
                'sCode': '0',
                'sMsg': 'success'
            }]
        }
    
    async def close(self):
        self.connected = False
        print("[OKX] WebSocket连接已关闭")