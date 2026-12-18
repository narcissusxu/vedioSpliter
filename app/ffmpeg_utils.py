"""ffmpeg / ffprobe 二进制定位与视频切割逻辑

本模块负责:
1. 在 PyInstaller 打包环境或开发环境中定位 ffmpeg / ffprobe 可执行文件
2. 探测视频总时长
3. 按 N 秒均匀切割视频 (末尾不足 N 秒保留实际时长, 不补齐也不丢弃)
   优先使用流拷贝 (-c copy), 失败则降级为重新编码
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from typing import Callable, List, Optional

# 进度回调: progress(percent: float 0~100)
ProgressCallback = Callable[[float], None]
# 日志回调: log(message: str)
LogCallback = Callable[[str], None]
# 取消检查: should_cancel() -> bool
CancelCheck = Callable[[], bool]


@dataclass
class SplitResult:
    """单次切割任务的结果"""

    output_files: List[str]
    segment_count: int
    total_duration: float


def _resource_path(relative: str) -> str:
    """兼容 PyInstaller 打包后 _MEIPASS 临时目录的资源路径"""
    if getattr(sys, "frozen", False):  # PyInstaller 打包后
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        return os.path.join(base, relative)
    # 开发环境: 相对当前文件向上一级
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), relative)


def get_ffmpeg_path() -> Optional[str]:
    """获取 ffmpeg 可执行文件路径 (打包内嵌优先, 系统次之)"""
    candidates = [
        _resource_path(os.path.join("ffmpeg", "ffmpeg.exe")),
        _resource_path(os.path.join("ffmpeg", "ffmpeg")),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return shutil.which("ffmpeg")


def get_ffprobe_path() -> Optional[str]:
    """获取 ffprobe 可执行文件路径 (打包内嵌优先, 系统次之)"""
    candidates = [
        _resource_path(os.path.join("ffmpeg", "ffprobe.exe")),
        _resource_path(os.path.join("ffmpeg", "ffprobe")),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return shutil.which("ffprobe")


def probe_duration(video_path: str, log: Optional[LogCallback] = None) -> float:
    """使用 ffprobe 获取视频总时长 (秒)

    Returns:
        视频时长 (浮点秒); 失败时抛出 RuntimeError
    """
    ffprobe = get_ffprobe_path()
    if not ffprobe:
        raise RuntimeError("未找到 ffprobe, 请确认程序完整 (内嵌 ffmpeg 缺失)")

    cmd = [
        ffprobe,
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        video_path,
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"ffprobe 启动失败: {exc}") from exc

    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"无法读取视频信息: {msg}")

    try:
        data = json.loads(proc.stdout)
        duration = float(data["format"]["duration"])
    except (json.JSONDecodeError, KeyError, ValueError) as exc:
        raise RuntimeError(f"解析视频时长失败: {exc}") from exc

    if duration <= 0:
        raise RuntimeError(f"视频时长异常: {duration}")

    if log:
        log(f"[probe] 视频总时长 {duration:.3f}s")
    return duration


def _plan_segments(total: float, n: float) -> List[tuple]:
    """根据总时长与单段时长规划切割区间

    规则 (严格遵循需求):
        第1片段: 0 ~ N
        第2片段: N ~ 2N
        ...
        最后一段: 若剩余 M < N, 截取 k*N 到末尾, 输出 M 秒真实片段
        若 N >= total: 输出唯一完整原视频片段
    """
    if n >= total:
        return [(0.0, total)]

    segments: List[tuple] = []
    start = 0.0
    index = 0
    while start < total - 1e-6:
        end = min(start + n, total)
        segments.append((start, end))
        index += 1
        start = end
    return segments


def _build_split_command(
    ffmpeg: str,
    video_path: str,
    start: float,
    duration: float,
    output_path: str,
    stream_copy: bool,
) -> List[str]:
    """构造 ffmpeg 切割命令

    使用输入端 -ss 快速跳转 (流拷贝模式下接近关键帧, 速度快)
    """
    if stream_copy:
        return [
            ffmpeg,
            "-hide_banner",
            "-loglevel", "error",
            "-ss", f"{start:.6f}",
            "-i", video_path,
            "-t", f"{duration:.6f}",
            "-c", "copy",
            "-avoid_negative_ts", "make_zero",
            "-y",
            output_path,
        ]
    # 降级: 重新编码 (libx264 + aac)
    return [
        ffmpeg,
        "-hide_banner",
        "-loglevel", "error",
        "-ss", f"{start:.6f}",
        "-i", video_path,
        "-t", f"{duration:.6f}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-avoid_negative_ts", "make_zero",
        "-y",
        output_path,
    ]


# 流拷贝时长容忍度 (秒): 超过此偏差视为关键帧未对齐, 触发重新编码
# 说明: -c copy 只能在关键帧边界切割, 帧级偏差属正常; 超过此值则内容/时长明显错误
DURATION_TOLERANCE = 0.5


def _run_split(
    ffmpeg: str,
    video_path: str,
    start: float,
    duration: float,
    out_path: str,
    stream_copy: bool,
) -> tuple:
    """运行 ffmpeg 切割命令

    Returns:
        (success: bool, error_message: str)
    """
    cmd = _build_split_command(ffmpeg, video_path, start, duration, out_path, stream_copy)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except OSError as exc:
        return False, f"ffmpeg 启动失败: {exc}"

    if proc.returncode != 0:
        return False, (proc.stderr or proc.stdout or "").strip()
    if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
        return False, "输出文件为空或不存在"
    return True, ""


def _probe_duration_quiet(path: str) -> Optional[float]:
    """静默探测时长, 失败返回 None (不抛异常)"""
    try:
        return probe_duration(path)
    except Exception:  # noqa: BLE001 - 探测用于校验, 失败不影响主流程
        return None


def _safe_remove(path: str) -> None:
    """安全删除文件 (忽略不存在与权限错误)"""
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


def split_video(
    video_path: str,
    output_dir: str,
    segment_seconds: float,
    log: LogCallback,
    progress: ProgressCallback,
    should_cancel: CancelCheck,
) -> SplitResult:
    """执行视频等分切割

    Args:
        video_path: 源视频路径
        output_dir: 输出目录
        segment_seconds: 单段时长 N (秒), 必须大于 0
        log: 日志回调
        progress: 进度回调 (0~100)
        should_cancel: 取消检查函数, 返回 True 则中止

    Returns:
        SplitResult, 包含输出文件列表

    Raises:
        RuntimeError: 视频无法读取 / ffmpeg 缺失 / 输出失败等
    """
    if segment_seconds <= 0:
        raise ValueError("单段时长必须大于 0")

    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("未找到 ffmpeg, 请确认程序完整 (内嵌 ffmpeg 缺失)")

    if not os.path.isfile(video_path):
        raise RuntimeError(f"视频文件不存在: {video_path}")

    if not os.path.isdir(output_dir):
        raise RuntimeError(f"输出目录不存在: {output_dir}")

    # 写权限校验
    if not os.access(output_dir, os.W_OK):
        raise RuntimeError(f"输出目录无写入权限: {output_dir}")

    total = probe_duration(video_path, log=log)

    segments = _plan_segments(total, segment_seconds)
    count = len(segments)

    if segment_seconds >= total:
        log(f"[plan] N={segment_seconds}s >= 总时长 {total:.3f}s, 将输出 1 个完整原视频片段")
    else:
        last_dur = segments[-1][1] - segments[-1][0]
        log(
            f"[plan] 总时长 {total:.3f}s, N={segment_seconds}s, "
            f"共 {count} 段, 末段实际 {last_dur:.3f}s"
        )

    stem = os.path.splitext(os.path.basename(video_path))[0]
    output_files: List[str] = []

    for i, (start, end) in enumerate(segments):
        if should_cancel():
            log("[cancel] 用户已取消任务, 终止后续切割")
            break

        duration = end - start
        out_name = f"{stem}_{i + 1:03d}.mp4"
        out_path = os.path.join(output_dir, out_name)

        log(f"[split] 第 {i + 1}/{count} 段: {start:.3f}s ~ {end:.3f}s (时长 {duration:.3f}s) -> {out_name}")

        # 优先流拷贝 (-c copy, 速度快, 但只能在关键帧边界切割)
        # 若 ffmpeg 报错 / 输出为空 / 时长偏离期望超过容忍度, 则降级重新编码 (帧级精确)
        ok, err = _run_split(ffmpeg, video_path, start, duration, out_path, stream_copy=True)
        need_reencode = False
        if not ok:
            log(f"[warn] 流拷贝失败, 降级重新编码: {err}")
            _safe_remove(out_path)
            need_reencode = True
        else:
            actual = _probe_duration_quiet(out_path)
            if actual is None:
                log("[warn] 流拷贝输出无法探测时长, 降级重新编码")
                _safe_remove(out_path)
                need_reencode = True
            elif abs(actual - duration) > DURATION_TOLERANCE:
                log(
                    f"[warn] 流拷贝时长偏离 (实际 {actual:.3f}s / 期望 {duration:.3f}s, "
                    f"关键帧未对齐), 降级重新编码"
                )
                _safe_remove(out_path)
                need_reencode = True

        if need_reencode:
            ok, err = _run_split(ffmpeg, video_path, start, duration, out_path, stream_copy=False)
            if not ok:
                raise RuntimeError(f"第 {i + 1} 段切割失败 (流拷贝与重编码均失败): {err}")
            actual = _probe_duration_quiet(out_path)
            if actual is not None and abs(actual - duration) > DURATION_TOLERANCE:
                log(f"[warn] 重编码后时长仍有偏差 (实际 {actual:.3f}s / 期望 {duration:.3f}s)")
            log(f"[info] 第 {i + 1} 段通过重新编码生成 (帧级精确)")

        output_files.append(out_path)
        percent = (i + 1) / count * 100.0
        progress(percent)
        log(f"[done] 第 {i + 1}/{count} 段完成")

    if not output_files:
        raise RuntimeError("没有任何片段被成功输出")

    log(f"[finish] 共生成 {len(output_files)} 个片段")
    return SplitResult(output_files=output_files, segment_count=len(output_files), total_duration=total)
