@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   Git Rollback (Local)
echo ========================================
echo.

echo Recent commits:
echo.
git log --oneline -10 --pretty=format:"%%h - %%s (%%cd)" --date=format:"%%Y-%%m-%%d %%H:%%M"
echo.
echo.

echo Enter commit hash to rollback to:
set /p "commit_hash=Commit hash: "

if "%commit_hash%"=="" (
    echo.
    echo No commit hash entered, operation cancelled.
    echo.
    pause
    exit /b 1
)

git rev-parse %commit_hash% >nul 2>&1
if errorlevel 1 (
    echo.
    echo Invalid commit hash, please check and try again.
    echo.
    pause
    exit /b 1
)

echo.
echo WARNING: Rollback will discard all uncommitted changes!
echo.
set /p "confirm=Confirm rollback to %commit_hash%? (y/n): "

if /i not "%confirm%"=="y" (
    echo.
    echo Operation cancelled.
    echo.
    pause
    exit /b 0
)

echo.
echo Rolling back to %commit_hash%...
echo.

git reset --hard %commit_hash%

if errorlevel 1 (
    echo.
    echo Rollback failed, please check error message.
    echo.
) else (
    echo.
    echo Local rollback successful!
    echo.
    git log --oneline -1
    echo.
)

pause
