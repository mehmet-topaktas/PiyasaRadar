import time
from datetime import datetime

import pandas as pd
import requests
from PyQt5.QtCore import QObject, pyqtSignal

from config import IST
from models import ScanResult
from utils import classify_symbol, symbol_base, native_currency

from utils import classify_symbol, symbol_base, native_currency, calculate_rsi, calculate_macd


class ScannerWorker(QObject):
    coin_updated = pyqtSignal(object)
    signal_fired = pyqtSignal(object)
    status = pyqtSignal(str)
    cycle_done = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self._running = False
        self.symbols = []
        self.market = "Kripto"
        self.currency = "USD"
        self.timeframe = "1m"
        self.timeframe2 = None
        self.fast = 10
        self.slow = 30
        self.interval = 60
        self._last_signal: dict[str, str] = {}
        self.usdtry = 1.0
        self.eurusd = 1.0
        self.base_url = "http://localhost:8000"
        self.timeout = 15

    def configure(self, symbols, market, currency, timeframe, fast, slow, interval, base_url=None, timeframe2="—") -> None:
        self.symbols = list(symbols)
        self.market = market
        self.currency = currency
        self.timeframe = timeframe
        self.timeframe2 = timeframe2 if timeframe2 != "—" else None
        self.fast = int(fast)
        self.slow = int(slow)
        self.interval = max(5, int(interval))
        if base_url:
            self.base_url = base_url.rstrip("/")

    def stop(self) -> None:
        self._running = False

    def _market_code(self, kind: str) -> str:
        return {"Kripto": "crypto", "BIST": "bist", "ABD": "us"}.get(kind, "crypto")

    def _to_pm_symbol(self, symbol: str, kind: str) -> str:
        if kind == "Kripto":
            return symbol.replace("/", "")
        if kind == "BIST":
            return symbol_base(symbol)
        return symbol_base(symbol)

    def _fetch_ohlcv(self, symbol: str, kind: str, limit: int) -> list:
        pm_symbol = self._to_pm_symbol(symbol, kind)
        market = self._market_code(kind)
        url = f"{self.base_url}/market/ohlcv"
        payload = {
            "symbol": pm_symbol,
            "market": market,
            "interval": self.timeframe,
            "limit": limit,
        }
        resp = requests.post(url, json=payload, timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"PulseMarket HTTP {resp.status_code}: {resp.text[:200]}")
        data = resp.json()
        candles = data if isinstance(data, list) else data.get("data", [])
        if not candles:
            return []
        bars = []
        for c in candles:
            ts = c.get("timestamp") or c.get("datetime")
            if isinstance(ts, str):
                try:
                    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    ts_ms = int(dt.timestamp() * 1000)
                except Exception:
                    ts_ms = 0
            else:
                ts_ms = int(pd.Timestamp(ts).timestamp() * 1000) if ts else 0
            bars.append([
                ts_ms,
                float(c.get("open", 0)),
                float(c.get("high", 0)),
                float(c.get("low", 0)),
                float(c.get("close", 0)),
                float(c.get("volume", 0)),
            ])
        return bars

    def _refresh_fx(self) -> None:
        pass

    def convert(self, price: float, from_ccy: str, to_ccy: str) -> float:
        if from_ccy == to_ccy:
            return price
        return price

    def run(self) -> None:
        self._running = True
        self.status.emit("Radar aktif, PulseMarket’ten veri çekiliyor...")
        while self._running:
            started = time.time()
            self._refresh_fx()
            ok = 0
            for i, symbol in enumerate(list(self.symbols)):
                if not self._running:
                    break
                if i > 0:
                    time.sleep(0.3)
                try:
                    result = self._scan_symbol(symbol)
                    if result is None:
                        self.failed.emit(f"{symbol}: mum verisi yetersiz")
                        continue
                    ok += 1
                    self.coin_updated.emit(result)
                    if result.signal in ("AL", "SAT"):
                        prev = self._last_signal.get(symbol)
                        if prev != result.signal:
                            self._last_signal[symbol] = result.signal
                            self.signal_fired.emit(result)
                except Exception as exc:
                    self.failed.emit(f"{symbol}: {exc}")
                    time.sleep(1.0)
            self.status.emit(f"Son tur: {ok}/{len(self.symbols)} güncellendi  |  {self.market} / {self.currency}")
            self.cycle_done.emit()
            elapsed = time.time() - started
            remaining = self.interval - elapsed
            slept = 0.0
            while self._running and slept < max(0.0, remaining):
                time.sleep(0.2)
                slept += 0.2
        self.status.emit("Radar durdu")

    def _scan_symbol(self, symbol: str) -> ScanResult | None:
        limit = max(80, self.slow + 20)
        kind = classify_symbol(symbol, self.market)
        bars = self._fetch_ohlcv(symbol, kind, limit)
        if not bars or len(bars) < self.slow + 2:
            return None

        df = pd.DataFrame(bars, columns=["timestamp", "open", "high", "low", "close", "volume"])
        fast = self.fast
        slow = self.slow
        if len(df) < slow + 2:
            slow = max(3, min(slow, len(df) - 2))
            fast = max(2, min(fast, slow - 1))
        if len(df) < slow + 2:
            return None

        df["sma_fast"] = df["close"].rolling(fast).mean()
        df["sma_slow"] = df["close"].rolling(slow).mean()
        if pd.isna(df["sma_fast"].iloc[-1]) or pd.isna(df["sma_slow"].iloc[-1]):
            return None

        prev = df.iloc[-2]
        last = df.iloc[-1]
        src = native_currency(symbol, self.market)
        price = self.convert(float(last["close"]), src, self.currency)
        sma_fast = self.convert(float(last["sma_fast"]), src, self.currency)
        sma_slow = self.convert(float(last["sma_slow"]), src, self.currency)
        trend = "YUKARI" if last["sma_fast"] > last["sma_slow"] else "AŞAĞI"
        signal = "—"
        if prev["sma_fast"] <= prev["sma_slow"] and last["sma_fast"] > last["sma_slow"]:
            signal = "AL"
        elif prev["sma_fast"] >= prev["sma_slow"] and last["sma_fast"] < last["sma_slow"]:
            signal = "SAT"
        ts = datetime.fromtimestamp(last["timestamp"] / 1000, tz=IST).strftime("%H:%M:%S")
        recent = df["close"].tail(80).tolist()
        rsi = calculate_rsi(recent)
        macd_val, macd_sig = calculate_macd(recent)

        # İkinci timeframe
        tf2_trend = "—"
        tf2_signal = "—"
        if self.timeframe2:
            try:
                old_tf = self.timeframe
                self.timeframe = self.timeframe2
                bars2 = self._fetch_ohlcv(symbol, kind, limit)
                self.timeframe = old_tf
                if bars2 and len(bars2) >= self.slow + 2:
                    df2 = pd.DataFrame(bars2, columns=["timestamp", "open", "high", "low", "close", "volume"])
                    df2["sma_fast"] = df2["close"].rolling(self.fast).mean()
                    df2["sma_slow"] = df2["close"].rolling(self.slow).mean()
                    if not pd.isna(df2["sma_fast"].iloc[-1]) and not pd.isna(df2["sma_slow"].iloc[-1]):
                        prev2 = df2.iloc[-2]
                        last2 = df2.iloc[-1]
                        tf2_trend = "YUKARI" if last2["sma_fast"] > last2["sma_slow"] else "AŞAĞI"
                        if prev2["sma_fast"] <= prev2["sma_slow"] and last2["sma_fast"] > last2["sma_slow"]:
                            tf2_signal = "AL"
                        elif prev2["sma_fast"] >= prev2["sma_slow"] and last2["sma_fast"] < last2["sma_slow"]:
                            tf2_signal = "SAT"
            except Exception:
                pass

        return ScanResult(
        symbol, price, sma_fast, sma_slow, trend, signal, ts, self.currency, recent,
        tf2_trend=tf2_trend, tf2_signal=tf2_signal,
        rsi=rsi, macd=macd_val, macd_signal=macd_sig
            )