"""Главное окно: вкладки, карточки сверху и диалог подписки."""
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal

from PySide6.QtCore import QDate, QSettings, Qt
from PySide6.QtGui import QColor, QTextCharFormat
from PySide6.QtWidgets import (
    QAbstractItemView, QCalendarWidget, QCheckBox, QComboBox, QDateEdit, QDialog,
    QDialogButtonBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QListWidget, QMainWindow, QMessageBox, QPushButton,
    QSpinBox, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from .api_client import ApiError
from .models import PERIODS, Subscription
from .theme import INK, ROSE, THEMES, Header, apply_theme


def make_table(headers: list[str]) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.verticalHeader().hide()
    table.setShowGrid(False)
    table.setAlternatingRowColors(True)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    return table


def fill(table: QTableWidget, rows: list[list[str]]) -> None:
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            table.setItem(r, c, QTableWidgetItem(text))


class SubscriptionDialog(QDialog):
    """Добавление и редактирование подписки с проверкой ввода."""

    def __init__(self, currencies, sub: Subscription | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Изменить подписку" if sub else "Новая подписка")
        self.sub_id = sub.id if sub else ""
        self.name = QLineEdit()
        self.amount = QDoubleSpinBox(maximum=10_000_000, decimals=2)
        self.currency = QComboBox()
        self.currency.addItems(list(currencies))
        self.period = QComboBox()
        for title, months in PERIODS.items():
            self.period.addItem(title, months)
        self.start = QDateEdit(QDate.currentDate(), calendarPopup=True)
        self.last_day = QCheckBox("В последний день месяца")
        self.remind = QSpinBox(maximum=30, value=3, suffix=" дн.")
        self.error = QLabel()
        self.error.setObjectName("errorLabel")
        if sub:
            self.name.setText(sub.name)
            self.amount.setValue(float(sub.amount))
            self.currency.setCurrentText(sub.currency)
            self.period.setCurrentIndex(self.period.findData(sub.period))
            self.start.setDate(QDate(sub.start.year, sub.start.month, sub.start.day))
            self.last_day.setChecked(sub.last_day)
            self.remind.setValue(sub.remind_days)
        form = QFormLayout(self)
        for label, widget in (("Название", self.name), ("Сумма", self.amount),
                              ("Валюта", self.currency), ("Период", self.period),
                              ("Первое списание", self.start), ("", self.last_day),
                              ("Напомнить за", self.remind), ("", self.error)):
            form.addRow(label, widget)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def accept(self):
        if not self.name.text().strip():
            self.error.setText("Введите название подписки")
        elif self.amount.value() <= 0:
            self.error.setText("Сумма должна быть больше нуля")
        else:
            super().accept()

    def result_subscription(self) -> Subscription:
        return Subscription(
            name=self.name.text().strip(),
            amount=Decimal(f"{self.amount.value():.2f}"),
            currency=self.currency.currentText(),
            period=self.period.currentData(),
            start=self.start.date().toPython(),
            last_day=self.last_day.isChecked(),
            remind_days=self.remind.value(),
            id=self.sub_id,
        )


class MainWindow(QMainWindow):
    def __init__(self, service, login: str):
        super().__init__()
        self.service = service
        self.logout_requested = False
        self.settings = QSettings("Study", "Subscriptions")
        self.setWindowTitle(f"Менеджер подписок — {login}")
        self.resize(900, 680)
        self.header = Header()
        self.header.theme_button.clicked.connect(self.toggle_theme)
        self.header.logout_button.clicked.connect(self.logout)
        self.cards = [QLabel() for _ in range(3)]
        cards_row = QHBoxLayout()
        for card in self.cards:
            card.setObjectName("card")
            cards_row.addWidget(card)
        self.banner = QLabel(wordWrap=True)
        self.banner.setObjectName("banner")
        tabs = QTabWidget()
        tabs.addTab(self._list_tab(), "Подписки")
        tabs.addTab(self._calendar_tab(), "Календарь")
        tabs.addTab(self._forecast_tab(), "Прогноз")
        tabs.addTab(self._rates_tab(), "Курсы")
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addWidget(self.header)
        layout.addLayout(cards_row)
        layout.addWidget(self.banner)
        layout.addWidget(tabs)
        self.setCentralWidget(root)
        saved = self.settings.value("theme", "light")
        self.set_theme(saved if saved in THEMES else "light")
        self.refresh()

    # --- построение вкладок ---
    def _list_tab(self):
        page, layout, bar = QWidget(), QVBoxLayout(), QHBoxLayout()
        self.search = QLineEdit(placeholderText="Поиск по названию")
        self.search.textChanged.connect(self.render_table)
        bar.addWidget(self.search)
        for text, slot in (("Добавить", self.add), ("Изменить", self.edit),
                           ("Удалить", self.remove)):
            button = QPushButton(text)
            button.clicked.connect(slot)
            bar.addWidget(button)
        self.table = make_table(["Название", "Сумма", "Период", "Следующее списание"])
        self.table.doubleClicked.connect(self.edit)
        layout.addLayout(bar)
        layout.addWidget(self.table)
        page.setLayout(layout)
        return page

    def _calendar_tab(self):
        page = QWidget()
        layout = QHBoxLayout(page)
        self.calendar = QCalendarWidget()
        self.day_list = QListWidget()
        self.calendar.selectionChanged.connect(self.show_day)
        self.calendar.currentPageChanged.connect(self.mark_days)
        layout.addWidget(self.calendar, 2)
        layout.addWidget(self.day_list, 1)
        return page

    def _forecast_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.forecast_table = make_table(["Месяц", "Расходы, RUB"])
        self.total = QLabel()
        layout.addWidget(self.forecast_table)
        layout.addWidget(self.total)
        return page

    def _rates_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        self.rate_boxes = {}
        for code in ("USD", "EUR"):
            box = QDoubleSpinBox(minimum=0.0001, maximum=100_000, decimals=4)
            # курс отправляется на сервер, когда пользователь закончил ввод
            box.editingFinished.connect(lambda c=code, b=box: self.set_rate(c, b.value()))
            self.rate_boxes[code] = box
            form.addRow(f"1 {code} в рублях", box)
        return page

    # --- тема и выход ---
    @contextmanager
    def server_errors(self):
        """Показывает ошибку сервера в окне вместо падения программы."""
        try:
            yield
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", str(exc))

    def set_theme(self, name):
        self.theme = name
        apply_theme(name)
        self.settings.setValue("theme", name)
        self.header.theme_button.setText("Тёмная тема" if name == "light" else "Светлая тема")
        fmt = QTextCharFormat()  # заголовки и выходные календаря в цветах темы
        fmt.setForeground(QColor(THEMES[name]["text"]))
        fmt.setBackground(QColor(THEMES[name]["surface"]))
        self.calendar.setHeaderTextFormat(fmt)
        for day in (Qt.Saturday, Qt.Sunday):
            self.calendar.setWeekdayTextFormat(day, fmt)

    def toggle_theme(self):
        self.set_theme("dark" if self.theme == "light" else "light")
        self.mark_days()

    def logout(self):
        self.logout_requested = True
        self.close()

    # --- действия ---
    def set_rate(self, code, value):
        with self.server_errors():
            self.service.set_rate(code, Decimal(f"{value:.4f}"))
            self.refresh()

    def selected(self):
        row = self.table.currentRow()
        if row < 0 or not self.table.selectedItems():
            QMessageBox.information(self, "Подписки", "Сначала выберите подписку в таблице")
            return None
        return self.service.items[self.table.item(row, 0).data(Qt.UserRole)]

    def open_dialog(self, sub=None):
        dialog = SubscriptionDialog(self.service.rates, sub, self)
        if dialog.exec():
            with self.server_errors():
                self.service.save(dialog.result_subscription())
                self.refresh()

    def add(self):
        self.open_dialog()

    def edit(self):
        if sub := self.selected():
            self.open_dialog(sub)

    def remove(self):
        sub = self.selected()
        if sub and QMessageBox.question(
                self, "Удаление", f"Удалить «{sub.name}»?") == QMessageBox.Yes:
            with self.server_errors():
                self.service.delete(sub.id)
                self.refresh()

    # --- обновление экранов ---
    def refresh(self):
        """Загружает данные с сервера и обновляет все вкладки."""
        with self.server_errors():
            self.service.reload()
            for code, box in self.rate_boxes.items():
                box.setValue(float(self.service.rates[code]))
            self.render_table()
            forecast = self.service.forecast()
            fill(self.forecast_table, [[m, f"{v:.2f}"] for m, v in forecast])
            total = sum((v for _, v in forecast), Decimal(0))
            self.total.setText(f"Итого за 12 месяцев: {total:.2f} RUB")
            self.update_cards(total)
            notes = [f"{s.name}: {d:%d.%m}, {s.amount:.2f} {s.currency}"
                     for d, s in self.service.reminders()]
            self.banner.setText("Скоро спишется: " + "; ".join(notes) if notes
                                else "Ближайших напоминаний нет")
            self.mark_days()
            self.show_day()

    def render_table(self):
        query = self.search.text().lower()
        shown = [s for s in self.service.items.values() if query in s.name.lower()]
        titles = {months: title for title, months in PERIODS.items()}
        fill(self.table, [
            [s.name, f"{s.amount:.2f} {s.currency}", titles[s.period],
             f"{s.next_charge:%d.%m.%Y}"] for s in shown])
        for row, s in enumerate(shown):
            self.table.item(row, 0).setData(Qt.UserRole, s.id)
        self.table.clearSelection()

    def update_cards(self, total):
        items = self.service.items.values()
        nearest = min(items, key=lambda s: s.next_charge, default=None)
        self.cards[0].setText(f"Подписок: {len(items)}")
        self.cards[1].setText(
            f"Ближайшее: {nearest.next_charge:%d.%m} · {nearest.name}" if nearest
            else "Ближайшее: —")
        self.cards[2].setText(f"За 12 месяцев: {total:,.0f} ₽".replace(",", " "))

    def mark_days(self, *_):
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())  # сброс отметок
        first = date(self.calendar.yearShown(), self.calendar.monthShown(), 1)
        mark = QTextCharFormat()
        mark.setBackground(QColor(ROSE))
        mark.setForeground(QColor(INK))
        with self.server_errors():
            for d, _ in self.service.events(first - timedelta(7), first + timedelta(45)):
                self.calendar.setDateTextFormat(QDate(d.year, d.month, d.day), mark)

    def show_day(self):
        day = self.calendar.selectedDate().toPython()
        self.day_list.clear()
        with self.server_errors():
            items = [f"{s.name}: {s.amount:.2f} {s.currency}"
                     for _, s in self.service.events(day, day)]
            self.day_list.addItems(items or ["В этот день списаний нет"])
