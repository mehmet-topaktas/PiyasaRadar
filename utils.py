import pandas as pd
from config import BIST_TYPOS, BIST_HINTS, US_HINTS


def pretty_symbol(symbol: str) -> str:
    return symbol.replace("/USDT", "").replace(".IS", "")

def symbol_base(symbol: str) -> str:
    base = symbol.upper().replace("/USDT", "").replace(".IS", "")
    if "/" in base:
        base = base.split("/")[0]
    return BIST_TYPOS.get(base, base)

def classify_symbol(symbol: str, market: str = "Kripto") -> str:
    base = symbol_base(symbol)
    if symbol.endswith(".IS") or base in BIST_HINTS or base in BIST_TYPOS:
        return "BIST"
    if base in US_HINTS:
        return "ABD"
    if "/" in symbol:
        return "Kripto"
    if market == "ABD":
        return "ABD"
    if market == "BIST":
        return "BIST"
    return "Kripto"

def normalize_symbol(raw: str, market: str) -> str:
    raw = raw.strip().upper().replace("-", "/")
    base = raw.replace("/USDT", "").replace(".IS", "").replace("/", "")
    base = BIST_TYPOS.get(base, base)
    kind = classify_symbol(raw if raw.endswith(".IS") else base, market)
    if kind == "BIST":
        return f"{base}.IS"
    if kind == "ABD":
        return base
    if "/" in raw:
        return raw
    return f"{base}/USDT"

def native_currency(symbol: str, market: str) -> str:
    kind = classify_symbol(symbol, market)
    if kind == "BIST":
        return "TRY"
    return "USD"

def format_price(value: float, currency: str = "USD") -> str:
    if currency == "TRY":
        if value >= 1000:
            return f"₺{value:,.2f}"
        if value >= 1:
            return f"₺{value:,.4f}"
        return f"₺{value:.6f}"
    if currency == "EUR":
        prefix = "€"
    else:
        prefix = "$"
    if value >= 1000:
        return f"{prefix}{value:,.2f}"
    if value >= 1:
        return f"{prefix}{value:,.4f}"
    return f"{prefix}{value:.6f}"

def yahoo_interval_and_range(timeframe: str) -> tuple[str, str]:
    mapping = {
        "1m": ("1m", "1d"),
        "5m": ("5m", "5d"),
        "15m": ("15m", "5d"),
        "1h": ("60m", "1mo"),
        "4h": ("60m", "3mo"),
        "1d": ("1d", "6mo"),
    }
    return mapping.get(timeframe, ("15m", "5d"))

def resample_to_4h(bars: list) -> list:
    if not bars or len(bars) < 4:
        return bars
    df = pd.DataFrame(bars, columns=["ts", "o", "h", "l", "c", "v"])
    df["dt"] = pd.to_datetime(df["ts"], unit="ms")
    df.set_index("dt", inplace=True)
    ohlc = df.resample("4h").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()
    out = []
    for idx, row in ohlc.iterrows():
        ts = int(idx.timestamp() * 1000)
        out.append([ts, float(row["o"]), float(row["h"]), float(row["l"]), float(row["c"]), float(row["v"])])
    return out

def calculate_rsi(closes: list[float], period: int = 14) -> float | None:
    if len(closes) < period + 1:
        return None
    deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [d if d > 0 else 0 for d in deltas[-period:]]
    losses = [-d if d < 0 else 0 for d in deltas[-period:]]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def calculate_macd(closes: list[float], fast: int = 12, slow: int = 26, signal: int = 9) -> tuple[float | None, float | None]:
    if len(closes) < slow + signal:
        return None, None
    def ema(data, period):
        k = 2 / (period + 1)
        ema_val = sum(data[:period]) / period
        for price in data[period:]:
            ema_val = price * k + ema_val * (1 - k)
        return ema_val

    macd_line = ema(closes, fast) - ema(closes, slow)
    macd_values = []
    for i in range(slow, len(closes)):
        macd_values.append(ema(closes[:i+1], fast) - ema(closes[:i+1], slow))
    if len(macd_values) < signal:
        return macd_line, None
    signal_line = ema(macd_values[-signal:], signal)
    return macd_line, signal_line