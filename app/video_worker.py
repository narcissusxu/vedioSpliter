"""视频切割后台任务 (QThread)

子线程执行 ffmpeg 切割逻辑, 主线程只负责 UI 渲染与进度展示
"""

from __future__ import annotations

import threading
from typing import List

from PySide6.QtCore import QThread, Signal

from .ffmpeg_utils import SplitResult, split_video


class VideoWorker(QThread):
    """视频切割后台任务

    Signals:
        progress(int): 进度 0~100
        log(str): 日志消息
        info_ready(float total, int count): 探测完成后, 通知主线程展示总时长与片段数
        finished_split(list[str]): 切割完成, 返回输出文件路径列表
        failed(str): 任务失败, 携带错误信息
    """

    progress = Signal(int)
    log = Signal(str)
    info_ready = Signal(float, int)
    finished_split = Signal(list)
    failed = Signal(str)

    def __init__(self, video_path: str, output_dir: str, segment_seconds: float, parent=None) -> None:
        super().__init__(parent)
        self._video_path = video_path
        self._output_dir = output_dir
        self._segment_seconds = segment_seconds
        self._cancel = threading.Event()
        self._result: SplitResult | None = None

    def cancel(self) -> None:
        """请求取消任务 (由主线程调用)"""
        self._cancel.set()

    def is_cancelled(self) -> bool:
        return self._cancel.is_set()

    def run(self) -> None:  # noqa: C901 - 主流程, 集中处理异常
        try:
            self.log.emit("[start] 开始切割任务")
            self.log.emit(f"[input] 视频: {self._video_path}")
            self.log.emit(f"[input] 输出目录: {self._output_dir}")
            self.log.emit(f"[input] 单段时长: {self._segment_seconds}s")

            # 先探测时长以预览片段数 (与 split_video 内部重复探测一次, 换取 UI 即时反馈)
            try:
                from .ffmpeg_utils import probe_duration

                total = probe_duration(self._video_path)
                if self._segment_seconds >= total:
                    count = 1
                else:
                    import math

                    count = math.ceil(total / self._segment_seconds)
                self.info_ready.emit(total, count)
            except Exception as exc:  # noqa: BLE001 - 探测预览失败不阻塞, 后续 split 会再次报错
                self.log.emit(f"[warn] 预览探测失败: {exc}")

            result = split_video(
                video_path=self._video_path,
                output_dir=self._output_dir,
                segment_seconds=self._segment_seconds,
                log=lambda msg: self.log.emit(msg),
                progress=lambda p: self.progress.emit(int(p)),
                should_cancel=self.is_cancelled,
            )
            self._result = result

            if self.is_cancelled():
                self.log.emit("[cancel] 任务已取消, 已生成片段保留")
                self.failed.emit("任务已被用户取消")
                return

            self.progress.emit(100)
            self.finished_split.emit(result.output_files)
        except Exception as exc:  # noqa: BLE001
            self.log.emit(f"[error] {exc}")
            self.failed.emit(str(exc))

    @property
    def result(self) -> SplitResult | None:
        return self._result
