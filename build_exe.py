#!/usr/bin/env python3
"""
Script para crear un ejecutable de Windows del juego Monopoly
Requiere PyInstaller: pip install pyinstaller
"""

import os
import subprocess
import sys

def build_executable():
    """Crea un ejecutable de Windows para el juego Monopoly"""
    
    print("🎲 Construyendo ejecutable del Monopoly Game...")
    print("=" * 50)
    
    # Verificar si PyInstaller está instalado
    try:
        import PyInstaller
        print("✅ PyInstaller encontrado")
    except ImportError:
        print("❌ PyInstaller no encontrado. Instalando...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("✅ PyInstaller instalado correctamente")
    
    # Comando para crear el ejecutable
    cmd = [
        "pyinstaller",
        "--onefile",                    # Crear un solo archivo ejecutable
        "--windowed",                   # Sin ventana de consola
        "--name=MonopolyGame",          # Nombre del ejecutable
        "--icon=monopoly_icon.ico",     # Icono (opcional)
        "--add-data=game_data.py;.",    # Incluir archivos de datos
        "--distpath=dist",              # Directorio de salida
        "--workpath=build",             # Directorio de trabajo
        "--specpath=.",                 # Directorio del archivo .spec
        "main.py"                       # Archivo principal
    ]
    
    # Comando alternativo sin icono si no existe
    cmd_no_icon = [
        "pyinstaller",
        "--onefile",
        "--windowed",
        "--name=MonopolyGame",
        "--add-data=game_data.py;.",
        "--distpath=dist",
        "--workpath=build",
        "--specpath=.",
        "main.py"
    ]
    
    try:
        # Intentar con icono primero
        if os.path.exists("monopoly_icon.ico"):
            print("🎨 Usando icono personalizado...")
            subprocess.run(cmd, check=True)
        else:
            print("📁 Creando ejecutable sin icono...")
            subprocess.run(cmd_no_icon, check=True)
        
        print("\n✅ ¡Ejecutable creado exitosamente!")
        print(f"📍 Ubicación: {os.path.abspath('dist/MonopolyGame.exe')}")
        print("\n🎮 Para ejecutar el juego:")
        print("   1. Ve a la carpeta 'dist'")
        print("   2. Ejecuta 'MonopolyGame.exe'")
        print("   3. ¡Disfruta jugando Monopoly!")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error al crear el ejecutable: {e}")
        print("\n💡 Soluciones posibles:")
        print("   1. Instala PyInstaller: pip install pyinstaller")
        print("   2. Verifica que todos los archivos estén presentes")
        print("   3. Ejecuta desde el directorio del proyecto")
    
    except Exception as e:
        print(f"❌ Error inesperado: {e}")

def create_batch_file():
    """Crea un archivo batch para facilitar la construcción"""
    batch_content = """@echo off
echo Construyendo Monopoly Game...
python build_exe.py
pause
"""
    
    with open("build_monopoly.bat", "w") as f:
        f.write(batch_content)
    
    print("📝 Archivo batch creado: build_monopoly.bat")
    print("   Puedes ejecutarlo para construir el ejecutable fácilmente")

if __name__ == "__main__":
    print("🎲 Monopoly Game - Constructor de Ejecutable")
    print("=" * 50)
    
    # Verificar que estamos en el directorio correcto
    required_files = ["main.py", "game_gui.py", "monopoly_game.py", "game_data.py"]
    missing_files = [f for f in required_files if not os.path.exists(f)]
    
    if missing_files:
        print("❌ Archivos faltantes:")
        for file in missing_files:
            print(f"   - {file}")
        print("\n💡 Asegúrate de ejecutar este script desde el directorio del proyecto")
        input("Presiona Enter para salir...")
        sys.exit(1)
    
    print("✅ Todos los archivos necesarios encontrados")
    
    # Crear archivo batch
    create_batch_file()
    
    # Construir ejecutable
    build_executable()
    
    print("\n🎉 ¡Proceso completado!")
    input("Presiona Enter para salir...")
