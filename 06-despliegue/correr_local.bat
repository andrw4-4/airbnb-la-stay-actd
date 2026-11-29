@echo off
REM Corre la API y el tablero en este computador (sin Docker), para probar antes de desplegar.
REM API: http://localhost:8001/docs   Tablero: http://localhost:8050
REM Usa un entorno virtual en una ruta corta (%USERPROFILE%\lalastay-venv): TensorFlow tiene rutas
REM muy largas y el Python de Microsoft Store las instala en una carpeta que supera el limite de Windows.
cd /d "%~dp0"
set "VENV=%USERPROFILE%\lalastay-venv"
if not exist "%VENV%\Scripts\python.exe" (
  echo Creando entorno virtual en %VENV% ...
  python -m venv "%VENV%"
)
echo Instalando dependencias (la primera vez tarda unos minutos por TensorFlow)...
"%VENV%\Scripts\python.exe" -m pip install -q --upgrade pip
"%VENV%\Scripts\python.exe" -m pip install -q -r api\lalastay-api\requirements.txt -r dash\app\requirements.txt
if errorlevel 1 (echo Error instalando dependencias & pause & exit /b 1)
start "LA LA Stay - API" /D "%~dp0api\lalastay-api" cmd /k "%VENV%\Scripts\python.exe -m uvicorn app.main:app --port 8001"
start "LA LA Stay - Tablero" /D "%~dp0dash\app" cmd /k "%VENV%\Scripts\python.exe app.py"
echo Esperando a que arranquen la API y el tablero...
timeout /t 25 /nobreak >nul
start "" http://localhost:8050
