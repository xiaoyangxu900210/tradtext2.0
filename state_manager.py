import pandas as pd
from datetime import datetime
import threading
import sqlite3
from typing import Any

DB_FILE = "trading_data.db"
db_lock = threading.Lock()

def initialize_db():
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute('''CREATE TABLE IF NOT EXISTS pnl (timestamp DATETIME PRIMARY KEY, equity REAL)''')
            cursor.execute('''CREATE TABLE IF NOT EXISTS trades (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp DATETIME, symbol TEXT, action TEXT, quantity REAL, price REAL, commission REAL)''')
            cursor.execute('''CREATE TABLE IF NOT EXISTS logs (timestamp DATETIME, level TEXT, message TEXT)''')
            cursor.execute('''CREATE TABLE IF NOT EXISTS positions (symbol TEXT PRIMARY KEY, quantity REAL, avg_price REAL)''')
            cursor.execute('''CREATE TABLE IF NOT EXISTS market_indices (timestamp DATETIME, symbol TEXT, price REAL, PRIMARY KEY (timestamp, symbol))''')
            conn.commit()

def log_message(level: str, message: str):
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            conn.execute("INSERT INTO logs (timestamp, level, message) VALUES (?, ?, ?)", (datetime.now(), level, message))
            conn.commit()

def record_fill(fill_event: Any):
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            conn.execute("INSERT INTO trades (timestamp, symbol, action, quantity, price, commission) VALUES (?, ?, ?, ?, ?, ?)", (fill_event.timestamp, fill_event.symbol, fill_event.action, fill_event.quantity, fill_event.price, fill_event.commission))
            conn.commit()

def update_pnl(timestamp: datetime, equity: float):
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            conn.execute("INSERT OR REPLACE INTO pnl (timestamp, equity) VALUES (?, ?)", (timestamp, equity))
            conn.commit()

def update_position(symbol: str, quantity: float, avg_price: float):
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            if quantity == 0:
                conn.execute("DELETE FROM positions WHERE symbol = ?", (symbol,))
            else:
                conn.execute("INSERT OR REPLACE INTO positions (symbol, quantity, avg_price) VALUES (?, ?, ?)", (symbol, quantity, avg_price))
            conn.commit()

def update_index_price(symbol: str, price: float):
    if price is None: return
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            conn.execute("INSERT OR REPLACE INTO market_indices (timestamp, symbol, price) VALUES (?, ?, ?)", (datetime.now(), symbol, price))
            conn.commit()
            
def get_pnl_data() -> pd.DataFrame:
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            return pd.read_sql("SELECT * FROM pnl ORDER BY timestamp ASC", conn, index_col='timestamp', parse_dates=['timestamp'])

def get_trades_data() -> pd.DataFrame:
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            return pd.read_sql("SELECT * FROM trades ORDER BY timestamp DESC LIMIT 100", conn)

def get_logs_data() -> pd.DataFrame:
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            return pd.read_sql("SELECT * FROM logs ORDER BY timestamp DESC LIMIT 100", conn)
            
def get_positions_data() -> pd.DataFrame:
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            return pd.read_sql("SELECT * FROM positions", conn, index_col='symbol')

def get_indices_data() -> pd.DataFrame:
    with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            df = pd.read_sql("SELECT * FROM market_indices ORDER BY timestamp ASC", conn, parse_dates=['timestamp'])
            if df.empty:
                return pd.DataFrame()
            return df.pivot(index='timestamp', columns='symbol', values='price')