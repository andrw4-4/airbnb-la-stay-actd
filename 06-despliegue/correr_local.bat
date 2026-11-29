@echo off
REM Corre la API y el tablero en este computador (sin Docker), para probar antes de desplegar.
REM API: http://localhost:8001/docs   Tablero: http://localhost:8050
start "LA LA Stay - API" /D "%~dp0api\lalastay-api" cmd /k "python -m pip install -q fastapi uvicorn pydantic-settings loguru && python -m uvicorn app.main:app --port 8001"
start "LA LA Stay - Tablero" /D "%~dp0dash\app" cmd /k "python -m pip install -q dash~=3.3 plotly~=6.0 requests loguru && python app.py"
echo Esperando a que arranquen la API y el tablero...
timeout /t 30 /nobreak >nul
start "" http://localhost:8050
