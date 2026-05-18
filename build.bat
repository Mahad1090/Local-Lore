@echo off
REM Build script for MyAI - Portable Offline LLM Chat
REM Packages everything into a PyInstaller --onedir bundle

echo.
echo ========================================
echo MyAI Build Script
echo ========================================
echo.

REM Install dependencies
echo [1/3] Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo [2/3] Building with PyInstaller...
pyinstaller --onedir ^
    --noconsole ^
    --name MyAI ^
    --icon=NONE ^
    --add-data "static;static" ^
    launcher.py

if errorlevel 1 (
    echo ERROR: PyInstaller build failed
    pause
    exit /b 1
)

echo.
echo [3/3] Copying Ollama folder structure...
REM Ensure ollama directory exists in the bundle
if not exist "dist\MyAI\ollama" mkdir "dist\MyAI\ollama"
if exist "ollama" (
    xcopy "ollama\*" "dist\MyAI\ollama\" /Y /E /I
    echo    Ollama folder copied to dist\MyAI\ollama
) else (
    echo    WARNING: ollama/ folder not found in project root
    echo    You must place ollama.exe in dist\MyAI\ollama\ before running
)

echo.
echo ========================================
echo BUILD COMPLETE
echo ========================================
echo.
echo Next steps:
echo   1. Place ollama.exe and model weights in: dist\MyAI\ollama\
echo   2. Copy the entire dist\MyAI folder to a USB drive
echo   3. Run dist\MyAI\MyAI.exe to launch the app
echo.
echo NOTE: On first run, Ollama will download the model (llama3.1:8b).
echo       This may take several minutes depending on internet speed.
echo.
pause
