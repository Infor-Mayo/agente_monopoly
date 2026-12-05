@echo off
title Monopoly Game - Instalador
color 0A

echo ===============================================
echo    MONOPOLY GAME - INSTALADOR AUTOMATICO
echo ===============================================
echo.

cd /d "%~dp0"

echo Verificando Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no esta en el PATH
    echo Por favor instala Python desde https://python.org
    pause
    exit /b 1
)

echo Python encontrado correctamente!
echo.

if not exist "venv\" (
    echo Creando entorno virtual...
    python -m venv venv
)

echo Activando entorno virtual...
call venv\Scripts\activate.bat

echo Actualizando pip...
python -m pip install --upgrade pip

echo.
echo Instalando dependencias del juego y entrenamiento...
pip install -r requirements.txt
if errorlevel 1 goto :error
pip install -r requirements-train.txt
if errorlevel 1 goto :error
pip install -r requirements-dev.txt
if errorlevel 1 goto :error

echo.
echo ===============================================
echo           INSTALACION COMPLETADA
echo ===============================================
echo.
echo Para jugar:
echo   1. Ejecuta: Iniciar_Monopoly.bat
echo   2. O manualmente: venv\Scripts\python.exe main.py
echo.
echo Para entrenar:
echo   venv\Scripts\python.exe train_agents_visual.py --episodes 100
echo.
echo Para ejecutar las pruebas:
echo   venv\Scripts\python.exe -m pytest -q
echo.
pause
exit /b 0

:error
echo.
echo ERROR: fallo la instalacion de dependencias.
echo Revisa tu conexion y vuelve a ejecutar install.bat
pause
exit /b 1
