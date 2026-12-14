@echo off
setlocal
cd /d "%~dp0"
set "PATH=%LOCALAPPDATA%\Android\Sdk\platform-tools;%~dp0platform-tools;%PATH%"

where python >nul 2>&1
if errorlevel 1 (
    echo [FAIL] Python 3 was not found. Please install Python 3.
    pause
    exit /b 1
)

python installer.py %*
exit /b %errorlevel%
