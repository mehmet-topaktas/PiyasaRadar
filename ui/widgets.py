from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

AA = QPainter.Antialiasing


ALIGN_CENTER = Qt.AlignmentFlag.AlignCenter
AA = QPainter.RenderHint.Antialiasing
PEN_NONE = Qt.PenStyle.NoPen
FONT_BOLD = QFont.Weight.Bold


class MiniChart(QWidget):
    """Basit fiyat + SMA çizimi (QPainter)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self.prices: list[float] = []
        self.sma_fast: list[float] = []
        self.sma_slow: list[float] = []
        self.title = ""

    def set_data(self, prices: list[float], fast: list[float] | None = None, slow: list[float] | None = None, title: str = ""):
        self.prices = prices[-80:] if prices else []
        self.sma_fast = (fast or [])[-80:]
        self.sma_slow = (slow or [])[-80:]
        self.title = title
        self.update()

    def paintEvent(self, event):
        if not self.prices:
            return
        painter = QPainter(self)
        painter.setRenderHint(AA)
        w = self.width()
        h = self.height()
        margin = 12
        painter.fillRect(0, 0, w, h, QColor("#0E1626"))
        if self.title:
            painter.setPen(QColor("#7F8DA3"))
            painter.setFont(QFont("Helvetica Neue", 10))
            painter.drawText(margin, 16, self.title)

        data = self.prices
        if len(data) < 2:
            return
        mn = min(data)
        mx = max(data)
        if mx == mn:
            mx = mn + 1

        def y_of(v):
            return h - margin - (v - mn) / (mx - mn) * (h - 2 * margin - 20)

        # Fiyat
        painter.setPen(QPen(QColor("#E8EEF7"), 1.6))
        pts = []
        step = (w - 2 * margin) / max(1, len(data) - 1)
        for i, p in enumerate(data):
            pts.append(QPointF(margin + i * step, y_of(p)))
        if len(pts) > 1:
            for i in range(len(pts) - 1):
                painter.drawLine(pts[i], pts[i + 1])

        # SMA fast
        if self.sma_fast and len(self.sma_fast) == len(data):
            painter.setPen(QPen(QColor("#34D399"), 1.4))
            ptsf = [QPointF(margin + i * step, y_of(v)) for i, v in enumerate(self.sma_fast)]
            for i in range(len(ptsf) - 1):
                painter.drawLine(ptsf[i], ptsf[i + 1])

        # SMA slow
        if self.sma_slow and len(self.sma_slow) == len(data):
            painter.setPen(QPen(QColor("#FB7185"), 1.4))
            ptss = [QPointF(margin + i * step, y_of(v)) for i, v in enumerate(self.sma_slow)]
            for i in range(len(ptss) - 1):
                painter.drawLine(ptss[i], ptss[i + 1])

        painter.end()


class StatCard(QFrame):
    def __init__(self, label: str, value: str = "0") -> None:
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        self.value_label = QLabel(value)
        self.value_label.setObjectName("statValue")
        caption = QLabel(label.upper())
        caption.setObjectName("statLabel")
        self.caption = caption
        layout.addWidget(caption)
        layout.addWidget(self.value_label)

    def set_value(self, text: str) -> None:
        self.value_label.setText(text)