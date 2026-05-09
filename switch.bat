@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   Git Branch Switcher
echo ========================================
echo.

REM 获取当前分支
for /f "tokens=*" %%a in ('git branch --show-current') do set "current_branch=%%a"
echo Current branch: %current_branch%
echo.

echo Available branches:
echo.
git branch -l
echo.

if "%~1"=="" (
    echo Select branch to switch to:
    echo   1. yangze-dev
    echo   2. hanjing-dev
    echo   3. yangfan-dev
    echo   4. master
    echo.
    set /p "choice=Enter choice (1-4): "

    if "!choice!"=="1" set "target_branch=yangze-dev"
    if "!choice!"=="2" set "target_branch=hanjing-dev"
    if "!choice!"=="3" set "target_branch=yangfan-dev"
    if "!choice!"=="4" set "target_branch=master"
) else (
    set "target_branch=%~1"
)

if "%target_branch%"=="" (
    echo.
    echo Invalid choice, operation cancelled.
    echo.
    pause
    exit /b 1
)

if "%target_branch%"=="%current_branch%" (
    echo.
    echo Already on branch %target_branch%.
    echo.
    pause
    exit /b 0
)

echo.
echo Switching to %target_branch%...
echo.

REM 检查是否有未提交的更改
git diff --quiet
if errorlevel 1 (
    echo WARNING: You have uncommitted changes!
    echo Please commit or stash them before switching branches.
    echo.
    pause
    exit /b 1
)

git checkout %target_branch%

if errorlevel 1 (
    echo.
    echo Failed to switch branch, please check error message.
    echo.
) else (
    echo.
    echo Successfully switched to %target_branch%!
    echo.
)

pause
