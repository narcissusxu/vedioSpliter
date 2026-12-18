"""视频等分切割工具 - 验收用例自测脚本

覆盖 PRD 第 6 节验收用例中可程序化验证的部分:
  - 用例1: 总时长 13s, N=5s -> 3 个文件 (5s, 5s, 3s)
  - 用例2: N 大于总时长 (8s, N=10) -> 1 个完整 8s 视频
  - 用例3: 主题切换 (UI 层面, 此脚本不验证)
  - 用例4: 输入校验 (UI 层面, 此脚本不验证)
  - 用例5: exe 双击运行 (打包后人工验证)

使用真实 ffmpeg 生成测试视频, 真实切割, 真实探测时长验证 (无 mock 数据).
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
import tempfile

# 将项目根目录加入 path (本文件位于 tests/ 子目录, 向上一级)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app.ffmpeg_utils import (  # noqa: E402
    get_ffmpeg_path,
    get_ffprobe_path,
    probe_duration,
    split_video,
)

CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def make_test_video(path: str, duration: float) -> None:
    """用 lavfi 生成指定时长的测试视频 (含音频)"""
    ffmpeg = get_ffmpeg_path()
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"color=c=blue:s=320x240:r=30:d={duration}",
        "-f", "lavfi", "-i", f"sine=frequency=440:duration={duration}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
    if proc.returncode != 0 or not os.path.isfile(path):
        raise RuntimeError(f"生成测试视频失败: {proc.stderr}")


def assert_close(actual: float, expected: float, tol: float, msg: str) -> None:
    if abs(actual - expected) > tol:
        raise AssertionError(f"{msg}: actual={actual:.3f}, expected={expected:.3f}, tol={tol}")


def run_case1(tmp: str) -> None:
    print("=" * 60)
    print("用例1: 总时长 13s, N=5s -> 3 段 (5s, 5s, 3s)")
    print("=" * 60)
    src = os.path.join(tmp, "src13.mp4")
    out_dir = os.path.join(tmp, "out_case1")
    os.makedirs(out_dir, exist_ok=True)

    make_test_video(src, 13.0)
    total = probe_duration(src)
    print(f"[probe] 源视频时长 {total:.3f}s")

    logs: list[str] = []
    result = split_video(
        video_path=src,
        output_dir=out_dir,
        segment_seconds=5.0,
        log=lambda m: (print(m), logs.append(m))[1],
        progress=lambda p: None,
        should_cancel=lambda: False,
    )

    assert result.segment_count == 3, f"期望 3 段, 实际 {result.segment_count}"
    assert len(result.output_files) == 3

    expected_durations = [5.0, 5.0, 3.0]
    for i, f in enumerate(result.output_files):
        d = probe_duration(f)
        name = os.path.basename(f)
        print(f"  [{i+1}] {name} 时长={d:.3f}s")
        assert_close(d, expected_durations[i], tol=0.25, msg=f"第{i+1}段时长")
    # 文件名规范
    for i, f in enumerate(result.output_files, start=1):
        assert f"src13_{i:03d}.mp4" in os.path.basename(f), f"文件名不符合规范: {f}"
    print("[PASS] 用例1 通过\n")


def run_case2(tmp: str) -> None:
    print("=" * 60)
    print("用例2: 总时长 8s, N=10s -> 1 段完整 8s")
    print("=" * 60)
    src = os.path.join(tmp, "src8.mp4")
    out_dir = os.path.join(tmp, "out_case2")
    os.makedirs(out_dir, exist_ok=True)

    make_test_video(src, 8.0)
    total = probe_duration(src)
    print(f"[probe] 源视频时长 {total:.3f}s")

    result = split_video(
        video_path=src,
        output_dir=out_dir,
        segment_seconds=10.0,
        log=lambda m: print(m),
        progress=lambda p: None,
        should_cancel=lambda: False,
    )

    assert result.segment_count == 1, f"期望 1 段, 实际 {result.segment_count}"
    assert len(result.output_files) == 1
    d = probe_duration(result.output_files[0])
    print(f"  [1] {os.path.basename(result.output_files[0])} 时长={d:.3f}s")
    assert_close(d, 8.0, tol=0.25, msg="唯一片段时长应接近源视频时长")
    assert "src8_001.mp4" in os.path.basename(result.output_files[0])
    print("[PASS] 用例2 通过\n")


def main() -> int:
    # 前置依赖检查
    if not get_ffmpeg_path():
        print("[FAIL] 未找到 ffmpeg"); return 1
    if not get_ffprobe_path():
        print("[FAIL] 未找到 ffprobe"); return 1

    tmp = tempfile.mkdtemp(prefix="videosplit_test_")
    print(f"[setup] 临时目录: {tmp}\n")
    try:
        run_case1(tmp)
        run_case2(tmp)
    except Exception as exc:
        print(f"[FAIL] {exc}")
        import traceback
        traceback.print_exc()
        return 1
    else:
        print("=" * 60)
        print("所有可程序化验收用例通过")
        print("=" * 60)
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
