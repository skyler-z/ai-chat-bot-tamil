@echo off
cd /d "C:\FreeLLM-Work\my-ai-chatbot"
echo.
echo ==========================================
echo  FreeLLM AI Chatbot Backend Server
echo ==========================================
echo.
echo  Starting server...
echo  Press Ctrl+C to stop
echo.
echo.

:: Check if Python is available
python --version 2>nul
if %errorlevel% neq 0 (
    echo Error: Python is not found in PATH.
    echo Please install Python and ensure it's available.
    pause
    exit /b 1
)

:: Check if dependencies are installed
python -c "import fastapi" 2>nul
if %errorlevel% neq 0 (
    echo Installing required dependencies...
    pip install -r requirements.txt
)

:: Start the server
python backend.py

echo.
echo Server stopped.
pause