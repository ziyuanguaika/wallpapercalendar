@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   Git History Viewer
echo ========================================
echo.

set "mode=%~1"
if "%mode%"=="" set "mode=simple"

if "%mode%"=="detail" (
    echo Detailed history:
    echo.
    git log --pretty=format:"%%h - %%an, %%ar : %%s" --stat -20
) else if "%mode%"=="graph" (
    echo Branch graph:
    echo.
    git log --graph --oneline --all --decorate -20
) else (
    echo Commit history:
    echo.
    git log --oneline --pretty=format:"%%h - %%s (%%cd)" --date=format:"%%Y-%%m-%%d %%H:%%M" -20
)

echo.
echo Tips:
echo   history         - Simple list (default)
echo   history detail  - Detailed information
echo   history graph   - Branch graph
echo.
pause
