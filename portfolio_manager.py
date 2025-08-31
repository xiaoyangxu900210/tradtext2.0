import state_manager
from datetime import datetime  # 添加这一行

class PortfolioManager:
    def __init__(self, initial_equity: float):
        self.initial_equity = initial_equity
        self.current_equity = initial_equity
        self.positions = {}
        
        # 记录初始权益
        state_manager.update_pnl(datetime.now(), initial_equity)
    
    def update_on_fill(self, fill_event):
        # 更新持仓
        symbol = fill_event.symbol
        quantity_change = fill_event.quantity if fill_event.action == 'BUY' else -fill_event.quantity
        
        if symbol not in self.positions:
            self.positions[symbol] = {'quantity': 0, 'avg_price': 0}
        
        # 更新平均价格
        old_quantity = self.positions[symbol]['quantity']
        old_avg_price = self.positions[symbol]['avg_price']
        new_quantity = old_quantity + quantity_change
        
        if new_quantity != 0:
            self.positions[symbol]['avg_price'] = (
                old_quantity * old_avg_price + quantity_change * fill_event.price
            ) / new_quantity
        else:
            self.positions[symbol]['avg_price'] = 0
        
        self.positions[symbol]['quantity'] = new_quantity
        
        # 更新权益
        pnl = quantity_change * (fill_event.price - old_avg_price) if old_quantity != 0 else 0
        self.current_equity += pnl - fill_event.commission
        
        # 更新数据库
        state_manager.update_pnl(datetime.now(), self.current_equity)
        state_manager.record_fill(fill_event)
        state_manager.update_position(
            symbol, 
            new_quantity, 
            self.positions[symbol]['avg_price']
        )
        
        print(f"[PORTFOLIO] 持仓更新: {symbol} {new_quantity} @ {self.positions[symbol]['avg_price']:.2f}")
        print(f"[PORTFOLIO] 当前权益: {self.current_equity:.2f}")
    
    def get_position(self, symbol):
        if symbol not in self.positions:
            return {'quantity': 0, 'avg_price': 0}
        return self.positions[symbol]
    
    def get_portfolio_summary(self):
        return {
            'initial_equity': self.initial_equity,
            'current_equity': self.current_equity,
            'positions_count': len([p for p in self.positions.values() if p['quantity'] != 0]),
            'return_percent': (self.current_equity - self.initial_equity) / self.initial_equity * 100
        }