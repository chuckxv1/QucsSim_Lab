"""
Módulo de simulación SPICE en tiempo real (motor_qt.py).

Se encarga de adaptar el netlist (.cir) generado por Qucs-S para soportar
múltiples parámetros variables simultáneos y ejecutar Ngspice en un proceso
paralelo independiente sin bloquear la interfaz gráfica.
"""

import glob
import logging
import os
import re
import sys
import numpy as np


def _find_libngspice():
    """Busca libngspice en el bundle de PyInstaller, el sistema o rutas estándar.

    Orden: variable NGSPICE_LIB -> junto al ejecutable/_MEIPASS -> rutas de sistema.
    Devuelve la ruta absoluta o 'libngspice.so' (fallback al cargador del sistema).
    """
    env = os.environ.get("NGSPICE_LIB")
    if env and os.path.exists(env):
        return env
    bases = []
    if getattr(sys, "frozen", False):
        bases.append(getattr(sys, "_MEIPASS", os.path.dirname(sys.executable)))
        bases.append(os.path.dirname(os.path.abspath(sys.executable)))
    bases.append(os.path.dirname(os.path.abspath(__file__)))
    for base in bases:
        for pat in ("libngspice.so*", "libngspice*.so*"):
            for hit in sorted(glob.glob(os.path.join(base, pat))):
                if os.path.isfile(hit):
                    return hit
    for prefix in ("/usr/lib/x86_64-linux-gnu", "/usr/lib", "/usr/local/lib", "/lib/x86_64-linux-gnu"):
        for pat in ("libngspice.so*", "libngspice.so"):
            hits = sorted(glob.glob(os.path.join(prefix, pat)))
            for hit in hits:
                if os.path.isfile(hit):
                    return hit
    return "libngspice.so"


# Fija la ruta de la librería compartida antes de que PySpice la cargue.
_LIBNGSPICE = _find_libngspice()
try:
    from PySpice.Spice.NgSpice import Shared as _NgShared
    _NgShared.NgSpiceShared.LIBRARY_PATH = _LIBNGSPICE
    _NgShared.NgSpiceShared.LIBRARY_PATH_OPTION = ""
except Exception:
    pass
from PySpice.Spice.NgSpice.Shared import NgSpiceShared

# Silencia avisos informativos internos de PySpice sobre versiones recientes de Ngspice
logging.getLogger('PySpice').setLevel(logging.ERROR)


def compilar_netlist_multi(ruta_cir, canales):
    """
    Lee un archivo .cir de Qucs-S y genera un netlist SPICE compatible con Ngspice
    inyectando parámetros dinámicos (.param p_0, p_1, ...) para cada canal activo.

    Parámetros:
        ruta_cir (str): Ruta al archivo netlist (.cir / .CIR).
        canales (list[dict]): Lista de canales con claves 'modo', 'elem' y 'val'.

    Retorna:
        str: Código SPICE completo listo para cargar en NgspiceShared.
    """
    with open(ruta_cir, "r", errors="ignore") as f:
        lineas = f.readlines()

    # Cabecera con opciones numéricas optimizadas para convergencia rápida en tiempo real
    out = [
        "* QucsSim_Lab Qt Multi-Canal\n",
        ".options method=gear reltol=0.015 trtol=5 abstol=1e-7 vntol=1e-3 gmin=1e-8 cshunt=1e-11 rshunt=1e6 itl4=150\n"
    ]

    # Declaración inicial de los parámetros dinámicos de cada canal variable
    for idx, ch in enumerate(canales):
        out.append(f".param p_{idx} = {ch['val']}\n")

    en_ctrl = False
    for l in lineas:
        s = l.strip()
        # Omitir líneas vacías, comentarios y comandos de reinicio sueltos
        if not s or s.startswith("*") or s.lower() == "reset":
            continue
        # Ignorar bloques de control interactivo propios de Qucs-S (.control ... .endc)
        if s.lower().startswith(".control"):
            en_ctrl = True
            continue
        if s.lower().startswith(".endc"):
            en_ctrl = False
            continue
        if en_ctrl:
            continue

        # Compatibilidad de modelos MOSFET de potencia (VDMOS) con Ngspice 36+
        s = s.replace(".MODEL M_IRF540N NMOS(", ".MODEL M_IRF540N VDMOS(").replace("Ron=20 Roff=10Meg", "Ron=40 Roff=1Meg")

        # Modelo electromecánico de inercia y tacómetro para subcircuitos de ventilador
        if s.startswith("L_coil "):
            out.extend([
                s + "\n",
                "B_inertia 2 n_spd I = { V(1,2) }\n",
                "R_inertia n_spd 2 1\n",
                "C_inertia n_spd 2 5m\n",
                "B_phase 2 n_phs I = { 850.0 * max(0, V(n_spd,2)) / 12.0 }\n",
                "C_phase n_phs 2 1\n"
            ])
            continue
        elif s.startswith("B_bemf "):
            s = "B_bemf n2 2 V = { 0.55 * V(n_spd,2) }"
        elif s.startswith("B_tach "):
            s = "B_tach n_osc 2 V = { sin(V(n_phs,2)) / (1 + exp(min(40, max(-40, -3.0*(V(n_spd,2)-2.5))))) }"

        # Sustitución del valor fijo por el parámetro dinámico {p_idx} según el modo del canal
        p = s.split()
        for idx, ch in enumerate(canales):
            modo, obj = ch["modo"], ch["elem"]
            if modo == "TEMP" and "T_op=" in s:
                s = re.sub(r'T_op=[^\s]+', f'T_op={{p_{idx}}}', s)
            elif p and p.__getitem__(0).upper() == obj.upper():
                if modo == "AC":
                    s = re.sub(r'(SIN\s*\(\s*[^\s]+\s+[^\s]+\s+)[^\s\)]+', rf'\g<1>{{p_{idx}}}', s, flags=re.I)
                    if "SIN" not in s.upper():
                        s = f"{p.__getitem__(0)} {p.__getitem__(1)} {p.__getitem__(2)} SIN(0 5 {{p_{idx}}})"
                elif modo == "COMPONENTE":
                    s = f"{p.__getitem__(0)} {p.__getitem__(1)} {p.__getitem__(2)} DC {{p_{idx}}}" if p.__getitem__(0).upper().startswith("V") else f"{p.__getitem__(0)} {p.__getitem__(1)} {p.__getitem__(2)} {{p_{idx}}}"
        out.append(s + "\n")

    return "".join(out)


