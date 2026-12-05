@echo off
title Monopoly - MonipoliAgent
echo ============================================
echo     MONOPOLY - MonipoliAgent
echo     El juego de la fortuna y la IA
echo ============================================
echo.

cd /d "%~dp0"

if not exist "venv\" (
    echo Creando entorno virtual...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo Instalando dependencias...
    pip install -r requirements.txt
    pip install -r requirements-train.txt
) else (
    call venv\Scripts\activate.bat
)

echo Iniciando el juego...
python main.py

if errorlevel 1 (
    echo.
    echo Error al iniciar el juego. Revisa la instalacion con install.bat
    pause
)

pause
