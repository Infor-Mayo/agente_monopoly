@echo off
title Monopoly Game - Instalador
color 0A

echo ===============================================
echo    MONOPOLY GAME - INSTALADOR AUTOMATICO
echo ===============================================
echo.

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

echo Instalando dependencias opcionales...
echo.

echo Instalando PyInstaller para crear ejecutable...
pip install pyinstaller

echo.
echo ===============================================
echo           INSTALACION COMPLETADA
echo ===============================================
echo.
echo Para jugar:
echo   1. Ejecuta: python main.py
echo   2. O crea un ejecutable con: python build_exe.py
echo.
echo Disfruta el juego!
echo.
pause
