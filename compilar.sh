#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

# Resolver el binario real de libngspice (siguiendo symlinks), en orden de preferencia
LIB_NGSPICE=""
for cand in /usr/lib/x86_64-linux-gnu/libngspice.so /usr/lib/libngspice.so /usr/local/lib/libngspice.so; do
  if [ -e "$cand" ]; then LIB_NGSPICE="$(readlink -f "$cand")"; break; fi
done
if [ -z "$LIB_NGSPICE" ]; then
  LIB_NGSPICE="$(find /usr/lib /usr/local/lib -name 'libngspice.so.*' -type f 2>/dev/null | head -n 1)"
fi
echo "[build] libngspice a empaquetar: ${LIB_NGSPICE:-<no encontrada, se usará la del sistema en runtime>}"

python3 -m PyInstaller --noconfirm --onefile --windowed --name "QucsSim_Qt" \
  --add-data "motor_qt.py:." --add-data "guia_textos.py:." --add-data "esquema_animado.py:." --add-data "fondo_paleta.bmp:." \
  ${LIB_NGSPICE:+--add-binary "$LIB_NGSPICE:."} --collect-data "PySpice" \
  --hidden-import "PySpice.Spice.NgSpice.Shared" --hidden-import "matplotlib.backends.backend_qt5agg" \
  app_qt.py
rm -rf build *.spec
echo "[build] Listo: dist/QucsSim_Qt"
