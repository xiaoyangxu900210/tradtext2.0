from datetime import datetime
import logging
from typing import Optional
from event import SignalEvent, OrderEvent

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class RiskManager:
    "风控管理器，负责检查和控制交易风险"
    
    def __init__(self, portfolio_manager):
        self.portfolio_manager = portfolio_manager
        
        # 风控参数
        self.max_order_size_btc = 0.1  # BTC最大单笔交易数量
        self.max_position_btc = 0.5   # BTC最大持仓数量
        self.max_daily_loss = 0.05     # 每日最大亏损比例(5%)
        self.max_drawdown = 0.10       # 最大回撤比例(10%)
        self.max_leverage = 3.0        # 最大杠杆倍数
        self.max_position_percent = 0.2 # 单个交易对最大仓位比例(20%)
        
        # 记录每日起始权益
        self.daily_starting_equity = portfolio_manager.current_equity
    
    def check_signal(self, signal: SignalEvent) -> Optional[OrderEvent]:
        "检查交易信号是否符合风控规则"
        try:
            # 1. 检查订单大小限制
            if "BTC" in signal.symbol and signal.quantity > self.max_order_size_btc:
                logger.warning(f"[RISK] 订单被拒: {signal.symbol} 数量 {signal.quantity} 超过单笔最大限制 {self.max_order_size_btc}")
                return None
            
            # 2. 检查持仓限制
            current_position = self.portfolio_manager.get_position(signal.symbol)['quantity']
            if signal.action == 'BUY':
                new_position = current_position + signal.quantity
                if "BTC" in signal.symbol and new_position > self.max_position_btc:
                    logger.warning(f"[RISK] 订单被拒: {signal.symbol} 买入后将超过最大持仓限制 {self.max_position_btc}")
                    return None
            else:
                # 检查是否有足够的持仓可以卖出
                if current_position < signal.quantity:
                    logger.warning(f"[RISK] 订单被拒: {signal.symbol} 卖出数量 {signal.quantity} 超过当前持仓 {current_position}")
                    return None
            
            # 通过所有风控检查
            logger.info(f"[RISK] 信号通过风控: {signal.symbol} {signal.action} {signal.quantity}")
            
            # 创建订单事件
            return OrderEvent(
                symbol=signal.symbol,
                action=signal.action,
                quantity=signal.quantity,
                order_type=getattr(signal, 'order_type', 'MARKET'),
                price=getattr(signal, 'price', None)
            )
        except Exception as e:
            logger.error(f"[RISK] 风控检查出错: {str(e)}")
            return None
    
    def update_daily_starting_equity(self):
        "更新每日起始权益"
        self.daily_starting_equity = self.portfolio_manager.current_equity
        logger.info(f"[RISK] 更新每日起始权益: {self.daily_starting_equity}")
    
    def get_risk_metrics(self) -> dict:
        "获取当前风险指标"
        current_equity = self.portfolio_manager.current_equity
        daily_loss = (self.daily_starting_equity - current_equity) / self.daily_starting_equity if self.daily_starting_equity > 0 else 0
        
        return {
            "current_equity": current_equity,
            "daily_loss": daily_loss,
            "max_daily_loss": self.max_daily_loss,
            "max_order_size_btc": self.max_order_size_btc,
            "max_position_btc": self.max_position_btc
        }