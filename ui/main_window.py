import json
from datetime import datetime

import pandas as pd
from PyQt5.QtCore import Qt, QThread, QTimer
from PyQt5.QtGui import QColor, QIcon, QPixmap, QPainter, QFont
from PyQt5.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDoubleSpinBox, QFrame,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QPushButton, QSpinBox, QStackedWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

ALIGN_CENTER = Qt.AlignCenter
ALIGN_LEFT = Qt.AlignLeft
ALIGN_VCENTER = Qt.AlignVCenter
CURSOR_HAND = Qt.PointingHandCursor
ITEM_EDITABLE = Qt.ItemIsEditable
SELECT_ROWS = QAbstractItemView.SelectRows
RESIZE_STRETCH = QHeaderView.Stretch
RESIZE_CONTENTS = QHeaderView.ResizeToContents

from config import MARKET_LISTS, TIMEFRAMES, CURRENCIES, SETTINGS_FILE, TWELVE_FILE
from models import ScanResult
from utils import pretty_symbol, normalize_symbol, format_price
from worker import ScannerWorker
from broker import LiveBroker
from ui.widgets import MiniChart, StatCard


def make_item(text: str, align=ALIGN_VCENTER | ALIGN_LEFT) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setTextAlignment(align)
    item.setFlags(item.flags() ^ ITEM_EDITABLE)
    return item


