@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   Git Branch Merger
echo ========================================
echo.

REM 获取当前分支
for /f "tokens=*" %%a in ('git branch --show-current') do set "current_branch=%%a"
echo Current branch: %current_branch%
echo.

echo Select branch to merge into %current_branch%:
echo   1. yangze-dev
echo   2. hanjing-dev
echo   3. yangfan-dev
echo   4. master
echo.
set /p "choice=Enter choice (1-4): "

if "!choice!"=="1" set "source_branch=yangze-dev"
if "!choice!"=="2" set "source_branch=hanjing-dev"
if "!choice!"=="3" set "source_branch=yangfan-dev"
if "!choice!"=="4" set "source_branch=master"

if "%source_branch%"=="" (
    echo.
    echo Invalid choice, operation cancelled.
    echo.
    pause
    exit /b 1
)

if "%source_branch%"=="%current_branch%" (
    echo.
    echo Cannot merge branch into itself!
    echo.
    pause
    exit /b 1
)

echo.
echo WARNING: This will merge "%source_branch%" into "%current_branch%"
echo.
set /p "confirm=Confirm merge? (y/n): "

if /i not "!confirm!"=="y" (
    echo.
    echo Operation cancelled.
    echo.
    pause
    exit /b 0
)

echo.
echo Merging %source_branch% into %current_branch%...
echo.

git pull gitee %current_branch%
git merge %source_branch%

if errorlevel 1 (
    echo.
    echo Merge conflict detected! Please resolve conflicts manually.
    echo After resolving, run: git add . ^&^& git commit
    echo.
) else (
    echo.
    echo Merge successful! You can now push with save.bat
    echo.
)

pause
