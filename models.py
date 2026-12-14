from dataclasses import dataclass

@dataclass
class ScanResult:
    symbol: str
    price: float
    sma_fast: float
    sma_slow: float
    trend: str
    signal: str
    time_str: str
    currency: str
    bars: list | None = None
    tf2_trend: str = "—"
    tf2_signal: str = "—"
    rsi: float | None = None
    macd: float | None = None
    macd_signal: float | None = None