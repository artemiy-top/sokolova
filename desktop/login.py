"""Окно входа и регистрации."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout,
)

from .api_client import ApiClient, ApiError
from .theme import Header


class LoginDialog(QDialog):
    def __init__(self, api: ApiClient):
        super().__init__()
        self.api = api
        self.register_mode = False
        self.setWindowTitle("Менеджер подписок: вход")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        layout.addWidget(Header(with_buttons=False))
        self.subtitle = QLabel()
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.login = QLineEdit(placeholderText="Логин")
        self.password = QLineEdit(placeholderText="Пароль (от 8 символов)")
        self.repeat = QLineEdit(placeholderText="Повторите пароль")
        self.show_password = QCheckBox("Показать пароль")
        self.error = QLabel(wordWrap=True)
        self.error.setObjectName("errorLabel")
        self.submit = QPushButton()
        self.submit.setDefault(True)  # Enter отправляет форму
        self.switch = QPushButton()
        self.switch.setObjectName("link")
        for field in (self.password, self.repeat):
            field.setEchoMode(QLineEdit.Password)
        for widget in (self.subtitle, self.login, self.password, self.repeat,
                       self.show_password, self.error, self.submit, self.switch):
            layout.addWidget(widget)
        self.show_password.toggled.connect(self.toggle_password)
        self.submit.clicked.connect(lambda: self.submit_clicked())
        self.switch.clicked.connect(lambda: self.set_mode(not self.register_mode))
        self.set_mode(False)

    def toggle_password(self, visible: bool) -> None:
        mode = QLineEdit.Normal if visible else QLineEdit.Password
        self.password.setEchoMode(mode)
        self.repeat.setEchoMode(mode)

    def set_mode(self, register: bool) -> None:
        self.register_mode = register
        self.repeat.setVisible(register)
        self.error.clear()
        self.subtitle.setText("Создайте аккаунт" if register else "Войдите в аккаунт")
        self.submit.setText("Зарегистрироваться" if register else "Войти")
        self.switch.setText("Уже есть аккаунт? Войти" if register
                            else "Нет аккаунта? Зарегистрироваться")

    def fail(self, text: str) -> None:
        self.error.setText(text)

    def submit_clicked(self) -> None:
        login, password = self.login.text().strip(), self.password.text()
        if len(login) < 3:
            return self.fail("Логин: минимум 3 символа")
        if len(password) < 8:
            return self.fail("Пароль: минимум 8 символов")
        if self.register_mode and password != self.repeat.text():
            return self.fail("Пароли не совпадают")
        path = "/auth/register" if self.register_mode else "/auth/login"
        try:
            self.api.authorize(path, login, password)
        except ApiError as exc:
            return self.fail(str(exc))
        self.accept()
