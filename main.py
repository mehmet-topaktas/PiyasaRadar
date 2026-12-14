import sys

from PyQt5.QtGui import QIcon, QPainter, QPixmap, QColor, QFont
from PyQt5.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.styles import STYLESHEET

AA = QPainter.Antialiasing
PEN_NONE = 0  # Qt.NoPen
FONT_BOLD = QFont.Bold
ALIGN_CENTER = 0x84  # Qt.AlignCenter yaklaşık


def app_icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pix)
    painter.setRenderHint(AA)
    painter.setBrush(QColor("#14B8A6"))
    painter.setPen(PEN_NONE)
    painter.drawRoundedRect(4, 4, 56, 56, 16, 16)
    painter.setPen(QColor("#042F2E"))
    painter.setFont(QFont("Helvetica Neue", 22, FONT_BOLD))
    painter.drawText(pix.rect(), ALIGN_CENTER, "PR")
    painter.end()
    return QIcon(pix)


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setWindowIcon(app_icon())
    app.setStyleSheet(STYLESHEET)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()