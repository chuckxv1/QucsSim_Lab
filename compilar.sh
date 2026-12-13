#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR" || exit 1
LIB_NGSPICE=$(find /usr/lib /usr/local/lib -name "libngspice.so*" 2>/dev/null | head -n 1)
python3 -m PyInstaller --noconfirm --onedir --windowed --name "QucsSim_Qt" \
  --add-data "motor_qt.py:." --add-data "guia_textos.py:." --add-data "esquema_animado.py:." --add-data "fondo_paleta.bmp:." \
  ${LIB_NGSPICE:+--add-binary "$LIB_NGSPICE:."} --collect-data "PySpice" \
  --hidden-import "PySpice.Spice.NgSpice.Shared" --hidden-import "matplotlib.backends.backend_qt5agg" \
  app_qt.py
rm -rf build *.spec
