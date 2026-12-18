# 视频等分切割工具 (quickSplit)

一个基于 PySide6 的桌面 GUI 工具，用于将视频文件按指定时长（秒）**均匀切割**为若干段。

内置 FFmpeg 二进制，打包后的 exe 可独立运行，目标机器无需安装 Python 或 FFmpeg。

## ✨ 功能

- 🔢 按 **N 秒** 均匀切割视频（末尾不足 N 秒的片段保持原样，不补齐也不丢弃）
- ⚡ 默认使用 **流拷贝**（`-c copy`）快速切割，无重编码损失；失败时自动降级为重编码
- 📁 支持 MP4 / MOV / AVI / MKV / FLV / WMV / WebM / TS / 3GP 等常见格式
- 🎨 干净的 Qt 6 深色主题界面，高 DPI 自适应
- 📊 实时进度条 + 日志输出，支持中途**取消**
- 🧩 自动内嵌 ffmpeg / ffprobe，用户零依赖

## 📁 目录结构

```
pro13videoSplit/
├── main.py                  # 程序入口
├── requirements.txt         # 运行依赖
├── build.bat                # 一键打包脚本 (Windows)
├── quickSplit.spec          # PyInstaller 生成的 spec 文件
├── app/
│   ├── __init__.py
│   ├── main_window.py       # 主窗口 UI 与交互
│   ├── video_worker.py      # 后台切割线程 (QThread)
│   ├── ffmpeg_utils.py      # FFmpeg 定位与切割逻辑
│   └── theme.py             # 深色主题
└── tests/
    └── test_acceptance.py
```

## 🔧 环境依赖

| 组件 | 最低版本 | 说明 |
|------|----------|------|
| Python | **3.10** | 仅开发运行时需要；打包后的 exe 不依赖 |
| PySide6 | **6.7.0** | Qt 6 Python 绑定（GUI 框架） |
| FFmpeg | — | 运行时依赖，打包时由 `build.bat` 自动内嵌 |
| PyInstaller | **6.0** | 仅打包时需要，已在 `build.bat` 中自动安装 |

## 🚀 运行（开发模式）

```bash
# 1. 创建虚拟环境（可选）
python -m venv .venv
.venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 确保系统 PATH 中有 ffmpeg / ffprobe（或自行安装）
ffmpeg -version

# 4. 启动程序
python main.py
```

> 开发模式下，`app/ffmpeg_utils.py` 会先尝试内嵌路径，找不到再回退到 `shutil.which("ffmpeg")`，所以只要系统能找到 ffmpeg 即可。

## 📦 打包（Windows）

项目提供了一键打包脚本 `build.bat`，核心流程：

1. 校验本机 ffmpeg / ffprobe 路径
2. 自动安装 PySide6 和 PyInstaller
3. 使用 PyInstaller 打包为**单一 exe**，内嵌 ffmpeg.exe / ffprobe.exe
4. 产物输出到 `dist/quickSplit.exe`

### 使用步骤

```bat
:: 1. 修改 build.bat 第 24 行的 FFMPEG_BIN，指向本机 ffmpeg 的 bin 目录
::    set "FFMPEG_BIN=D:\software\ffmpeg-8.0.1-essentials_build\bin"

:: 2. 执行打包
build.bat

:: 3. 双击 dist\quickSplit.exe 即可运行，无需任何额外环境
```

### PyInstaller 关键参数

| 参数 | 说明 |
|------|------|
| `--onefile` | 打包为单一 exe，便于分发 |
| `--noconsole` | 隐藏控制台窗口（GUI 程序必需） |
| `--name quickSplit` | 输出 exe 文件名（ASCII，避免终端编码问题） |
| `--add-binary "ffmpeg.exe;ffmpeg"` | 把 ffmpeg / ffprobe 放进 `ffmpeg\` 子目录，运行时通过 `sys._MEIPASS` 定位 |

## 📝 使用说明

1. 点击 **"选择视频"** 选择源文件
2. 输入每段时长（秒），例如 `5` 表示每 5 秒切一段
3. 选择输出目录（默认在源文件旁新建 `video_split_out/`）
4. 点击 **"开始切割"**，等待进度条走完或中途取消
5. 输出文件按原视频文件名 + 序号命名，例如 `demo_001.mp4`、`demo_002.mp4`

## 🛠 技术实现要点

- **后台线程**：切割任务放在 `QThread`（`VideoWorker`）中执行，避免阻塞 UI；通过信号槽回传进度和日志
- **路径兼容**：`ffmpeg_utils._resource_path()` 同时兼容 PyInstaller `_MEIPASS` 和开发环境相对路径
- **切割策略**：先尝试 `-c copy` 快速流拷贝；若关键帧不对或容器不支持，自动降级为 `-c:v libx264 -c:a aac` 重编码
- **进度计算**：通过 `ffprobe` 获取总时长，每完成一段计算百分比回调更新进度条

## 📄 License

仅供个人学习与工具用途。
