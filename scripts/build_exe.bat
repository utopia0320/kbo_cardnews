@echo off
setlocal
cd /d "%~dp0.."

set "PYTHON_EXE=.venv\Scripts\python.exe"
set "APP_NAME=KBO-CardNews"
set "DIST_DIR=dist\%APP_NAME%"

if not exist "%PYTHON_EXE%" (
    echo [1/5] Python virtual environment creation...
    python -m venv .venv
    if errorlevel 1 goto :error
)

echo [2/5] Installing build dependencies...
"%PYTHON_EXE%" -m pip install --upgrade pip
"%PYTHON_EXE%" -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error

echo [3/5] Building Windows application...
"%PYTHON_EXE%" -m PyInstaller --noconfirm --clean --windowed --name "%APP_NAME%" --paths "src" app.py
if errorlevel 1 goto :error

echo [4/5] Copying editable assets and settings...
robocopy "assets" "%DIST_DIR%\assets" /E /NFL /NDL /NJH /NJS /NP
if errorlevel 8 goto :error
copy /Y "config.yaml" "%DIST_DIR%\config.yaml" >nul
copy /Y "scripts\run_daily_exe.bat" "%DIST_DIR%\run_daily.bat" >nul
if errorlevel 1 goto :error

echo [5/5] Creating distribution ZIP...
if exist "dist\%APP_NAME%.zip" del /Q "dist\%APP_NAME%.zip"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path '%DIST_DIR%' -DestinationPath 'dist\%APP_NAME%.zip' -Force"
if errorlevel 1 goto :error

echo.
echo Completed: dist\%APP_NAME%.zip
echo Unzip it and run %APP_NAME%\%APP_NAME%.exe
exit /b 0

:error
echo.
echo Build failed. Check the error messages above.
exit /b 1
