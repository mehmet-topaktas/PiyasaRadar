import json
from datetime import date

import ccxt

from config import KEYS_FILE, DAILY_LIMIT_FILE


class LiveBroker:
    """Binance spot only. Withdraw is never requested.
    Günlük limit koruması eklendi.
    """

    def __init__(self) -> None:
        self.api_key = ""
        self.secret = ""
        self.enabled = False
        self.max_order = 15.0
        self.daily_max_usdt = 100.0
        self.daily_max_trades = 5
        self.usdt = 0.0
        self.balances: dict[str, float] = {}
        self.load()
        self._load_daily()

    def load(self) -> None:
        if not KEYS_FILE.exists():
            return
        try:
            data = json.loads(KEYS_FILE.read_text())
            self.api_key = data.get("api_key", "")
            self.secret = data.get("secret", "")
            self.max_order = float(data.get("max_order", self.max_order))
            self.daily_max_usdt = float(data.get("daily_max_usdt", self.daily_max_usdt))
            self.daily_max_trades = int(data.get("daily_max_trades", self.daily_max_trades))
        except Exception:
            pass

    def save_keys(self, api_key: str, secret: str, max_order: float, daily_max_usdt: float, daily_max_trades: int) -> None:
        self.api_key = api_key.strip()
        self.secret = secret.strip()
        self.max_order = max_order
        self.daily_max_usdt = daily_max_usdt
        self.daily_max_trades = daily_max_trades
        KEYS_FILE.write_text(
            json.dumps(
                {
                    "api_key": self.api_key,
                    "secret": self.secret,
                    "max_order": self.max_order,
                    "daily_max_usdt": self.daily_max_usdt,
                    "daily_max_trades": self.daily_max_trades,
                },
                indent=2,
            )
        )
        try:
            KEYS_FILE.chmod(0o600)
        except Exception:
            pass

    def _load_daily(self) -> None:
        self.today = str(date.today())
        self.daily_spent = 0.0
        self.daily_trades = 0
        if DAILY_LIMIT_FILE.exists():
            try:
                data = json.loads(DAILY_LIMIT_FILE.read_text())
                if data.get("date") == self.today:
                    self.daily_spent = float(data.get("spent", 0))
                    self.daily_trades = int(data.get("trades", 0))
            except Exception:
                pass

    def _save_daily(self) -> None:
        DAILY_LIMIT_FILE.write_text(
            json.dumps({"date": self.today, "spent": self.daily_spent, "trades": self.daily_trades}, indent=2)
        )

    def can_trade(self, quote: float) -> tuple[bool, str]:
        if self.daily_trades >= self.daily_max_trades:
            return False, f"Günlük emir limiti aşıldı ({self.daily_max_trades})"
        if self.daily_spent + quote > self.daily_max_usdt:
            return False, f"Günlük USDT limiti aşıldı ({self.daily_max_usdt})"
        return True, ""

    def record_trade(self, quote: float) -> None:
        self.daily_spent += quote
        self.daily_trades += 1
        self._save_daily()

    def client(self):
        if not self.api_key or not self.secret:
            raise RuntimeError("API key yok")
        return ccxt.binance(
            {
                "apiKey": self.api_key,
                "secret": self.secret,
                "enableRateLimit": True,
                "timeout": 15000,
                "options": {"defaultType": "spot"},
            }
        )

    def refresh(self) -> str:
        ex = self.client()
        bal = ex.fetch_balance()
        free = bal.get("free") or {}
        self.balances = {k: float(v) for k, v in free.items() if v and float(v) > 0}
        self.usdt = float(free.get("USDT") or 0)
        return f"USDT {self.usdt:.2f}"

    def buy(self, symbol: str, quote: float) -> str:
        if "/" not in symbol or not symbol.endswith("/USDT"):
            raise RuntimeError("canlı emir sadece */USDT")
        quote = min(float(quote), self.max_order, self.usdt)
        if quote < 5:
            raise RuntimeError("emir 5 USDT altında veya bakiye yok")
        ok, msg = self.can_trade(quote)
        if not ok:
            raise RuntimeError(msg)
        ex = self.client()
        order = ex.create_order(symbol, "market", "buy", None, None, {"quoteOrderQty": round(quote, 2)})
        self.record_trade(quote)
        self.refresh()
        filled = order.get("filled") or order.get("amount")
        return f"CANLI AL {symbol} ~{quote:.2f} USDT  dolan {filled}"

    def sell(self, symbol: str) -> str:
        if "/" not in symbol or not symbol.endswith("/USDT"):
            raise RuntimeError("canlı emir sadece */USDT")
        base = symbol.split("/")[0]
        qty = float(self.balances.get(base) or 0)
        if qty <= 0:
            self.refresh()
            qty = float(self.balances.get(base) or 0)
        if qty <= 0:
            raise RuntimeError(f"{base} bakiyesi yok")
        ok, msg = self.can_trade(0)
        if not ok:
            raise RuntimeError(msg)
        ex = self.client()
        ex.load_markets()
        qty = float(ex.amount_to_precision(symbol, qty))
        order = ex.create_order(symbol, "market", "sell", qty)
        self.record_trade(0)
        self.refresh()
        return f"CANLI SAT {symbol} {qty}"