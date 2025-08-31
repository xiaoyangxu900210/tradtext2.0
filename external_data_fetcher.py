import pandas as pd
from datetime import datetime, timedelta
import logging
import random

# 定义需要获取的指数ticker
INDEX_TICKERS = {
    '美元指数': 'DX-Y.NYB',
    '黄金': 'GC=F',
    '标普500': '^GSPC',
    '纳斯达克': '^IXIC',
    '道琼斯': '^DJI',
    '原油': 'CL=F'
}

# 模拟指数基准价格
SIMULATED_BASE_PRICES = {
    '美元指数': 104.5,
    '黄金': 2300.0,
    '标普500': 5200.0,
    '纳斯达克': 16300.0,
    '道琼斯': 39500.0,
    '原油': 82.0
}

def get_latest_indices_prices():
    """获取最新的指数价格数据（使用模拟数据）"""
    results = {}
    
    try:
        for name, ticker in INDEX_TICKERS.items():
            try:
                # 使用模拟数据，添加随机波动
                base_price = SIMULATED_BASE_PRICES.get(name, 100.0)
                # 添加±2%的随机波动
                random_change = base_price * random.uniform(-0.02, 0.02)
                simulated_price = base_price + random_change
                
                results[name] = round(simulated_price, 2)
                
            except Exception as e:
                logging.error(f"获取{name}数据失败: {str(e)}")
                results[name] = None
        
    except Exception as e:
        logging.error(f"获取指数数据发生总体错误: {str(e)}")
        return {name: None for name in INDEX_TICKERS.keys()}
    
    return results

# 如果直接运行此文件，用于测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    prices = get_latest_indices_prices()
    print("最新指数价格:")
    for name, price in prices.items():
        print(f"{name}: {price}")