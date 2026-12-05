#!/usr/bin/env python3
"""Crea un ejecutable de Windows del juego con PyInstaller.

Uso:
    python build_exe.py                # Juego base (sin PyTorch, más ligero)
    python build_exe.py --with-torch   # Incluye agentes RL (build grande)
    python build_exe.py --onedir       # Carpeta dist/MonipoliAgent/ en vez de .exe

Los modelos se leen de la carpeta ``agents/`` junto al ejecutable. Copia allí
los checkpoints ``.pth`` que quieras usar.
"""

import argparse
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
APP_NAME = "MonipoliAgent"

REQUIRED_PATHS = [
    ROOT / "main.py",
    ROOT / "game" / "__init__.py",
    ROOT / "game" / "gui.py",
    ROOT / "models" / "__init__.py",
]


def check_project():
    missing = [path for path in REQUIRED_PATHS if not path.exists()]
    if missing:
        print("ERROR: faltan archivos del proyecto:")
        for path in missing:
            print(f"  - {path.relative_to(ROOT)}")
        return False
    return True


def ensure_pyinstaller():
    try:
        import PyInstaller
        print(f"PyInstaller {PyInstaller.__version__} disponible.")
        return True
    except ImportError:
        print("PyInstaller no está instalado. Instalando...")
        result = subprocess.call(
            [sys.executable, "-m", "pip", "install", "pyinstaller"])
        if result != 0:
            print("ERROR: no se pudo instalar PyInstaller.")
            return False
        return True


def build(with_torch=False, onedir=False):
    command = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name", APP_NAME,
        "--collect-all", "customtkinter",
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
    ]
    command.append("--onedir" if onedir else "--onefile")

    icon = ROOT / "monopoly_icon.ico"
    if icon.exists():
        command += ["--icon", str(icon)]

    if not with_torch:
        # El juego funciona sin PyTorch: los imports de agentes son opcionales.
        for module in ("torch", "torchvision", "torchaudio"):
            command += ["--exclude-module", module]
        print("Build sin PyTorch: el juego humano funciona, los agentes RL no.")
    else:
        print("Build con PyTorch: incluye agentes RL (puede tardar y pesar mucho).")

    command.append(str(ROOT / "main.py"))
    print("\nEjecutando PyInstaller...")
    subprocess.run(command, check=True, cwd=ROOT)


def prepare_agents_folder():
    agents_dir = ROOT / "dist" / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    readme = agents_dir / "LEEME.txt"
    readme.write_text(
        "Coloca aquí los checkpoints .pth compatibles (Agente_Color_epN_...).\n"
        "El juego carga automáticamente el mejor modelo de cada color.\n",
        encoding="utf-8",
    )
    print(f"Carpeta de modelos preparada: {agents_dir}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-torch", action="store_true",
                        help="Incluye PyTorch y los agentes RL en el ejecutable.")
    parser.add_argument("--onedir", action="store_true",
                        help="Genera una carpeta en vez de un único .exe.")
    args = parser.parse_args()

    print("Monopoly Game - Constructor de ejecutable")
    print("=" * 50)
    if not check_project() or not ensure_pyinstaller():
        return 1

    try:
        build(with_torch=args.with_torch, onedir=args.onedir)
    except subprocess.CalledProcessError as error:
        print(f"\nERROR al crear el ejecutable: {error}")
        print("Revisa la salida de PyInstaller anterior.")
        return 1
    except KeyboardInterrupt:
        print("\nBuild cancelado.")
        return 1

    prepare_agents_folder()
    target = (ROOT / "dist" / APP_NAME if args.onedir
              else ROOT / "dist" / f"{APP_NAME}.exe")
    print("\nEjecutable creado correctamente:")
    print(f"  {target}")
    print("\nPara usar agentes RL, copia los .pth a dist/agents/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
