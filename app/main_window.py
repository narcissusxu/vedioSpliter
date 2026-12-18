"""主窗口 UI 与交互逻辑"""

from __future__ import annotations

import math
import os
import re
from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIntValidator, QTextCursor
from PySide6.QtWidgets import (
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .ffmpeg_utils import probe_duration
from .theme import apply_theme
from .video_worker import VideoWorker

VIDEO_FILTER = (
    "视频文件 (*.mp4 *.mov *.avi *.mkv *.flv *.wmv *.m4v *.webm *.mpg *.mpeg *.ts *.3gp);;"
    "所有文件 (*.*)"
)

DEFAULT_OUT_DIR_NAME = "video_split_out"


def _format_duration(seconds: float) -> str:
    """把秒数格式化为 HH:MM:SS.mmm"""
    if seconds < 0 or math.isnan(seconds) or math.isinf(seconds):
        return "--"
    total_ms = int(round(seconds * 1000))
    h, rem = divmod(total_ms, 3600 * 1000)
    m, rem = divmod(rem, 60 * 1000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


class OutputPathLineEdit(QLineEdit):
    """只读路径输入框 (单击仍可选中文本用于复制)"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setReadOnly(True)
        self.setPlaceholderText("未选择")


class DurationLineEdit(QLineEdit):
    """切割单段时长输入框

    仅允许输入大于 0 的整数秒. 使用 QIntValidator 过滤非法字符
    (负号、小数点、字母等均无法输入), 无需自定义 keyPressEvent.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setPlaceholderText("例如: 5")
        # 仅允许 >=1 的正整数; QIntValidator 自动拦截负号、小数点、字母
        validator = QIntValidator(self)
        validator.setBottom(1)
        self.setValidator(validator)
        # 限制最大长度, 防止误输入过长 (10 位足够覆盖大视频)
        self.setMaxLength(10)


class MainWindow(QMainWindow):
    """视频等分切割工具主窗口"""

    def __init__(self, app) -> None:
        super().__init__()
        self._app = app
        self._dark = False
        self._video_path: Optional[str] = None
        self._total_duration: Optional[float] = None
        self._worker: Optional[VideoWorker] = None

        self.setWindowTitle("视频等分切割工具")
        self.setMinimumSize(720, 560)
        self.resize(820, 640)

        self._build_ui()
        apply_theme(self._app, self._dark)
        self._refresh_theme_btn()
        self._update_state()

    # ============================ UI 构建 ============================
    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        # 顶部标题栏
        header = QHBoxLayout()
        header.setSpacing(8)
        title = QLabel("视频等分切割工具")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        header.addWidget(title)
        header.addStretch(1)
        self.theme_btn = QPushButton("切换主题")
        self.theme_btn.setObjectName("themeBtn")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.clicked.connect(self._on_toggle_theme)
        header.addWidget(self.theme_btn)
        root.addLayout(header)

        # ---- 文件与参数 GroupBox ----
        param_box = QGroupBox("文件与参数")
        param_grid = QGridLayout(param_box)
        param_grid.setHorizontalSpacing(10)
        param_grid.setVerticalSpacing(10)
        param_grid.setColumnStretch(1, 1)

        self.select_video_btn = QPushButton("选择本地视频")
        self.select_video_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.select_video_btn.clicked.connect(self._on_select_video)
        self.video_path_edit = OutputPathLineEdit()
        param_grid.addWidget(QLabel("源视频:"), 0, 0)
        param_grid.addWidget(self.select_video_btn, 0, 1)
        param_grid.addWidget(self.video_path_edit, 0, 2)

        self.duration_edit = DurationLineEdit()
        self.duration_edit.textChanged.connect(self._on_duration_changed)
        param_grid.addWidget(QLabel("切割单段时长 (秒):"), 1, 0)
        param_grid.addWidget(self.duration_edit, 1, 1, 1, 2)

        self.select_out_btn = QPushButton("选择输出文件夹")
        self.select_out_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.select_out_btn.clicked.connect(self._on_select_output)
        self.out_dir_edit = OutputPathLineEdit()
        self.out_dir_edit.setPlaceholderText("默认: 原视频同目录下的 video_split_out")
        param_grid.addWidget(QLabel("输出目录:"), 2, 0)
        param_grid.addWidget(self.select_out_btn, 2, 1)
        param_grid.addWidget(self.out_dir_edit, 2, 2)

        root.addWidget(param_box)

        # ---- 任务信息 GroupBox ----
        info_box = QGroupBox("任务信息")
        info_grid = QGridLayout(info_box)
        info_grid.setHorizontalSpacing(20)
        info_grid.setVerticalSpacing(8)
        info_grid.setColumnStretch(1, 1)
        info_grid.setColumnStretch(3, 1)

        self.total_dur_label = QLabel("--")
        self.total_dur_label.setObjectName("infoValue")
        self.seg_count_label = QLabel("--")
        self.seg_count_label.setObjectName("infoValue")
        label_total = QLabel("原视频总时长:")
        label_total.setObjectName("infoTitle")
        info_grid.addWidget(label_total, 0, 0)
        info_grid.addWidget(self.total_dur_label, 0, 1)
        label_seg = QLabel("预估片段数量:")
        label_seg.setObjectName("infoTitle")
        info_grid.addWidget(label_seg, 0, 2)
        info_grid.addWidget(self.seg_count_label, 0, 3)
        root.addWidget(info_box)

        # ---- 操作栏 (开始 / 进度) ----
        action_box = QGroupBox("执行")
        action_layout = QVBoxLayout(action_box)
        action_layout.setSpacing(10)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.start_btn = QPushButton("开始切割")
        self.start_btn.setObjectName("primaryBtn")
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.clicked.connect(self._on_start)
        self.cancel_btn = QPushButton("取消任务")
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.clicked.connect(self._on_cancel)
        self.cancel_btn.setEnabled(False)
        btn_row.addStretch(1)
        btn_row.addWidget(self.start_btn)
        btn_row.addWidget(self.cancel_btn)
        action_layout.addLayout(btn_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("就绪")
        action_layout.addWidget(self.progress_bar)
        root.addWidget(action_box)

        # ---- 日志区 ----
        log_box = QGroupBox("运行日志")
        log_layout = QVBoxLayout(log_box)
        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("logView")
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(2000)  # 防止日志无限增长
        log_layout.addWidget(self.log_view)
        root.addWidget(log_box, 1)  # 拉伸系数 1, 占据剩余空间

    # ============================ 主题 ============================
    def _on_toggle_theme(self) -> None:
        self._dark = not self._dark
        apply_theme(self._app, self._dark)
        self._refresh_theme_btn()
        self._append_log(f"[theme] 已切换至 {'深色' if self._dark else '浅色'} 主题")

    def _refresh_theme_btn(self) -> None:
        # 按钮文字显示"可切换到的目标模式"
        self.theme_btn.setText("深色模式" if not self._dark else "浅色模式")

    # ============================ 文件选择 ============================
    def _on_select_video(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "选择本地视频", "", VIDEO_FILTER)
        if not path:
            return
        self._video_path = path
        self.video_path_edit.setText(path)
        self._total_duration = None
        self.total_dur_label.setText("探测中...")
        self.seg_count_label.setText("--")
        self._append_log(f"[file] 已选择视频: {path}")
        # 异步探测时长, 避免阻塞 UI (大文件探测可能耗时)
        QTimer.singleShot(0, self._probe_video_duration)
        self._update_state()

    def _probe_video_duration(self) -> None:
        if not self._video_path:
            return
        try:
            total = probe_duration(self._video_path)
            self._total_duration = total
            self.total_dur_label.setText(_format_duration(total))
            self._append_log(f"[info] 探测时长完成: {total:.3f}s")
            self._update_segment_preview()
        except Exception as exc:  # noqa: BLE001
            self._total_duration = None
            self.total_dur_label.setText("读取失败")
            self.seg_count_label.setText("--")
            self._append_log(f"[error] 读取视频信息失败: {exc}")
            QMessageBox.critical(self, "视频读取失败", f"无法读取视频信息:\n{exc}")
        finally:
            self._update_state()

    def _on_select_output(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择输出文件夹", "")
        if not path:
            return
        self.out_dir_edit.setText(path)
        self._append_log(f"[out] 输出目录: {path}")
        self._update_state()

    # ============================ 输入校验 / 预览 ============================
    def _parse_duration(self) -> Optional[int]:
        """解析时长输入, 返回 None 表示非法或非正数

        仅接受 >=1 的正整数秒 (小数、负数、字母均为非法)
        """
        text = self.duration_edit.text().strip()
        if not text:
            return None
        # 严格整数校验 (仅纯数字, 不允许小数点 / 负号 / 字母)
        if not re.fullmatch(r"\d+", text):
            return None
        try:
            value = int(text)
        except ValueError:
            return None
        if value <= 0:
            return None
        return value

    def _on_duration_changed(self, _text: str) -> None:
        self._update_segment_preview()
        self._update_state()

    def _update_segment_preview(self) -> None:
        n = self._parse_duration()
        if n is None:
            self.seg_count_label.setText("--")
            return
        if self._total_duration is None or self._total_duration <= 0:
            self.seg_count_label.setText("--")
            return
        if n >= self._total_duration:
            count = 1
            note = f"1 段 (N >= 总时长, 输出完整原视频)"
        else:
            count = math.ceil(self._total_duration / n)
            last_dur = self._total_duration - (count - 1) * n
            note = f"{count} 段 (末段 {last_dur:.3f}s)"
        self.seg_count_label.setText(note)

    def _is_input_valid(self) -> bool:
        return self._video_path is not None and self._parse_duration() is not None

    def _update_state(self) -> None:
        running = self._worker is not None and self._worker.isRunning()
        valid = self._is_input_valid()
        self.start_btn.setEnabled(valid and not running)
        self.cancel_btn.setEnabled(running)
        self.select_video_btn.setEnabled(not running)
        self.select_out_btn.setEnabled(not running)
        self.duration_edit.setEnabled(self._video_path is not None and not running)
        if not running:
            self.progress_bar.setFormat("就绪" if self.progress_bar.value() >= 100 else self.progress_bar.text())

    # ============================ 开始 / 取消 ============================
    def _resolve_output_dir(self) -> str:
        """确定输出目录, 未选择则用原视频同目录下的 video_split_out"""
        text = self.out_dir_edit.text().strip()
        if text and os.path.isdir(text):
            return text
        if not self._video_path:
            return os.getcwd()
        base = os.path.dirname(os.path.abspath(self._video_path))
        out = os.path.join(base, DEFAULT_OUT_DIR_NAME)
        os.makedirs(out, exist_ok=True)
        return out

    def _on_start(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        n = self._parse_duration()
        if n is None:
            self._append_log("[error] 切割单段时长非法: 必须为大于 0 的整数秒")
            QMessageBox.warning(self, "输入错误", "切割单段时长必须为大于 0 的整数秒。")
            return
        if not self._video_path or not os.path.isfile(self._video_path):
            self._append_log("[error] 视频文件无效")
            QMessageBox.warning(self, "文件无效", "请选择有效的视频文件。")
            return

        try:
            out_dir = self._resolve_output_dir()
        except OSError as exc:
            self._append_log(f"[error] 输出目录创建失败: {exc}")
            QMessageBox.critical(self, "输出目录错误", f"无法创建输出目录:\n{exc}")
            return

        self.out_dir_edit.setText(out_dir)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("0%")
        self.log_view.clear()
        self._update_state()

        self._worker = VideoWorker(self._video_path, out_dir, n, parent=self)
        self._worker.progress.connect(self._on_progress)
        self._worker.log.connect(self._append_log)
        self._worker.info_ready.connect(self._on_info_ready)
        self._worker.finished_split.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()
        self._update_state()

    def _on_cancel(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._append_log("[cancel] 正在终止后台任务...")
            self._worker.cancel()
            self.cancel_btn.setEnabled(False)

    # ============================ Worker 信号回调 ============================
    def _on_progress(self, percent: int) -> None:
        self.progress_bar.setValue(percent)
        self.progress_bar.setFormat(f"{percent}%")

    def _on_info_ready(self, total: float, count: int) -> None:
        self._total_duration = total
        self.total_dur_label.setText(_format_duration(total))
        self.seg_count_label.setText(f"{count} 段")

    def _on_finished(self, output_files: list) -> None:
        self.progress_bar.setValue(100)
        self.progress_bar.setFormat("完成 100%")
        self._append_log(f"[success] 切割完成, 共生成 {len(output_files)} 个文件")
        for f in output_files:
            self._append_log(f"[output] {f}")
        QMessageBox.information(
            self, "切割完成", f"切割完成, 共生成 {len(output_files)} 个片段。"
        )
        self._cleanup_worker()
        self._update_state()

    def _on_failed(self, message: str) -> None:
        self._append_log(f"[failed] {message}")
        if self.progress_bar.value() < 100:
            self.progress_bar.setFormat("失败")
        QMessageBox.critical(self, "任务失败", message)
        self._cleanup_worker()
        self._update_state()

    def _cleanup_worker(self) -> None:
        if self._worker is not None:
            try:
                # 无需显式断开，置空引用后 Qt 父子关系会自动清理信号连接
                pass
            except RuntimeError:
                pass
            self._worker = None

    # ============================ 日志 ============================
    def _append_log(self, message: str) -> None:
        self.log_view.appendPlainText(message)
        # 自动滚动到底部
        cursor = self.log_view.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.log_view.setTextCursor(cursor)

    # ============================ 窗口关闭安全终止 ============================
    def closeEvent(self, event) -> None:  # noqa: N802 - Qt 命名
        if self._worker is not None and self._worker.isRunning():
            reply = QMessageBox.question(
                self,
                "确认退出",
                "切割任务正在运行, 退出将终止任务。是否继续?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self._append_log("[exit] 终止后台任务并退出")
            self._worker.cancel()
            self._worker.wait(3000)  # 最多等待 3 秒
        event.accept()
