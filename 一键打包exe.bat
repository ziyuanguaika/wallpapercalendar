@echo off
chcp 65001 >nul
title 壁纸日历 - 打包工具

echo ================================================
echo   壁纸日历 一键打包为 exe
echo ================================================
echo.

:: 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    echo 下载地址：https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [OK] Python 已安装

:: 安装/升级依赖
echo.
echo [1/3] 正在安装依赖...
pip install PyQt6 pyinstaller --quiet --upgrade
if errorlevel 1 (
    echo [错误] 依赖安装失败，请检查网络连接
    pause
    exit /b 1
)
echo [OK] 依赖安装完成

:: 清理旧的构建文件
echo.
echo [2/3] 清理旧构建...
if exist "build" rmdir /s /q "build"
if exist "dist"  rmdir /s /q "dist"
echo [OK] 清理完成

:: 开始打包
echo.
echo [3/3] 正在打包（可能需要 1~3 分钟）...
pyinstaller 壁纸日历.spec
if errorlevel 1 (
    echo.
    echo [错误] 打包失败！请查看上方错误信息
    pause
    exit /b 1
)

:: 检查输出
if exist "dist\壁纸日历.exe" (
    echo.
    echo ================================================
    echo   打包成功！
    echo   文件位置：dist\壁纸日历.exe
    echo ================================================
    echo.
    explorer dist
) else (
    echo [错误] 未找到输出文件，打包可能失败
)

pause
