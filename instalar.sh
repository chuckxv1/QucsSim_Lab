#!/bin/bash
echo "=== Comprobando compatibilidad para Qucs-S Live Lab Qt ==="
command -v python3 >/dev/null || { echo "[ERROR] Python 3 no encontrado."; exit 1; }
if command -v apt >/dev/null; then
    sudo apt update && sudo apt install -y libngspice0-dev python3-pyqt5 python3-matplotlib python3-numpy python3-pip
elif command -v dnf >/dev/null; then
    sudo dnf install -y ngspice-devel python3-qt5 python3-matplotlib python3-numpy python3-pip
elif command -v pacman >/dev/null; then
    sudo pacman -S --needed ngspice python-pyqt5 python-matplotlib python-numpy python-pip
fi
pip3 install --user PySpice pyinstaller
ldconfig -p 2>/dev/null | grep -q libngspice || find /usr/lib* /lib* -name "libngspice.so*" 2>/dev/null | grep -q . && echo "[OK] libngspice detectada." || echo "[AVISO] Verifica la ruta de libngspice.so"
echo "Listo. Ejecuta: python3 app_qt.py  o compila con: ./compilar.sh"
