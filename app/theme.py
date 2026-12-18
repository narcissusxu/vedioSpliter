"""主题 (浅色 / 深色) QSS 样式表与切换工具"""

from __future__ import annotations

from PySide6.QtGui import QPalette, QColor
from PySide6.QtWidgets import QApplication


# ============================ 浅色 (白天) 主题 ============================
LIGHT_QSS = """
* {
    font-family: "Microsoft YaHei UI", "Segoe UI", "PingFang SC", sans-serif;
    font-size: 13px;
    color: #1f2329;
}

QMainWindow, QWidget#central {
    background-color: #f5f6f8;
}

QGroupBox {
    background-color: #ffffff;
    border: 1px solid #e0e3e8;
    border-radius: 8px;
    margin-top: 14px;
    padding: 14px 14px 12px 14px;
    font-weight: 600;
    color: #1f2329;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    background-color: #ffffff;
    color: #2b6cff;
}

QLabel {
    background: transparent;
    color: #1f2329;
}
QLabel#infoValue {
    color: #2b6cff;
    font-weight: 600;
}
QLabel#infoTitle {
    color: #646a73;
    font-weight: 500;
}

QLineEdit {
    background-color: #ffffff;
    border: 1px solid #d4d7de;
    border-radius: 6px;
    padding: 6px 8px;
    selection-background-color: #2b6cff;
    selection-color: #ffffff;
}
QLineEdit:focus {
    border: 1px solid #2b6cff;
}
QLineEdit:disabled {
    background-color: #f0f1f4;
    color: #b3b7bf;
}
QLineEdit[readOnly="true"] {
    background-color: #fafbfc;
    color: #4e5969;
}

QPushButton {
    background-color: #ffffff;
    border: 1px solid #d4d7de;
    border-radius: 6px;
    padding: 6px 14px;
    color: #1f2329;
}
QPushButton:hover {
    border-color: #2b6cff;
    color: #2b6cff;
}
QPushButton:pressed {
    background-color: #eef2ff;
}
QPushButton:disabled {
    color: #c0c3c9;
    border-color: #e0e3e8;
    background-color: #f5f6f8;
}
QPushButton#primaryBtn {
    background-color: #2b6cff;
    border: 1px solid #2b6cff;
    color: #ffffff;
    font-weight: 600;
    padding: 8px 18px;
}
QPushButton#primaryBtn:hover {
    background-color: #1f57e6;
    border-color: #1f57e6;
    color: #ffffff;
}
QPushButton#primaryBtn:pressed {
    background-color: #1849c0;
}
QPushButton#primaryBtn:disabled {
    background-color: #c0c6e8;
    border-color: #c0c6e8;
    color: #ffffff;
}
QPushButton#themeBtn {
    background-color: transparent;
    border: 1px solid #d4d7de;
    border-radius: 14px;
    padding: 4px 12px;
    color: #4e5969;
}
QPushButton#themeBtn:hover {
    border-color: #2b6cff;
    color: #2b6cff;
}

QProgressBar {
    background-color: #eef0f3;
    border: none;
    border-radius: 6px;
    text-align: center;
    color: #1f2329;
    min-height: 18px;
}
QProgressBar::chunk {
    background-color: #2b6cff;
    border-radius: 6px;
}

QPlainTextEdit#logView {
    background-color: #ffffff;
    border: 1px solid #e0e3e8;
    border-radius: 6px;
    color: #1f2329;
    padding: 6px;
    selection-background-color: #2b6cff;
    selection-color: #ffffff;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #c7cad1;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #a8acb5;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: #c7cad1;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: #a8acb5;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

QToolTip {
    background-color: #1f2329;
    color: #ffffff;
    border: none;
    padding: 4px 8px;
    border-radius: 4px;
}
"""


