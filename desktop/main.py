"""PyQt6 desktop client for the competitor monitoring assistant."""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from api_client import api_client
from styles import DARK_THEME


class Worker(QThread):
    finished = pyqtSignal(dict)

    def __init__(self, func, *args):
        super().__init__()
        self.func = func
        self.args = args

    def run(self) -> None:
        self.finished.emit(self.func(*self.args))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Мониторинг конкурентов")
        self.resize(1280, 820)
        self.setMinimumSize(1100, 720)
        self.setStyleSheet(DARK_THEME)
        self.selected_image: str | None = None
        self.worker: Worker | None = None

        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)

        self._build_sidebar(layout)
        self._build_content(layout)
        self._set_server_status()

    def _build_sidebar(self, parent: QHBoxLayout) -> None:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(270)
        layout = QVBoxLayout(sidebar)

        logo = QLabel("CompetitorAI")
        logo.setObjectName("logo")
        layout.addWidget(logo)

        self.nav_buttons = []
        for index, text in enumerate(("Анализ текста", "Анализ изображений", "Парсинг сайта", "История")):
            button = QPushButton(text)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.clicked.connect(lambda _, idx=index: self.switch_tab(idx))
            self.nav_buttons.append(button)
            layout.addWidget(button)
        self.nav_buttons[0].setChecked(True)

        layout.addStretch()
        self.status = QLabel()
        self.status.setObjectName("muted")
        layout.addWidget(self.status)
        parent.addWidget(sidebar)

    def _build_content(self, parent: QHBoxLayout) -> None:
        wrapper = QWidget()
        layout = QVBoxLayout(wrapper)
        layout.setContentsMargins(36, 28, 36, 28)

        title = QLabel("Мониторинг конкурентов")
        title.setObjectName("title")
        subtitle = QLabel("Desktop-клиент для мультимодального AI-анализа конкурентов")
        subtitle.setObjectName("subtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._text_tab())
        self.stack.addWidget(self._image_tab())
        self.stack.addWidget(self._parse_tab())
        self.stack.addWidget(self._history_tab())
        layout.addWidget(self.stack, 1)

        self.loading = QFrame()
        loading_layout = QVBoxLayout(self.loading)
        loading_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedWidth(340)
        self.loading_label = QLabel("Анализирую данные...")
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        loading_layout.addWidget(self.progress)
        loading_layout.addWidget(self.loading_label)
        self.loading.hide()
        layout.addWidget(self.loading)

        self.results_area = QScrollArea()
        self.results_area.setWidgetResizable(True)
        self.results = QWidget()
        self.results_layout = QVBoxLayout(self.results)
        self.results_area.setWidget(self.results)
        self.results_area.hide()
        layout.addWidget(self.results_area, 2)

        parent.addWidget(wrapper, 1)

    def _card(self) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 22, 22, 22)
        return card, layout

    def _text_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        card, layout = self._card()
        layout.addWidget(QLabel("Анализ текста конкурента"))
        hint = QLabel("Вставьте текст сайта, рекламы или описания продукта.")
        hint.setObjectName("muted")
        layout.addWidget(hint)
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Вставьте текст конкурента для анализа...")
        self.text_input.setMinimumHeight(210)
        layout.addWidget(self.text_input)
        button = QPushButton("Проанализировать")
        button.setObjectName("primary")
        button.clicked.connect(self.analyze_text)
        layout.addWidget(button)
        outer.addWidget(card)
        outer.addStretch()
        return tab

    def _image_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        card, layout = self._card()
        layout.addWidget(QLabel("Анализ изображения"))
        hint = QLabel("Загрузите баннер, скриншот сайта или фото упаковки.")
        hint.setObjectName("muted")
        layout.addWidget(hint)
        self.image_preview = QLabel("Нажмите, чтобы выбрать изображение")
        self.image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_preview.setMinimumHeight(260)
        self.image_preview.setStyleSheet("border: 2px dashed #334155; border-radius: 14px; color: #94a3b8;")
        self.image_preview.mousePressEvent = lambda _: self.select_image()
        layout.addWidget(self.image_preview)
        button = QPushButton("Проанализировать")
        button.setObjectName("primary")
        button.clicked.connect(self.analyze_image)
        layout.addWidget(button)
        outer.addWidget(card)
        outer.addStretch()
        return tab

    def _parse_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        card, layout = self._card()
        layout.addWidget(QLabel("Парсинг сайта через Chrome"))
        hint = QLabel("Selenium откроет страницу, сделает скриншот, ИИ проанализирует сайт.")
        hint.setObjectName("muted")
        layout.addWidget(hint)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("example.com")
        layout.addWidget(self.url_input)
        button = QPushButton("Парсить и анализировать")
        button.setObjectName("primary")
        button.clicked.connect(self.parse_site)
        layout.addWidget(button)
        outer.addWidget(card)
        outer.addStretch()
        return tab

    def _history_tab(self) -> QWidget:
        tab = QWidget()
        outer = QVBoxLayout(tab)
        row = QHBoxLayout()
        row.addWidget(QLabel("История запросов"))
        row.addStretch()
        clear = QPushButton("Очистить")
        clear.setObjectName("secondary")
        clear.clicked.connect(self.clear_history)
        row.addWidget(clear)
        outer.addLayout(row)

        self.history_area = QScrollArea()
        self.history_area.setWidgetResizable(True)
        self.history_widget = QWidget()
        self.history_layout = QVBoxLayout(self.history_widget)
        self.history_area.setWidget(self.history_widget)
        outer.addWidget(self.history_area)
        return tab

    def switch_tab(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.results_area.hide()
        for button_index, button in enumerate(self.nav_buttons):
            button.setChecked(button_index == index)
        if index == 3:
            self.load_history()

    def _set_server_status(self) -> None:
        if api_client.health():
            self.status.setText("● Backend активен")
            self.status.setStyleSheet("color: #10b981; padding: 16px;")
        else:
            self.status.setText("● Backend недоступен")
            self.status.setStyleSheet("color: #ef4444; padding: 16px;")

    def _run(self, label: str, func, callback, *args) -> None:
        self.loading_label.setText(label)
        self.loading.show()
        self.results_area.hide()
        self.worker = Worker(func, *args)
        self.worker.finished.connect(lambda result: self._finish(callback, result))
        self.worker.start()

    def _finish(self, callback, result: dict) -> None:
        self.loading.hide()
        callback(result)

    def analyze_text(self) -> None:
        text = self.text_input.toPlainText().strip()
        if len(text) < 10:
            self._error("Введите текст минимум 10 символов.")
            return
        self._run("Анализирую текст...", api_client.analyze_text, self._show_competitor_result, text)

    def select_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Выберите изображение", "", "Images (*.png *.jpg *.jpeg *.gif *.webp)")
        if not path:
            return
        self.selected_image = path
        pixmap = QPixmap(path).scaled(520, 260, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.image_preview.setPixmap(pixmap)
        self.image_preview.setToolTip(Path(path).name)

    def analyze_image(self) -> None:
        if not self.selected_image:
            self._error("Выберите изображение.")
            return
        self._run("Анализирую изображение...", api_client.analyze_image, self._show_image_result, self.selected_image)

    def parse_site(self) -> None:
        url = self.url_input.text().strip()
        if not url:
            self._error("Введите URL сайта.")
            return
        self._run("Открываю Chrome и анализирую сайт...", api_client.parse_demo, self._show_parse_result, url)

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _result_block(self, title: str, lines: list[str]) -> QFrame:
        frame = QFrame()
        frame.setObjectName("resultBlock")
        layout = QVBoxLayout(frame)
        label = QLabel(title)
        label.setStyleSheet("color: #22d3ee; font-weight: 800;")
        layout.addWidget(label)
        for line in lines:
            item = QLabel(f"• {line}")
            item.setWordWrap(True)
            item.setObjectName("muted")
            layout.addWidget(item)
        return frame

    def _show_competitor_result(self, result: dict) -> None:
        if not result.get("success"):
            self._error(result.get("error", "Ошибка анализа."))
            return
        self._render_competitor(result["analysis"])

    def _show_parse_result(self, result: dict) -> None:
        if not result.get("success"):
            self._error(result.get("error", "Ошибка парсинга."))
            return
        self._render_competitor(result["data"]["analysis"])

    def _render_competitor(self, analysis: dict) -> None:
        self._clear_layout(self.results_layout)
        self.results_layout.addWidget(self._result_block("Оценка дизайна", [f"{analysis.get('design_score', 0)}/10"]))
        if analysis.get("animation_potential"):
            self.results_layout.addWidget(self._result_block("Потенциал анимации", [analysis["animation_potential"]]))
        self.results_layout.addWidget(self._result_block("Сильные стороны", analysis.get("strengths", [])))
        self.results_layout.addWidget(self._result_block("Слабые стороны", analysis.get("weaknesses", [])))
        self.results_layout.addWidget(self._result_block("Уникальные предложения", analysis.get("unique_offers", [])))
        self.results_layout.addWidget(self._result_block("Рекомендации", analysis.get("recommendations", [])))
        if analysis.get("summary"):
            self.results_layout.addWidget(self._result_block("Резюме", [analysis["summary"]]))
        self.results_layout.addStretch()
        self.results_area.show()

    def _show_image_result(self, result: dict) -> None:
        if not result.get("success"):
            self._error(result.get("error", "Ошибка анализа изображения."))
            return
        analysis = result["analysis"]
        self._clear_layout(self.results_layout)
        self.results_layout.addWidget(self._result_block("Описание", [analysis.get("description", "")]))
        self.results_layout.addWidget(self._result_block("Оценка визуального стиля", [f"{analysis.get('visual_style_score', 0)}/10", analysis.get("visual_style_analysis", "")]))
        self.results_layout.addWidget(self._result_block("Оценка дизайна", [f"{analysis.get('design_score', 0)}/10"]))
        if analysis.get("animation_potential"):
            self.results_layout.addWidget(self._result_block("Потенциал анимации", [analysis["animation_potential"]]))
        self.results_layout.addWidget(self._result_block("Маркетинговые инсайты", analysis.get("marketing_insights", [])))
        self.results_layout.addWidget(self._result_block("Рекомендации", analysis.get("recommendations", [])))
        self.results_layout.addStretch()
        self.results_area.show()

    def load_history(self) -> None:
        self._clear_layout(self.history_layout)
        result = api_client.history()
        items = result.get("items", [])
        if not items:
            self.history_layout.addWidget(QLabel("История пуста."))
            return
        for item in items:
            frame = QFrame()
            frame.setObjectName("historyItem")
            layout = QVBoxLayout(frame)
            layout.addWidget(QLabel(item.get("request_type", "")))
            summary = QLabel(item.get("request_summary", ""))
            summary.setObjectName("muted")
            layout.addWidget(summary)
            try:
                timestamp = datetime.fromisoformat(item["timestamp"]).strftime("%d.%m.%Y %H:%M")
            except Exception:
                timestamp = item.get("timestamp", "")
            time_label = QLabel(timestamp)
            time_label.setObjectName("muted")
            layout.addWidget(time_label)
            self.history_layout.addWidget(frame)
        self.history_layout.addStretch()

    def clear_history(self) -> None:
        api_client.clear_history()
        self.load_history()

    def _error(self, message: str) -> None:
        QMessageBox.critical(self, "Ошибка", message)


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
