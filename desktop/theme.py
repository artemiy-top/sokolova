"""Оформление: палитры, QSS, шрифты и шапка с леопардовой полосой."""
from pathlib import Path
from string import Template

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QFontDatabase, QPainter, QPalette, QPixmap, QTransform
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

RES = Path(__file__).resolve().parent.parent / "resources"
INK, ROSE, CREAM = "#1E151C", "#C56F8C", "#FFECDA"

THEMES = {
    "light": dict(bg=CREAM, surface="#FFF8F1", alt="#FFEFE0", text=INK, border="#E6C3B8",
                  error="#A3143C"),
    "dark": dict(bg=INK, surface="#2C1F29", alt="#35262F", text=CREAM, border="#553D4F",
                 error="#FF9DB5"),
}

QSS = Template("""
QWidget { font-family: "Playfair Display", "Georgia"; font-size: 15px; color: $text; }
QMainWindow, QDialog, QMessageBox { background: $bg; }
QLabel#scriptTitle { font-family: "Great Vibes", "Segoe Script", "Snell Roundhand";
                     font-size: 46px; color: $rose; }
QLabel#boldTitle { font-size: 34px; font-weight: 900; letter-spacing: 2px; }
QLabel#banner { background: $surface; border-radius: 12px; padding: 10px 14px; }
QLabel#errorLabel { color: $error; }
QPushButton { background: $rose; color: $ink; border: none; border-radius: 16px;
              padding: 8px 18px; font-weight: bold; }
QPushButton:hover { background: #D68BA4; }
QPushButton:pressed { background: #B86481; }
QPushButton:focus { border: 2px solid $text; }
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {
    background: $surface; border: 1px solid $border; border-radius: 10px; padding: 6px 10px; }
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 2px solid $rose; }
QTabWidget::pane { border: none; }
QTabBar::tab { padding: 8px 18px; margin: 0 4px 8px 0; border-radius: 14px; background: $surface; }
QTabBar::tab:hover { border: 1px solid $rose; }
QTabBar::tab:selected { background: $rose; color: $ink; }
QTableWidget, QListWidget { background: $surface; border: 1px solid $border;
    border-radius: 12px; padding: 4px; gridline-color: $border; }
QHeaderView::section { background: $surface; border: none; padding: 8px;
    border-bottom: 2px solid $rose; font-weight: bold; }
QAbstractItemView { selection-background-color: $rose; selection-color: $ink; }
QCalendarWidget QWidget#qt_calendar_navigationbar { background: $rose; }
QCalendarWidget QToolButton { color: $ink; background: transparent; border-radius: 8px; padding: 6px; }
QCalendarWidget QToolButton:hover { background: $cream; }
QTableWidget { alternate-background-color: $alt; }
QLabel#card { background: $surface; border: 1px solid $border; border-left: 5px solid $rose;
              border-radius: 14px; padding: 12px 16px; font-weight: bold; }
QPushButton#ghost { background: transparent; color: $text; border: 1px solid $rose; }
QPushButton#ghost:hover { background: $rose; color: $ink; }
QPushButton#link { background: transparent; color: $rose; font-weight: normal;
                   text-decoration: underline; padding: 4px; }
QCheckBox { spacing: 8px; }
QCalendarWidget QAbstractItemView { background: $surface;
    selection-background-color: $text; selection-color: $bg; }
""")


def load_fonts() -> None:
    """Подключает все шрифты из resources/fonts (если они там есть)."""
    for font in (RES / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(font))


def apply_theme(name: str) -> None:
    colors = THEMES[name]
    app = QApplication.instance()
    palette = QPalette()
    for role, key in (("Window", "bg"), ("WindowText", "text"), ("Base", "surface"),
                      ("AlternateBase", "alt"), ("Text", "text"), ("Button", "surface"),
                      ("ButtonText", "text"), ("PlaceholderText", "border")):
        palette.setColor(getattr(QPalette, role), QColor(colors[key]))
    palette.setColor(QPalette.Highlight, QColor(ROSE))
    palette.setColor(QPalette.HighlightedText, QColor(INK))
    app.setPalette(palette)
    app.setStyleSheet(QSS.substitute(colors, rose=ROSE, ink=INK, cream=CREAM))


class LeopardStrip(QWidget):
    """Полоса с узором; соседние плитки зеркальны, чтобы скрыть швы."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(36)
        source = QPixmap(str(RES / "leopard.png"))
        self.tile = QPixmap()
        if not source.isNull():
            half = source.scaledToHeight(80, Qt.SmoothTransformation)
            self.tile = QPixmap(half.width() * 2, half.height())
            painter = QPainter(self.tile)
            painter.drawPixmap(0, 0, half)
            painter.drawPixmap(half.width(), 0, half.transformed(QTransform().scale(-1, 1)))
            painter.end()

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.tile.isNull():
            painter.fillRect(self.rect(), QColor(ROSE))
        else:
            painter.drawTiledPixmap(self.rect(), self.tile, QPoint(0, 22))


class Header(QWidget):
    """Заголовок, кнопки темы и выхода и леопардовая полоса."""

    def __init__(self, with_buttons: bool = True):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        for text, name in (("Мои", "scriptTitle"), ("ПОДПИСКИ", "boldTitle")):
            label = QLabel(text)
            label.setObjectName(name)
            row.addWidget(label, alignment=Qt.AlignBottom)
        row.addStretch()
        if with_buttons:
            self.theme_button = QPushButton()
            self.logout_button = QPushButton("Выйти")
            for button in (self.theme_button, self.logout_button):
                button.setObjectName("ghost")
                row.addWidget(button)
        layout.addLayout(row)
        layout.addWidget(LeopardStrip())