# ============================ 深色 (黑夜) 主题 ============================
DARK_QSS = """
* {
    font-family: "Microsoft YaHei UI", "Segoe UI", "PingFang SC", sans-serif;
    font-size: 13px;
    color: #e6e8eb;
}

QMainWindow, QWidget#central {
    background-color: #1a1d23;
}

QGroupBox {
    background-color: #232730;
    border: 1px solid #353a45;
    border-radius: 8px;
    margin-top: 14px;
    padding: 14px 14px 12px 14px;
    font-weight: 600;
    color: #e6e8eb;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    background-color: #232730;
    color: #5b8cff;
}

QLabel {
    background: transparent;
    color: #e6e8eb;
}
QLabel#infoValue {
    color: #5b8cff;
    font-weight: 600;
}
QLabel#infoTitle {
    color: #9aa0ac;
    font-weight: 500;
}

QLineEdit {
    background-color: #2b303a;
    border: 1px solid #3d4452;
    border-radius: 6px;
    padding: 6px 8px;
    color: #e6e8eb;
    selection-background-color: #5b8cff;
    selection-color: #ffffff;
}
QLineEdit:focus {
    border: 1px solid #5b8cff;
}
QLineEdit:disabled {
    background-color: #20242c;
    color: #5e6470;
}
QLineEdit[readOnly="true"] {
    background-color: #262b34;
    color: #b8bdc7;
}

QPushButton {
    background-color: #2b303a;
    border: 1px solid #3d4452;
    border-radius: 6px;
    padding: 6px 14px;
    color: #e6e8eb;
}
QPushButton:hover {
    border-color: #5b8cff;
    color: #5b8cff;
}
QPushButton:pressed {
    background-color: #313847;
}
QPushButton:disabled {
    color: #5e6470;
    border-color: #353a45;
    background-color: #20242c;
}
QPushButton#primaryBtn {
    background-color: #5b8cff;
    border: 1px solid #5b8cff;
    color: #ffffff;
    font-weight: 600;
    padding: 8px 18px;
}
QPushButton#primaryBtn:hover {
    background-color: #4474ff;
    border-color: #4474ff;
    color: #ffffff;
}
QPushButton#primaryBtn:pressed {
    background-color: #2f66f0;
}
QPushButton#primaryBtn:disabled {
    background-color: #3a4257;
    border-color: #3a4257;
    color: #8b91a3;
}
QPushButton#themeBtn {
    background-color: transparent;
    border: 1px solid #3d4452;
    border-radius: 14px;
    padding: 4px 12px;
    color: #9aa0ac;
}
QPushButton#themeBtn:hover {
    border-color: #5b8cff;
    color: #5b8cff;
}

QProgressBar {
    background-color: #2b303a;
    border: none;
    border-radius: 6px;
    text-align: center;
    color: #e6e8eb;
    min-height: 18px;
}
QProgressBar::chunk {
    background-color: #5b8cff;
    border-radius: 6px;
}

QPlainTextEdit#logView {
    background-color: #1f232b;
    border: 1px solid #353a45;
    border-radius: 6px;
    color: #d6d9de;
    padding: 6px;
    selection-background-color: #5b8cff;
    selection-color: #ffffff;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #4a5160;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #5e6676;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 0;
}
QScrollBar::handle:horizontal {
    background: #4a5160;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: #5e6676;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

QToolTip {
    background-color: #e6e8eb;
    color: #1a1d23;
    border: none;
    padding: 4px 8px;
    border-radius: 4px;
}
"""


def _apply_palette(app: QApplication, dark: bool) -> None:
    """通过 QPalette 设置基础颜色, 保证未覆盖到的控件也响应主题"""
    pal = QPalette()
    if dark:
        pal.setColor(QPalette.Window, QColor("#1a1d23"))
        pal.setColor(QPalette.WindowText, QColor("#e6e8eb"))
        pal.setColor(QPalette.Base, QColor("#2b303a"))
        pal.setColor(QPalette.AlternateBase, QColor("#232730"))
        pal.setColor(QPalette.Text, QColor("#e6e8eb"))
        pal.setColor(QPalette.Button, QColor("#2b303a"))
        pal.setColor(QPalette.ButtonText, QColor("#e6e8eb"))
        pal.setColor(QPalette.Highlight, QColor("#5b8cff"))
        pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
        pal.setColor(QPalette.ToolTipBase, QColor("#e6e8eb"))
        pal.setColor(QPalette.ToolTipText, QColor("#1a1d23"))
        pal.setColor(QPalette.PlaceholderText, QColor("#5e6470"))
    else:
        pal.setColor(QPalette.Window, QColor("#f5f6f8"))
        pal.setColor(QPalette.WindowText, QColor("#1f2329"))
        pal.setColor(QPalette.Base, QColor("#ffffff"))
        pal.setColor(QPalette.AlternateBase, QColor("#fafbfc"))
        pal.setColor(QPalette.Text, QColor("#1f2329"))
        pal.setColor(QPalette.Button, QColor("#ffffff"))
        pal.setColor(QPalette.ButtonText, QColor("#1f2329"))
        pal.setColor(QPalette.Highlight, QColor("#2b6cff"))
        pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
        pal.setColor(QPalette.ToolTipBase, QColor("#1f2329"))
        pal.setColor(QPalette.ToolTipText, QColor("#ffffff"))
        pal.setColor(QPalette.PlaceholderText, QColor("#8a8f99"))
    app.setPalette(pal)


def apply_theme(app: QApplication, dark: bool) -> None:
    """应用浅色或深色主题 (QSS + QPalette 同时刷新)"""
    _apply_palette(app, dark)
    app.setStyleSheet(DARK_QSS if dark else LIGHT_QSS)
