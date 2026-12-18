@echo off
REM ======================================================================
REM 视频等分切割工具 - PyInstaller 打包脚本
REM ----------------------------------------------------------------------
REM 用途: 将 Python 源码 + 内嵌 ffmpeg / ffprobe 打包为独立 Windows exe
REM 使用方法:
REM   1. 已安装 Python 3.10+ 与 PySide6
REM   2. (可选) 修改下方 FFMPEG_BIN 指向你本机的 ffmpeg/ffprobe 目录
REM   3. 在项目根目录执行: build.bat
REM   4. 产物位于 dist\quickSplit.exe
REM ----------------------------------------------------------------------
REM PyInstaller 关键参数说明:
REM   --noconsole        隐藏黑色控制台窗口 (GUI 独立窗口运行, 必需)
REM   --onefile          打包为单一 exe 文件, 便于分发
REM   --name             exe 文件名 (使用 ASCII 名以兼容终端编码)
REM   --add-binary       内嵌二进制; 格式为 "源路径;目标子目录"
REM                      此处把 ffmpeg.exe / ffprobe.exe 放进 ffmpeg\ 子目录,
REM                      程序运行时通过 sys._MEIPASS 自动定位, 用户无需安装 ffmpeg
REM   --windowed         等价于 --noconsole, 二选一即可
REM ======================================================================
setlocal

REM ---- 配置 ffmpeg / ffprobe 二进制路径 (按需修改) ----
set "FFMPEG_BIN=D:\software\ffmpeg-8.0.1-essentials_build\bin"

REM ---- 校验 ffmpeg / ffprobe 存在 ----
if not exist "%FFMPEG_BIN%\ffmpeg.exe" (
    echo [error] 未找到 ffmpeg.exe: %FFMPEG_BIN%\ffmpeg.exe
    echo [hint]   请修改脚本顶部 FFMPEG_BIN 指向你的 ffmpeg\bin 目录
    exit /b 1
)
if not exist "%FFMPEG_BIN%\ffprobe.exe" (
    echo [error] 未找到 ffprobe.exe: %FFMPEG_BIN%\ffprobe.exe
    exit /b 1
)

REM ---- 安装依赖 (如未安装) ----
python -m pip install --upgrade pip >nul 2>&1
python -m pip install "PySide6>=6.7.0" "pyinstaller>=6.0" >nul 2>&1

REM ---- 清理上次构建产物 ----
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist quickSplit.spec del /q quickSplit.spec

echo [build] 开始 PyInstaller 打包...

REM ---- 执行打包 ----
pyinstaller ^
    --noconsole ^
    --onefile ^
    --name "quickSplit" ^
    --add-binary "%FFMPEG_BIN%\ffmpeg.exe;ffmpeg" ^
    --add-binary "%FFMPEG_BIN%\ffprobe.exe;ffmpeg" ^
    main.py

if errorlevel 1 (
    echo.
    echo [error] 打包失败, 请查看上方日志
    exit /b 1
)

echo.
echo [success] 打包完成: dist\quickSplit.exe
echo [hint]     双击 dist\quickSplit.exe 即可运行, 无需 Python / ffmpeg 环境
endlocal