def make_logo_icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor("#14B8A6"))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.setPen(QColor("#042F2E"))
    painter.setFont(QFont("Helvetica Neue", 22, QFont.Bold))
    painter.drawText(pix.rect(), Qt.AlignCenter, "PR")
    painter.end()
    return QIcon(pix)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Piyasa Radar")
        self.resize(1180, 740)
        self.setMinimumSize(980, 640)
        self.market = "Kripto"
        self.coins = list(MARKET_LISTS[self.market])
        self.scanning = False
        self.buy_count = 0
        self.sell_count = 0
        self.cycles = 0
        self.row_map: dict[str, int] = {}
        self.thread: QThread | None = None
        self.worker: ScannerWorker | None = None
        self.broker = LiveBroker()
        self.last_prices: dict[str, float] = {}
        self.last_bars: dict[str, list] = {}
        self.twelve_api_key = self._load_twelve_key()
        self._saved_base_url = "http://localhost:8000"
        self._saved_tf2 = "—"
        self.sidebar_collapsed = False
        self._load_settings()

        root = QWidget(objectName="root")
        self.setCentralWidget(root)
        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        shell.addWidget(self._build_sidebar())
        shell.addWidget(self._build_main(), 1)

        self.clock = QTimer(self)
        self.clock.timeout.connect(self._tick_clock)
        self.clock.start(1000)
        self._tick_clock()
        self._refresh_coin_list()
        self._rebuild_table()

    def _load_settings(self) -> None:
        if not SETTINGS_FILE.exists():
            return
        try:
            data = json.loads(SETTINGS_FILE.read_text())
            self.market = data.get("market", "Kripto")
            self.coins = data.get("symbols", list(MARKET_LISTS.get(self.market, [])))
            self._saved_currency = data.get("currency", "USD")
            self._saved_tf = data.get("timeframe", "1m")
            self._saved_tf2 = data.get("timeframe2", "—")
            self._saved_fast = int(data.get("fast", 10))
            self._saved_slow = int(data.get("slow", 30))
            self._saved_interval = int(data.get("interval", 60))
            self._saved_base_url = data.get("base_url", "http://localhost:8000")
        except Exception:
            pass

    def _save_settings(self) -> None:
        try:
            data = {
                "market": self.market_box.currentText() if hasattr(self, "market_box") else self.market,
                "symbols": self.coins,
                "currency": self.currency_box.currentText() if hasattr(self, "currency_box") else "USD",
                "timeframe": self.tf_box.currentText() if hasattr(self, "tf_box") else "1m",
                "timeframe2": self.tf2_box.currentText() if hasattr(self, "tf2_box") else "—",
                "fast": self.fast_spin.value() if hasattr(self, "fast_spin") else 10,
                "slow": self.slow_spin.value() if hasattr(self, "slow_spin") else 30,
                "interval": self.interval_spin.value() if hasattr(self, "interval_spin") else 60,
                "base_url": self.base_url_input.text().strip() if hasattr(self, "base_url_input") else self._saved_base_url,
            }
            SETTINGS_FILE.write_text(json.dumps(data, indent=2))
        except Exception:
            pass

    def _load_twelve_key(self) -> str:
        if not TWELVE_FILE.exists():
            return ""
        try:
            data = json.loads(TWELVE_FILE.read_text())
            return data.get("api_key", "")
        except Exception:
            return ""

    def _build_sidebar(self) -> QWidget:
        side = QFrame(objectName="sidebar")
        side.setFixedWidth(232)
        self.sidebar = side
        layout = QVBoxLayout(side)
        layout.setContentsMargins(12, 18, 12, 18)
        layout.setSpacing(8)

        top = QHBoxLayout()
        self.brand_label = QLabel("PİYASA RADAR")
        self.brand_label.setObjectName("brand")
        self.brand_label.setAlignment(ALIGN_CENTER)
        self.collapse_btn = QPushButton("◀")
        self.collapse_btn.setObjectName("ghost")
        self.collapse_btn.setFixedSize(28, 28)
        self.collapse_btn.setCursor(CURSOR_HAND)
        self.collapse_btn.clicked.connect(self._toggle_sidebar)
        top.addWidget(self.brand_label)
        top.addWidget(self.collapse_btn)
        layout.addLayout(top)

        self.sidebar_sub = QLabel("Kripto · BIST · ABD")
        self.sidebar_sub.setObjectName("brandSub")
        self.sidebar_sub.setAlignment(ALIGN_CENTER)
        layout.addWidget(self.sidebar_sub)
        layout.addSpacing(12)

        self.btn_dash = QPushButton("Piyasa")
        self.btn_signals = QPushButton("Sinyaller")
        self.btn_wallet = QPushButton("Bakiye")
        self.btn_settings = QPushButton("Ayarlar")
        for btn in (self.btn_dash, self.btn_signals, self.btn_wallet, self.btn_settings):
            btn.setObjectName("navBtn")
            btn.setCursor(CURSOR_HAND)
            layout.addWidget(btn)
        self.btn_dash.clicked.connect(lambda: self._goto(0))
        self.btn_signals.clicked.connect(lambda: self._goto(1))
        self.btn_wallet.clicked.connect(lambda: self._goto(2))
        self.btn_settings.clicked.connect(lambda: self._goto(3))

        layout.addStretch()
        self.status_chip = QLabel("HAZIR")
        self.status_chip.setObjectName("pillIdle")
        self.status_chip.setAlignment(ALIGN_CENTER)
        layout.addWidget(self.status_chip)

        self.toggle_btn = QPushButton("RADARI BAŞLAT")
        self.toggle_btn.setObjectName("primary")
        self.toggle_btn.setCursor(CURSOR_HAND)
        self.toggle_btn.clicked.connect(self.toggle_radar)
        layout.addWidget(self.toggle_btn)
        return side

    def _toggle_sidebar(self):
        if not self.sidebar_collapsed:
            self.sidebar.setFixedWidth(76)
            self.collapse_btn.setText("▶")
            self.brand_label.setText("")
            logo = make_logo_icon().pixmap(42, 42)
            self.brand_label.setPixmap(logo)
            self.brand_label.setFixedSize(42, 42)
            self.sidebar_sub.hide()
            self.btn_dash.setText("P")
            self.btn_signals.setText("S")
            self.btn_wallet.setText("B")
            self.btn_settings.setText("A")
            self.status_chip.hide()
            self.toggle_btn.setText("▶")
            self.sidebar_collapsed = True
        else:
            self.sidebar.setFixedWidth(232)
            self.collapse_btn.setText("◀")
            self.brand_label.setPixmap(QPixmap())
            self.brand_label.setFixedSize(180, 32)
            self.brand_label.setText("PİYASA RADAR")
            self.sidebar_sub.show()
            self.btn_dash.setText("Piyasa")
            self.btn_signals.setText("Sinyaller")
            self.btn_wallet.setText("Bakiye")
            self.btn_settings.setText("Ayarlar")
            self.status_chip.show()
            self.toggle_btn.setText("RADARI BAŞLAT" if not self.scanning else "RADARI DURDUR")
            self.sidebar_collapsed = False

    def _build_main(self) -> QWidget:
        main = QWidget()
        layout = QVBoxLayout(main)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)
        header = QHBoxLayout()
        titles = QVBoxLayout()
        self.page_title = QLabel("Piyasa")
        self.page_title.setObjectName("h1")
        self.page_sub = QLabel("Canlı SMA durumu ve kesişim sinyalleri")
        self.page_sub.setObjectName("muted")
        titles.addWidget(self.page_title)
        titles.addWidget(self.page_sub)
        header.addLayout(titles)
        header.addStretch()
        self.clock_label = QLabel("")
        self.clock_label.setObjectName("pill")
        header.addWidget(self.clock_label)
        layout.addLayout(header)

        self.stats_layout = QHBoxLayout()
        self.stats_layout.setSpacing(12)
        self.stat_coins = StatCard("İzlenen", str(len(self.coins)))
        self.stat_buys = StatCard("AL sinyali", "0")
        self.stat_sells = StatCard("SAT sinyali", "0")
        self.stat_cycles = StatCard("Tarama turu", "0")
        for card in (self.stat_coins, self.stat_cycles, self.stat_buys, self.stat_sells):
            card.setMaximumHeight(88)
            self.stats_layout.addWidget(card)
        self.stats_layout.addStretch()
        self.market_radar_btn = QPushButton("RADARI BAŞLAT")
        self.market_radar_btn.setObjectName("primary")
        self.market_radar_btn.setCursor(CURSOR_HAND)
        self.market_radar_btn.setFixedHeight(48)
        self.market_radar_btn.clicked.connect(self.toggle_radar)
        self.stats_layout.addWidget(self.market_radar_btn)
        layout.addLayout(self.stats_layout)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._page_market())
        self.stack.addWidget(self._page_signals())
        self.stack.addWidget(self._page_wallet())
        self.stack.addWidget(self._page_settings())
        layout.addWidget(self.stack, 1)
        self._goto(0)
        if hasattr(self, "_saved_currency"):
            self.currency_box.setCurrentText(self._saved_currency)
        if hasattr(self, "_saved_tf"):
            self.tf_box.setCurrentText(self._saved_tf)
        if hasattr(self, "_saved_tf2") and hasattr(self, "tf2_box"):
            self.tf2_box.setCurrentText(self._saved_tf2)
        if hasattr(self, "_saved_fast"):
            self.fast_spin.setValue(self._saved_fast)
        if hasattr(self, "_saved_slow"):
            self.slow_spin.setValue(self._saved_slow)
        if hasattr(self, "_saved_interval"):
            self.interval_spin.setValue(self._saved_interval)
        if hasattr(self, "market_box"):
            self.market_box.setCurrentText(self.market)
        if hasattr(self, "base_url_input"):
            self.base_url_input.setText(self._saved_base_url)
        return main

    def _page_market(self) -> QWidget:
        page = QFrame(objectName="card")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        self.table = QTableWidget(0, 12)
        self.table.setHorizontalHeaderLabels([
            "SEMBOL", "FİYAT", "SMA KISA", "SMA UZUN", "TREND", "SİNYAL", "SAAT",
            "TF2 TREND", "TF2 SİNYAL", "RSI", "MACD", "MACD SIG"
        ])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(SELECT_ROWS)
        self.table.setShowGrid(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(RESIZE_STRETCH)
        header.setSectionResizeMode(0, RESIZE_CONTENTS)
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.itemSelectionChanged.connect(self._on_row_selected)
        layout.addWidget(self.table)
        self.chart = MiniChart()
        layout.addWidget(self.chart)
        return page

    def _on_row_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        row = rows[0].row()
        symbol = None
        for s, r in self.row_map.items():
            if r == row:
                symbol = s
                break
        if not symbol or symbol not in self.last_bars:
            self.chart.set_data([])
            return
        bars = self.last_bars.get(symbol, [])
        if len(bars) >= 30:
            df = pd.Series(bars)
            fast = df.rolling(10).mean().bfill().tolist()
            slow = df.rolling(30).mean().bfill().tolist()
        else:
            fast = slow = []
        self.chart.set_data(bars, fast, slow, pretty_symbol(symbol))

    def _page_signals(self) -> QWidget:
        page = QFrame(objectName="card")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 12, 16, 12)
        top = QHBoxLayout()
        top.addWidget(QLabel("Kesişim geçmişi"))
        top.addStretch()
        self.signal_list = QListWidget()
        clear_btn = QPushButton("Temizle")
        clear_btn.setObjectName("ghost")
        clear_btn.clicked.connect(self.signal_list.clear)
        top.addWidget(clear_btn)
        layout.addLayout(top)
        layout.addWidget(self.signal_list)
        return page

    def _page_wallet(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        stats = QHBoxLayout()
        stats.setSpacing(12)
        self.w_cash = StatCard("USDT Nakit", "—")
        self.w_total = StatCard("Toplam Portföy", "—")
        self.w_pnl = StatCard("Mod", "KAPALI")
        self.w_open = StatCard("Açık Coin", "0")
        for card in (self.w_cash, self.w_total, self.w_pnl, self.w_open):
            stats.addWidget(card)
        layout.addLayout(stats)

        live = QFrame(objectName="card")
        lv = QVBoxLayout(live)
        lv.setContentsMargins(16, 12, 16, 12)
        lv.addWidget(self._field_label("Binance spot — gerçek bakiye"))
        warn = QLabel("Çekim izni kapalı key kullan. BIST/ABD hissesi emir atmaz. Canlı emir kapalıyken hiçbir şey gitmez. Günlük limitler aktiftir.")
        warn.setObjectName("muted")
        warn.setWordWrap(True)
        lv.addWidget(warn)
        keys = QHBoxLayout()
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("API key")
        self.key_input.setText(self.broker.api_key)
        self.secret_input = QLineEdit()
        self.secret_input.setPlaceholderText("Secret")
        self.secret_input.setEchoMode(QLineEdit.Password)
        self.secret_input.setText(self.broker.secret)
        keys.addWidget(self.key_input)
        keys.addWidget(self.secret_input)
        lv.addLayout(keys)
        row2 = QHBoxLayout()
        self.max_spin = QDoubleSpinBox()
        self.max_spin.setRange(5, 500)
        self.max_spin.setDecimals(2)
        self.max_spin.setValue(self.broker.max_order)
        self.max_spin.setPrefix("max ")
        self.max_spin.setSuffix(" USDT")
        self.daily_usdt_spin = QDoubleSpinBox()
        self.daily_usdt_spin.setRange(10, 2000)
        self.daily_usdt_spin.setValue(self.broker.daily_max_usdt)
        self.daily_usdt_spin.setPrefix("günlük max ")
        self.daily_usdt_spin.setSuffix(" USDT")
        self.daily_trades_spin = QSpinBox()
        self.daily_trades_spin.setRange(1, 50)
        self.daily_trades_spin.setValue(self.broker.daily_max_trades)
        self.daily_trades_spin.setPrefix("günlük max ")
        self.daily_trades_spin.setSuffix(" emir")
        self.live_check = QCheckBox("Canlı emir açık")
        self.live_check.setChecked(False)
        self.live_check.toggled.connect(self._live_toggled)
        test_btn = QPushButton("Bakiyeyi oku")
        test_btn.setObjectName("ghost")
        test_btn.clicked.connect(self.read_real_balance)
        save_btn = QPushButton("Key kaydet")
        save_btn.setObjectName("ghost")
        save_btn.clicked.connect(self.save_live_keys)
        row2.addWidget(self.max_spin)
        row2.addWidget(self.daily_usdt_spin)
        row2.addWidget(self.daily_trades_spin)
        row2.addWidget(self.live_check)
        row2.addWidget(save_btn)
        row2.addWidget(test_btn)
        lv.addLayout(row2)
        self.real_label = QLabel("Gerçek USDT: —")
        self.real_label.setObjectName("muted")
        lv.addWidget(self.real_label)
        layout.addWidget(live)

        body = QHBoxLayout()
        pos_card = QFrame(objectName="card")
        pos_l = QVBoxLayout(pos_card)
        pos_l.setContentsMargins(12, 10, 12, 10)
        pos_l.addWidget(QLabel("Binance serbest bakiyeler"))
        self.pos_table = QTableWidget(0, 2)
        self.pos_table.setHorizontalHeaderLabels(["COIN", "ADET"])
        self.pos_table.verticalHeader().setVisible(False)
        self.pos_table.setShowGrid(False)
        self.pos_table.setSelectionBehavior(SELECT_ROWS)
        self.pos_table.horizontalHeader().setSectionResizeMode(RESIZE_STRETCH)
        pos_l.addWidget(self.pos_table)

        hist_card = QFrame(objectName="card")
        hist_l = QVBoxLayout(hist_card)
        hist_l.setContentsMargins(12, 10, 12, 10)
        hist_l.addWidget(QLabel("Canlı emir kaydı"))
        self.trade_list = QListWidget()
        hist_l.addWidget(self.trade_list)
        body.addWidget(pos_card, 1)
        body.addWidget(hist_card, 1)
        layout.addLayout(body, 1)
        self.refresh_wallet_ui()
        return page

    def _page_settings(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        left = QFrame(objectName="card")
        left_l = QVBoxLayout(left)
        left_l.setContentsMargins(18, 16, 18, 16)

        left_l.addWidget(self._field_label("Piyasa"))
        self.market_box = QComboBox()
        self.market_box.addItems(list(MARKET_LISTS.keys()))
        self.market_box.currentTextChanged.connect(self.on_market_changed)
        left_l.addWidget(self.market_box)

        left_l.addWidget(self._field_label("Para birimi"))
        self.currency_box = QComboBox()
        self.currency_box.addItems(CURRENCIES)
        self.currency_box.currentTextChanged.connect(self._save_settings)
        left_l.addWidget(self.currency_box)

        left_l.addWidget(self._field_label("Zaman dilimi"))
        self.tf_box = QComboBox()
        self.tf_box.addItems(TIMEFRAMES)
        self.tf_box.currentTextChanged.connect(self._on_tf_changed)
        left_l.addWidget(self.tf_box)

        left_l.addWidget(self._field_label("İkinci zaman dilimi (opsiyonel)"))
        self.tf2_box = QComboBox()
        self.tf2_box.addItems(["—"] + TIMEFRAMES)
        self.tf2_box.currentTextChanged.connect(self._save_settings)
        left_l.addWidget(self.tf2_box)

        left_l.addWidget(self._field_label("SMA kısa"))
        self.fast_spin = QSpinBox()
        self.fast_spin.setRange(2, 200)
        self.fast_spin.setValue(10)
        self.fast_spin.valueChanged.connect(self._save_settings)
        left_l.addWidget(self.fast_spin)

        left_l.addWidget(self._field_label("SMA uzun"))
        self.slow_spin = QSpinBox()
        self.slow_spin.setRange(3, 400)
        self.slow_spin.setValue(30)
        self.slow_spin.valueChanged.connect(self._save_settings)
        left_l.addWidget(self.slow_spin)

        left_l.addWidget(self._field_label("Tarama aralığı (sn)"))
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(5, 600)
        self.interval_spin.setValue(60)
        self.interval_spin.valueChanged.connect(self._save_settings)
        left_l.addWidget(self.interval_spin)
        self.interval_hint = QLabel("")
        self.interval_hint.setObjectName("muted")
        self.interval_hint.setWordWrap(True)
        left_l.addWidget(self.interval_hint)
        self._update_interval_hint()

        left_l.addWidget(self._field_label("PulseMarket URL"))
        self.base_url_input = QLineEdit()
        self.base_url_input.setPlaceholderText("http://localhost:8000")
        self.base_url_input.setText(self._saved_base_url)
        self.base_url_input.editingFinished.connect(self._save_settings)
        left_l.addWidget(self.base_url_input)

        left_l.addWidget(self._field_label("Twelve Data API Key (ABD)"))
        self.twelve_key_input = QLineEdit()
        self.twelve_key_input.setPlaceholderText("ABD hisseleri için (opsiyonel)")
        self.twelve_key_input.setEchoMode(QLineEdit.Password)
        if self.twelve_api_key:
            self.twelve_key_input.setText(self.twelve_api_key)
        left_l.addWidget(self.twelve_key_input)
        save_twelve_btn = QPushButton("Key’i kaydet")
        save_twelve_btn.setObjectName("ghost")
        save_twelve_btn.clicked.connect(self.save_twelve_key)
        left_l.addWidget(save_twelve_btn)
        self.twelve_status = QLabel("")
        self.twelve_status.setObjectName("muted")
        left_l.addWidget(self.twelve_status)
        if self.twelve_api_key:
            self.twelve_status.setText("✓ Key kayıtlı")
            self.twelve_status.setStyleSheet("color: #3dd68c;")

        left_l.addStretch()

        right = QFrame(objectName="card")
        right_l = QVBoxLayout(right)
        right_l.setContentsMargins(18, 16, 18, 16)
        right_l.addWidget(self._field_label("Sembol listesi"))
        row = QHBoxLayout()
        self.coin_input = QLineEdit()
        self.coin_input.setPlaceholderText("Örn. LINK/USDT  |  THYAO  |  AAPL")
        add_btn = QPushButton("Ekle")
        add_btn.setObjectName("ghost")
        add_btn.clicked.connect(self.add_coin)
        row.addWidget(self.coin_input)
        row.addWidget(add_btn)
        right_l.addLayout(row)
        self.coin_list = QListWidget()
        right_l.addWidget(self.coin_list)
        remove_btn = QPushButton("Seçiliyi sil")
        remove_btn.setObjectName("ghost")
        remove_btn.clicked.connect(self.remove_coin)
        right_l.addWidget(remove_btn)

        layout.addWidget(left, 1)
        layout.addWidget(right, 1)
        return page

    def _on_tf_changed(self, tf: str):
        self._save_settings()
        self._update_interval_hint()

    def _field_label(self, text: str) -> QLabel:
        label = QLabel(text.upper())
        label.setObjectName("statLabel")
        return label

    def _goto(self, index: int) -> None:
        titles = ["Piyasa", "Sinyaller", "Bakiye", "Ayarlar"]
        subs = [
            "Canlı SMA durumu ve kesişim sinyalleri",
            "Yalnızca yeni golden / death cross kayıtları",
            "Binance spot bakiye ve canlı emir",
            "Piyasa, para birimi, timeframe ve semboller",
        ]
        self.stack.setCurrentIndex(index)
        self.page_title.setText(titles[index])
        self.page_sub.setText(subs[index])
        buttons = [self.btn_dash, self.btn_signals, self.btn_wallet, self.btn_settings]
        for i, btn in enumerate(buttons):
            btn.setProperty("active", "true" if i == index else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if index == 0:
            self._rebuild_table()

        self.toggle_btn.setVisible(False)
        self.market_radar_btn.setVisible(index == 0)
        self.stat_buys.setVisible(index in (1, 2))
        self.stat_sells.setVisible(index in (1, 2))
        self.stat_coins.setVisible(index != 3)
        self.stat_cycles.setVisible(index != 3)

    def _tick_clock(self) -> None:
        self.clock_label.setText(datetime.now().strftime("%d.%m.%Y  %H:%M:%S"))

    def on_market_changed(self, market: str) -> None:
        if self.scanning:
            self.stop_radar()
        old_market = self.market
        self.market = market
        reply = QMessageBox.question(
            self,
            "Piyasa değişti",
            f"{old_market} → {market}\n\nMevcut sembol listesini temizleyip {market} için önerilen sembolleri yükleyeyim mi?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply == QMessageBox.Yes:
            self.coins = list(MARKET_LISTS.get(market, []))
        if market == "BIST":
            if self.currency_box.currentText() == "USD":
                self.currency_box.setCurrentText("TRY")
            if self.tf_box.currentText() in ("1m", "5m"):
                self.tf_box.setCurrentText("15m")
        elif market == "ABD":
            if self.currency_box.currentText() == "TRY":
                self.currency_box.setCurrentText("USD")
            if self.tf_box.currentText() == "1m":
                self.tf_box.setCurrentText("15m")
        else:
            if self.currency_box.currentText() == "TRY":
                self.currency_box.setCurrentText("USD")
        self._refresh_coin_list()
        self._rebuild_table()
        self._update_interval_hint()
        self._save_settings()
        self.on_status(f"Piyasa {market} olarak ayarlandı")

    def _refresh_coin_list(self) -> None:
        self.coin_list.clear()
        for symbol in self.coins:
            self.coin_list.addItem(QListWidgetItem(symbol))
        self.stat_coins.set_value(str(len(self.coins)))

    def _rebuild_table(self) -> None:
        self.table.setRowCount(len(self.coins))
        self.row_map = {}
        for i, symbol in enumerate(self.coins):
            self.row_map[symbol] = i
            self.table.setItem(i, 0, make_item(pretty_symbol(symbol)))
            for col in range(1, 12):
                self.table.setItem(i, col, make_item("—", ALIGN_CENTER))

    def add_coin(self) -> None:
        raw = self.coin_input.text().strip()
        if not raw:
            return
        market = self.market_box.currentText()
        symbol = normalize_symbol(raw, market)
        if symbol in self.coins:
            self.on_status(f"{pretty_symbol(symbol)} zaten listede")
            return
        self.coins.append(symbol)
        self.coin_input.clear()
        self._refresh_coin_list()
        self._rebuild_table()
        self.on_status(f"{pretty_symbol(symbol)} eklendi")
        self._save_settings()
        if self.scanning:
            self.stop_radar()
            self.start_radar()

    def remove_coin(self) -> None:
        item = self.coin_list.currentItem()
        if not item:
            return
        symbol = item.text()
        self.coins = [c for c in self.coins if c != symbol]
        self._refresh_coin_list()
        self._rebuild_table()
        self._save_settings()
        if self.scanning:
            self.stop_radar()
            self.start_radar()

    def _update_interval_hint(self) -> None:
        market = self.market_box.currentText()
        if market in ("BIST", "ABD"):
            self.interval_hint.setText("Öneri: 60+ sn (rate limit koruması)")
        else:
            self.interval_hint.setText("Kripto için 15–30 sn yeterli")

    def save_twelve_key(self) -> None:
        key = self.twelve_key_input.text().strip()
        if not key:
            QMessageBox.warning(self, "Key", "Key boş olamaz.")
            return
        TWELVE_FILE.write_text(json.dumps({"api_key": key}, indent=2))
        try:
            TWELVE_FILE.chmod(0o600)
        except Exception:
            pass
        self.twelve_api_key = key
        if self.worker:
            self.worker.twelve_api_key = key
        self.twelve_status.setText("✓ Key kaydedildi")
        self.twelve_status.setStyleSheet("color: #3dd68c;")
        QMessageBox.information(self, "Kaydedildi", "Twelve Data key kaydedildi.")
        self.twelve_key_input.clear()

    def toggle_radar(self) -> None:
        if self.scanning:
            self.stop_radar()
        else:
            self.start_radar()

    def start_radar(self) -> None:
        if self.fast_spin.value() >= self.slow_spin.value():
            QMessageBox.warning(self, "Ayar hatası", "SMA kısa, SMA uzundan küçük olmalı.")
            return
        if not self.coins:
            QMessageBox.warning(self, "Sembol yok", "En az bir sembol ekle.")
            return
        self.scanning = True
        self.toggle_btn.setText("RADARI DURDUR")
        self.market_radar_btn.setText("RADARI DURDUR")
        self.toggle_btn.setObjectName("danger")
        self.market_radar_btn.setObjectName("danger")
        self.toggle_btn.style().unpolish(self.toggle_btn)
        self.toggle_btn.style().polish(self.toggle_btn)
        self.market_radar_btn.style().unpolish(self.market_radar_btn)
        self.market_radar_btn.style().polish(self.market_radar_btn)
        self.status_chip.setText("CANLI")
        self.status_chip.setObjectName("pillLive")
        self.status_chip.style().unpolish(self.status_chip)
        self.status_chip.style().polish(self.status_chip)

        self.thread = QThread()
        self.worker = ScannerWorker()
        self.worker.twelve_api_key = self.twelve_api_key or self.twelve_key_input.text().strip()
        self.worker.configure(
            self.coins,
            self.market_box.currentText(),
            self.currency_box.currentText(),
            self.tf_box.currentText(),
            self.fast_spin.value(),
            self.slow_spin.value(),
            self.interval_spin.value(),
            base_url=self.base_url_input.text().strip() or "http://localhost:8000",
            timeframe2=self.tf2_box.currentText() if hasattr(self, "tf2_box") else "—",
        )
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.coin_updated.connect(self.on_coin_updated)
        self.worker.signal_fired.connect(self.on_signal)
        self.worker.cycle_done.connect(self.on_cycle)
        self.worker.failed.connect(self.on_error)
        self.worker.status.connect(self.on_status)
        self.thread.start()

    def stop_radar(self) -> None:
        self.scanning = False
        if self.worker:
            self.worker.stop()
        if self.thread:
            self.thread.quit()
            self.thread.wait(1500)
        self.thread = None
        self.worker = None
        self.toggle_btn.setText("RADARI BAŞLAT")
        self.market_radar_btn.setText("RADARI BAŞLAT")
        self.toggle_btn.setObjectName("primary")
        self.market_radar_btn.setObjectName("primary")
        self.toggle_btn.style().unpolish(self.toggle_btn)
        self.toggle_btn.style().polish(self.toggle_btn)
        self.market_radar_btn.style().unpolish(self.market_radar_btn)
        self.market_radar_btn.style().polish(self.market_radar_btn)
        self.status_chip.setText("HAZIR")
        self.status_chip.setObjectName("pillIdle")
        self.status_chip.style().unpolish(self.status_chip)
        self.status_chip.style().polish(self.status_chip)

    def on_coin_updated(self, result: ScanResult) -> None:
        if result.symbol not in self.row_map:
            self._rebuild_table()
            if result.symbol not in self.row_map:
                return
        self.last_prices[result.symbol] = result.price
        self.last_prices[pretty_symbol(result.symbol)] = result.price
        if result.bars:
            self.last_bars[result.symbol] = result.bars
        self.refresh_wallet_ui()
        if result.symbol not in self.row_map:
            return
        row = self.row_map[result.symbol]
        values = [
            pretty_symbol(result.symbol),
            format_price(result.price, result.currency),
            format_price(result.sma_fast, result.currency),
            format_price(result.sma_slow, result.currency),
            result.trend,
            result.signal,
            result.time_str,
            result.tf2_trend,
            result.tf2_signal,
            f"{result.rsi:.1f}" if result.rsi is not None else "—",
            f"{result.macd:.4f}" if result.macd is not None else "—",
            f"{result.macd_signal:.4f}" if result.macd_signal is not None else "—",
        ]
        aligns = [ALIGN_VCENTER | ALIGN_LEFT] + [ALIGN_CENTER] * 11
        for col, (text, align) in enumerate(zip(values, aligns)):
            item = make_item(text, align)
            if col == 4:
                item.setForeground(QColor("#34D399" if result.trend == "YUKARI" else "#FB7185"))
            if col == 5:
                if result.signal == "AL":
                    item.setForeground(QColor("#34D399"))
                elif result.signal == "SAT":
                    item.setForeground(QColor("#FB7185"))
                else:
                    item.setForeground(QColor("#94A3B8"))
            if col == 7:
                item.setForeground(QColor("#34D399" if result.tf2_trend == "YUKARI" else "#FB7185" if result.tf2_trend == "AŞAĞI" else "#94A3B8"))
            if col == 8:
                if result.tf2_signal == "AL":
                    item.setForeground(QColor("#34D399"))
                elif result.tf2_signal == "SAT":
                    item.setForeground(QColor("#FB7185"))
                else:
                    item.setForeground(QColor("#94A3B8"))
            if result.signal == "AL":
                item.setBackground(QColor(52, 211, 153, 25))
            elif result.signal == "SAT":
                item.setBackground(QColor(251, 113, 133, 25))
            self.table.setItem(row, col, item)

    def on_signal(self, result: ScanResult) -> None:
        if result.signal == "AL":
            self.buy_count += 1
            self.stat_buys.set_value(str(self.buy_count))
            prefix = "AL KESİŞİM"
        else:
            self.sell_count += 1
            self.stat_sells.set_value(str(self.sell_count))
            prefix = "SAT KESİŞİM"
        line = f"{result.time_str}   {prefix}   {pretty_symbol(result.symbol)}   {format_price(result.price, result.currency)}"
        self.signal_list.insertItem(0, line)
        if hasattr(self, "live_check") and self.live_check.isChecked():
            self._live_trade(result)

    def _live_toggled(self, on: bool) -> None:
        self.w_pnl.set_value("AÇIK" if on else "KAPALI")
        self.w_pnl.value_label.setStyleSheet("color: #FB7185;" if on else "color: #34D399;")
        if on:
            QMessageBox.warning(self, "Canlı Emir", "Canlı emir açıldı.\nGerçek para ile işlem yapılacak.")

    def save_live_keys(self) -> None:
        self.broker.save_keys(
            self.key_input.text(),
            self.secret_input.text(),
            self.max_spin.value(),
            self.daily_usdt_spin.value(),
            self.daily_trades_spin.value(),
        )
        QMessageBox.information(self, "Key", "Yerel dosyaya kaydedildi.")

    def read_real_balance(self) -> None:
        try:
            self.broker.save_keys(
                self.key_input.text(),
                self.secret_input.text(),
                self.max_spin.value(),
                self.daily_usdt_spin.value(),
                self.daily_trades_spin.value(),
            )
            text = self.broker.refresh()
            self.real_label.setText(f"Gerçek {text}")
            self.refresh_wallet_ui()
        except Exception as exc:
            self.real_label.setText(f"Bakiye okunamadı: {exc}")

    def _live_trade(self, result: ScanResult) -> None:
        if "/" not in result.symbol:
            self.signal_list.insertItem(0, f"CANLI atlandı {pretty_symbol(result.symbol)} — hisse emri yok")
            return
        quote = self.max_spin.value()
        ok, msg = self.broker.can_trade(quote if result.signal == "AL" else 0)
        if not ok:
            self.signal_list.insertItem(0, f"CANLI LİMİT {msg}")
            QMessageBox.warning(self, "Limit", msg)
            return
        answer = QMessageBox.question(
            self, "Canlı emir onay",
            f"{result.signal} {result.symbol} @ {result.price}\nMax {quote:.0f} USDT.\nGerçek emir gönderilsin mi?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            if result.signal == "AL":
                note = self.broker.buy(result.symbol, self.max_spin.value())
            else:
                note = self.broker.sell(result.symbol)
            self.signal_list.insertItem(0, note)
            self.trade_list.insertItem(0, note)
            self.refresh_wallet_ui()
        except Exception as exc:
            self.signal_list.insertItem(0, f"CANLI HATA {exc}")

    def refresh_wallet_ui(self) -> None:
        if not hasattr(self, "w_cash"):
            return

        usdt = self.broker.usdt or 0.0
        self.w_cash.set_value(f"${usdt:,.2f}" if usdt else "—")

        total = usdt
        coins = {k: v for k, v in self.broker.balances.items() if k != "USDT" and v > 0}
        for coin, qty in coins.items():
            price = self.last_prices.get(f"{coin}/USDT", self.last_prices.get(coin, 0))
            total += qty * price

        self.w_total.set_value(f"${total:,.2f}" if total else "—")

        live_on = self.live_check.isChecked() if hasattr(self, "live_check") else False
        self.w_pnl.set_value("AÇIK" if live_on else "KAPALI")
        self.w_open.set_value(str(len(coins)))

        self.pos_table.setRowCount(len(coins))
        for i, (coin, qty) in enumerate(sorted(coins.items())):
            self.pos_table.setItem(i, 0, make_item(coin))
            self.pos_table.setItem(i, 1, make_item(f"{qty:.8f}", ALIGN_CENTER))

    def on_cycle(self) -> None:
        self.cycles += 1
        self.stat_cycles.set_value(str(self.cycles))
        if hasattr(self, "table") and self.table.rowCount() != len(self.coins):
            self._rebuild_table()

    def on_status(self, message: str) -> None:
        self.page_sub.setText(message)

    def on_error(self, message: str) -> None:
        self.signal_list.insertItem(0, f"HATA  {message}")
        self.page_sub.setText(message)
        symbol = message.split(":", 1)[0].strip()
        if symbol in self.row_map:
            row = self.row_map[symbol]
            item = make_item("HATA", ALIGN_CENTER)
            item.setForeground(QColor("#FB7185"))
            self.table.setItem(row, 5, item)
            self.table.setItem(row, 6, make_item(message.split(":", 1)[-1].strip()[:28], ALIGN_CENTER))

    def closeEvent(self, event) -> None:
        self._save_settings()
        self.stop_radar()
        event.accept()