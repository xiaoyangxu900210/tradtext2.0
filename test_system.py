import asyncio
import logging
import state_manager
from event import MarketDataEvent, SignalEvent, OrderEvent, FillEvent
from okx_connector import OKXConnector
from portfolio_manager import PortfolioManager
from risk_manager import RiskManager
from strategy import MovingAverageCrossStrategy
from execution_handler import ExecutionHandler

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("SystemTest")

async def test_system():
    # 初始化数据库
    state_manager.initialize_db()
    logger.info("系统测试开始...")
    
    # 创建事件队列
    event_queue = asyncio.Queue()
    
    # 初始化各组件
    strategy = MovingAverageCrossStrategy(["BTC-USDT-SWAP"])
    connector = OKXConnector(asyncio.get_event_loop())
    portfolio = PortfolioManager(10000.0)
    risk = RiskManager(portfolio)
    executor = ExecutionHandler(connector, event_queue)
    
    # 测试数据流程
    logger.info("测试市场数据处理...")
    
    # 创建模拟市场数据事件
    market_event = MarketDataEvent(
        symbol="BTC-USDT-SWAP",
        data_type="ticker",
        data={"instId": "BTC-USDT-SWAP", "last": "42000.0"}
    )
    
    # 测试策略处理
    signals = strategy.on_data(market_event)
    logger.info(f"策略生成了{len(signals)}个交易信号")
    
    # 测试风控检查
    if signals:
        order = risk.check_signal(signals[0])
        if order:
            logger.info(f"风控通过，生成订单: {order.symbol} {order.action} {order.quantity}")
            
            # 测试订单执行
            await executor.execute_order(order, 42000.0)
            
            # 检查是否有成交事件
            if not event_queue.empty():
                fill_event = await event_queue.get()
                if isinstance(fill_event, FillEvent):
                    # 更新投资组合
                    portfolio.update_on_fill(fill_event)
                    logger.info("系统测试完成！核心功能正常工作。")
    
    logger.info("测试结束，您可以运行完整系统了。")

if __name__ == "__main__":
    try:
        asyncio.run(test_system())
    except KeyboardInterrupt:
        logger.info("测试已停止。")