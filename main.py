"""视频等分切割工具 - 程序入口

PyInstaller 打包时通过 --windowed / --noconsole 隐藏控制台窗口,
此处不做额外 stdio 重定向, 保持 GUI 独立运行.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow


def main() -> int:
    # 在高 DPI 屏幕上启用自动缩放 (Qt6 默认开启, 这里显式声明保持一致)
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("视频等分切割工具")
    app.setApplicationDisplayName("视频等分切割工具")
    app.setOrganizationName("VideoSplit")

    # 系统无衬线干净字体
    font = QFont("Microsoft YaHei UI", 9)
    app.setFont(font)

    window = MainWindow(app)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
