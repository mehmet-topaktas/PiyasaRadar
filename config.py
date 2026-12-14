from pathlib import Path
from zoneinfo import ZoneInfo

# Dosya yolları
BASE_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = BASE_DIR / "settings.json"
KEYS_FILE = BASE_DIR / "binance_keys.json"
TWELVE_FILE = BASE_DIR / "twelvedata_key.json"
DAILY_LIMIT_FILE = BASE_DIR / "daily_limits.json"

# Piyasa listeleri
MARKET_LISTS = {
    "Kripto": ["BTC/USDT", "ETH/USDT", "SOL/USDT", "AVAX/USDT", "XRP/USDT", "DOGE/USDT"],
    "BIST": ["THYAO.IS", "GARAN.IS", "ASELS.IS", "SISE.IS", "KCHOL.IS", "TUPRS.IS"],
    "ABD": ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "GOOGL"],
}

TIMEFRAMES = ["1m", "5m", "15m", "1h", "4h", "1d"]
CURRENCIES = ["USD", "TRY", "EUR"]

BIST_TYPOS = {
    "EREAGL": "EREGL",
    "ERAGL": "EREGL",
    "EREGLI": "EREGL",
    "THYA": "THYAO",
    "GARANTİ": "GARAN",
    "GARANTI": "GARAN",
}

BIST_HINTS = {
    "THYAO", "GARAN", "ASELS", "SISE", "KCHOL", "TUPRS", "EREGL", "EREAGL", "ERAGL",
    "AKBNK", "YKBNK", "SAHOL", "BIMAS", "TCELL", "PETKM", "FROTO",
    "TOASO", "TAVHL", "PGSUS", "ENKAI", "ISCTR", "VAKBN", "HALKB",
}

US_HINTS = {
    "AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "GOOGL", "GOOG", "META", "NFLX",
    "AMD", "INTC", "BABA", "UBER", "COIN", "ORCL", "JPM", "BAC",
}

IST = ZoneInfo("Europe/Istanbul")
YAHOO_HEADERS = {"User-Agent": "Mozilla/5.0"}
KLINE_URLS = [
    "https://data-api.binance.vision/api/v3/klines",
    "https://api.binance.com/api/v3/klines",
]