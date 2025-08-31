import os

API_KEY: str = os.getenv("OKX_API_KEY", "75d8f91a-868f-4bd9-a37e-9aac6fbdef0c")
SECRET_KEY: str = os.getenv("OKX_SECRET_KEY", "64E156776CC7CC3BAB4D798FF5FF8C1A")
PASSPHRASE: str = os.getenv("OKX_PASSPHRASE", "Shuaiyang900210.")

IS_DEMO_TRADING: bool = True

BASE_URL: str = "https://www.okx.com" if not IS_DEMO_TRADING else "https://www.okx.com"
WS_URL_PUBLIC: str = "wss://ws.okx.com:8443/ws/v5/public" if not IS_DEMO_TRADING else "wss://wsaws.okx.com:8443/ws/v5/public?brokerId=9999"
WS_URL_PRIVATE: str = "wss://ws.okx.com:8443/ws/v5/private" if not IS_DEMO_TRADING else "wss://wsaws.okx.com:8443/ws/v5/private?brokerId=9999"

SYMBOLS_TO_TRADE: list[str] = ["BTC-USDT-SWAP", "ETH-USDT-SWAP"]
INITIAL_EQUITY: float = 10000.0