def worker_spice(cola_in, cola_out, codigo_spice, modos, t_tran, osci, tend):
    """
    Proceso trabajador aislado que mantiene viva una instancia de NgSpiceShared.
    Recibe listas de valores desde cola_in, actualiza parámetros con 'alterparam'
    y devuelve formas de onda y valores medios calculados a través de cola_out.
    """
    try:
        ng = NgSpiceShared.new_instance()
        ng.exec_command("set ngbehavior=lt")
        ng.load_circuit(codigo_spice)
        cola_out.put(("READY", None))
    except Exception as e:
        cola_out.put(("FATAL", str(e)))
        return

    while True:
        vals = cola_in.get()
        if vals is None:
            break
        try:
            # Actualiza cada parámetro activo sin recompilar todo el circuito
            for idx, v in enumerate(vals):
                ng.exec_command(f"alterparam p_{idx} = {v:.6g}")
            ng.exec_command("reset")

            # Ejecuta análisis transitorio adaptado a frecuencia AC o tiempo fijo
            if "AC" in modos:
                f_ac = next((vals.__getitem__(i) for i, m in enumerate(modos) if m == "AC" and vals.__getitem__(i) > 0), 50.0)
                tf = 3.0 / f_ac
                ng.exec_command(f"tran {tf/300.0:.6e} {tf:.6e} uic")
            else:
                ng.exec_command(f"tran 2m {t_tran} uic")

            # Extrae los vectores de simulación de la segunda mitad (régimen permanente)
            plot = ng.plot(simulation=None, plot_name=ng.last_plot)
            t_arr = np.array(plot['time']._data, dtype=float)
            mitad = len(t_arr) // 2
            env = {"np": np, "abs": np.abs}
            osci_d = {}
            es_ac = "AC" in modos

            for ko in plot.keys():
                if ko != 'time':
                    k = ko.lower().replace('#', '_')
                    arr = np.array(plot[ko]._data, dtype=float)
                    env[k] = float(np.ptp(arr[mitad:])) if es_ac else float(np.mean(arr[mitad:]))
                    if k in osci:
                        osci_d[k] = arr

            # Funciones auxiliares disponibles en las expresiones del usuario: I(sonda) en mA y P(sonda, V) en mW
            def I(nom):
                n_l = nom.lower()
                c = f"v{n_l}_branch" if f"v{n_l}_branch" in env else f"{n_l}_branch"
                return abs(env.get(c, env.get(f"v{nom.lower()}_branch", 0.0))) * 1000.0

            def P(nom, vc=12.0):
                return abs(vc) * I(nom)

            env.update({"I": I, "P": P})

            # Evalúa cada fórmula definida por el usuario para la gráfica superior
            tend_d = {}
            for et, ex in tend.items():
                try:
                    ex_c = re.sub(r"([IP])\(\s*([A-Za-z0-9_]+)\s*\)", r"\1('\2')", ex.replace("#", "_"))
                    tend_d[et] = float(eval(ex_c, {"__builtins__": {}}, env))
                except Exception:
                    tend_d[et] = 0.0

            # Libera la memoria interna de la gráfica en Ngspice antes del siguiente paso
            ng.exec_command("destroy all")
            cola_out.put(("OK", {
                "t_ms": t_arr * 1000.0,
                "osci": osci_d,
                "tend": tend_d,
                "nodos": {str(k): float(v) for k, v in env.items() if isinstance(v, (int, float, np.number))}
            }))
        except Exception as e:
            try:
                ng.exec_command("destroy all")
            except Exception:
                pass
            cola_out.put(("ERR", str(e)))
