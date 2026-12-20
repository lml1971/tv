@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ============================================
echo   茂哥盲猜 - 直播源盲猜扫描器 打包脚本
echo ============================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 未找到 python，请先安装 Python 3.9+ 并勾选 "Add to PATH"
    pause
    exit /b 1
)

echo [1/3] 安装打包与 OCR 依赖 ...
python -m pip install --upgrade pip >nul
python -m pip install --upgrade -r requirements.txt
if errorlevel 1 (
    echo [错误] 依赖安装失败，请检查网络或改用国内镜像：
    echo        python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
    pause
    exit /b 1
)

echo.
echo [2/3] 清理旧产物 ...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo.
echo [3/3] 开始打包（首次约需 1-3 分钟）...
python -m PyInstaller --noconfirm --clean live_source_scanner.spec
if errorlevel 1 (
    echo [错误] 打包失败，请把上方日志发出来排查
    pause
    exit /b 1
)

echo.
echo ============================================
echo   完成：dist\MaogeGuess.exe
echo ============================================
pause
