STYLESHEET = """
* { font-family: "SF Pro Text", "Helvetica Neue", "Segoe UI", sans-serif; }
QMainWindow, QWidget#root { background: #070B14; color: #E8EEF7; }
QFrame#sidebar { background: #0C1220; border-right: 1px solid #1C2740; }
QLabel#brand { color: #F4F7FB; font-size: 18px; font-weight: 700; letter-spacing: 0.4px; }
QLabel#brandSub { color: #7F8DA3; font-size: 11px; }
QPushButton#navBtn {
    background: transparent; color: #9AA8BD; border: none; border-radius: 10px;
    padding: 10px 14px; text-align: left; font-size: 13px; font-weight: 600;
}
QPushButton#navBtn:hover { background: #151D30; color: #E8EEF7; }
QPushButton#navBtn[active="true"] { background: #15243C; color: #5EEAD4; }
QPushButton#primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10B981, stop:1 #14B8A6);
    color: #04110C; border: none; border-radius: 12px; padding: 12px 16px;
    font-weight: 800; font-size: 13px;
}
QPushButton#primary:hover { background: #34D399; }
QPushButton#danger {
    background: #7F1D1D; color: #FECACA; border: none; border-radius: 12px;
    padding: 12px 16px; font-weight: 800; font-size: 13px;
}
QPushButton#danger:hover { background: #991B1B; }
QPushButton#ghost {
    background: #151D30; color: #D5DEEB; border: 1px solid #243049;
    border-radius: 10px; padding: 8px 12px; font-weight: 600;
}
QPushButton#ghost:hover { background: #1C2740; }
QFrame#card { background: #0E1626; border: 1px solid #1C2740; border-radius: 16px; }
QLabel#h1 { font-size: 22px; font-weight: 700; color: #F4F7FB; }
QLabel#muted { color: #7F8DA3; font-size: 12px; }
QLabel#statValue { font-size: 26px; font-weight: 800; color: #F4F7FB; }
QLabel#statLabel { color: #7F8DA3; font-size: 11px; font-weight: 600; letter-spacing: 0.6px; }
QLabel#pill { background: #132033; color: #9AA8BD; border-radius: 999px; padding: 4px 10px; font-size: 11px; font-weight: 700; }
QLabel#pillLive { background: rgba(16, 185, 129, 0.16); color: #34D399; border-radius: 999px; padding: 4px 10px; font-size: 11px; font-weight: 800; }
QLabel#pillIdle { background: rgba(148, 163, 184, 0.12); color: #94A3B8; border-radius: 999px; padding: 4px 10px; font-size: 11px; font-weight: 800; }
QTableWidget { background: transparent; border: none; gridline-color: #1C2740; color: #E8EEF7; font-size: 13px; selection-background-color: #15243C; selection-color: #F4F7FB; }
QTableWidget::item { padding: 8px; border-bottom: 1px solid #162033; }
QHeaderView::section { background: transparent; color: #7F8DA3; border: none; border-bottom: 1px solid #1C2740; padding: 10px 8px; font-size: 11px; font-weight: 700; letter-spacing: 0.5px; }
QListWidget { background: transparent; border: none; color: #D5DEEB; font-size: 13px; }
QListWidget::item { padding: 10px 8px; border-bottom: 1px solid #162033; }
QLineEdit, QComboBox, QSpinBox { background: #101827; color: #E8EEF7; border: 1px solid #243049; border-radius: 10px; padding: 8px 10px; min-height: 18px; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid #14B8A6; }
QComboBox QAbstractItemView { background: #101827; color: #E8EEF7; selection-background-color: #15243C; border: 1px solid #243049; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 4px; }
QScrollBar::handle:vertical { background: #243049; border-radius: 4px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""