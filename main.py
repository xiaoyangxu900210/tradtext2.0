import asyncio  # 添加这一行
import state_manager
import external_data_fetcher
import config
from event import MarketDataEvent, SignalEvent, OrderEvent, FillEvent
from okx_connector import OKXConnector
from portfolio_manager import PortfolioManager
from risk_manager import RiskManager
from strategy import MovingAverageCrossStrategy, RegimeFilteredStrategy, OrderBookImbalanceStrategy
from execution_handler import ExecutionHandler
from typing import Dict, List, Any

# --- 选择要运行的策略 ---
# 请注释掉不运行的策略，每次只运行一个
STRATEGY_TO_RUN = "MovingAverageCrossStrategy"
# STRATEGY_TO_RUN = "RegimeFilteredStrategy"
# STRATEGY_TO_RUN = "OrderBookImbalanceStrategy"

def get_strategy_and_channels() -> (Any, List[Dict[str, str]]):
    """根据选择的策略返回实例和所需的WebSocket频道"""
    channels = []
    if STRATEGY_TO_RUN == "MovingAverageCrossStrategy":
        channels = [{"channel": "tickers", "instId": symbol} for symbol in config.SYMBOLS_TO_TRADE]
        return MovingAverageCrossStrategy(config.SYMBOLS_TO_TRADE), channels
    elif STRATEGY_TO_RUN == "RegimeFilteredStrategy":
        channels = [{"channel": "candle1m", "instId": symbol} for symbol in config.SYMBOLS_TO_TRADE]
        return RegimeFilteredStrategy(config.SYMBOLS_TO_TRADE), channels
    elif STRATEGY_TO_RUN == "OrderBookImbalanceStrategy":
        channels = [{"channel": "books", "instId": symbol} for symbol in config.SYMBOLS_TO_TRADE]
        return OrderBookImbalanceStrategy(config.SYMBOLS_TO_TRADE), channels
    raise ValueError("未选择有效的策略")


async def run_external_data_fetcher():
    while True:
        try:
            state_manager.log_message("INFO", "开始获取宏观经济数据。")
            latest_prices = external_data_fetcher.get_latest_indices_prices()
            if any(latest_prices.values()):
                for symbol, price in latest_prices.items():
                    state_manager.update_index_price(symbol, price)
                state_manager.log_message("INFO", f"宏观数据更新成功: {latest_prices}")
            else:
                state_manager.log_message("WARNING", "未能获取到宏观经济数据。")
            await asyncio.sleep(15 * 60)
        except Exception as e:
            state_manager.log_message("ERROR", f"获取宏观数据任务失败: {e}")
            await asyncio.sleep(60)

async def main():
    state_manager.initialize_db()
    state_manager.log_message("INFO", "系统启动...")
    loop = asyncio.get_event_loop()
    event_queue = asyncio.Queue()

    strategy, channels_to_sub = get_strategy_and_channels()
    print(f"已选择策略: {STRATEGY_TO_RUN}, 订阅频道: {[c['channel'] for c in channels_to_sub]}")

    connector = OKXConnector(loop, public_channels=channels_to_sub)
    portfolio = PortfolioManager(config.INITIAL_EQUITY)
    risk = RiskManager(portfolio)
    executor = ExecutionHandler(connector, event_queue)
    connector.data_queue = event_queue

    loop.create_task(run_external_data_fetcher())
    await connector.connect_ws()
    
    print("系统启动成功，等待事件...")

    while True:
        try:
            event = await event_queue.get()
            
            # 路由原始数据到策略层
            if isinstance(event, dict):
                arg = event.get('arg', {})
                data = event.get('data', [])
                if arg.get('channel') == 'tickers':
                    for ticker_data in data:
                        market_event = MarketDataEvent(symbol=ticker_data['instId'], data_type='ticker', data=ticker_data)
                        signals = strategy.on_data(market_event)
                        for signal in signals: await event_queue.put(signal)
                elif arg.get('channel') == 'candle1m':
                    for kline_data in data:
                        market_event = MarketDataEvent(symbol=arg['instId'], data_type='kline_1m', data={
                            'open': float(kline_data[1]), 'high': float(kline_data[2]), 'low': float(kline_data[3]),
                            'close': float(kline_data[4]), 'volume': float(kline_data[5])
                        })
                        signals = strategy.on_data(market_event)
                        for signal in signals: await event_queue.put(signal)
                elif arg.get('channel') == 'books':
                    for book_data in data:
                        market_event = MarketDataEvent(symbol=arg['instId'], data_type='order_book', data=book_data)
                        signals = strategy.on_data(market_event)
                        for signal in signals: await event_queue.put(signal)
                
            # 路由内部事件
            elif isinstance(event, SignalEvent):
                order = risk.check_signal(event)
                if order: await event_queue.put(order)
            elif isinstance(event, OrderEvent):
                latest_price = float(strategy.prices[event.symbol][-1])
                await executor.execute_order(event, latest_price)
            elif isinstance(event, FillEvent):
                portfolio.update_on_fill(event)

        except Exception as e:
            state_manager.log_message("ERROR", f"主循环发生严重错误: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        state_manager.log_message("INFO", "系统已手动停止。")
        print("\n系统已手动停止。")