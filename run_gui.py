import os
import sys

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from desktop.api_client import ApiClient
from desktop.login import LoginDialog
from desktop.service import RemoteService
from desktop.theme import THEMES, apply_theme, load_fonts
from desktop.ui import MainWindow

API_URL = os.getenv("SUBS_API_URL", "http://127.0.0.1:3000")

def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    load_fonts()
    saved = QSettings("Study", "Subscriptions").value("theme", "light")
    apply_theme(saved if saved in THEMES else "light")
    while True:  # после «Выйти» снова показываем окно входа
        api = ApiClient(API_URL)
        if not LoginDialog(api).exec():
            return 0
        window = MainWindow(RemoteService(api), api.login)
        window.show()
        app.exec()
        if not window.logout_requested:
            return 0


if __name__ == "__main__":
    sys.exit(main())
