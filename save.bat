@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   Git Quick Save (Team Branch)
echo ========================================
echo.

REM 获取当前分支名称
for /f "tokens=*" %%a in ('git branch --show-current') do set "current_branch=%%a"
echo Current branch: %current_branch%
echo.

set "message=%~1"
if "%message%"=="" (
    set /p "message=Enter commit message: "
)

if "%message%"=="" (
    for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c%%a%%b)
    for /f "tokens=1-2 delims=/: " %%a in ('time /t') do (set mytime=%%a%%b)
    set "message=Update: %mydate% %mytime%"
)

echo.
echo Saving changes...
echo.

git add -A
git diff --cached --quiet
if errorlevel 1 (
    git commit -m "%message%"
    echo.
    echo Commit successful!
    echo.
    git log --oneline -1
    echo.
    echo Pushing to Gitee [%current_branch%]...
    git -c http.proxy= push -u gitee %current_branch%
    if errorlevel 1 (
        echo.
        echo Push failed. Please check:
        echo   1. Network connection
        echo   2. Gitee remote is configured
        echo   3. Remote repository exists
        echo   4. Branch name is correct
        echo.
    ) else (
        echo.
        echo Successfully pushed to Gitee [%current_branch%]!
        echo.
    )
) else (
    echo No changes to save.
    echo.
)

pause
