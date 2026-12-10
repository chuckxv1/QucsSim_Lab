🌐 **Idioma / Language:** [🇪🇸 Español](README.md) | [🇬🇧 English](README.en.md)

# Qucs-S Live Lab Qt (Real-Time Interactive Simulation with Ngspice)

Interactive testbench built with **Python + PyQt5 + Ngspice (`libngspice`)** designed to integrate directly with **Qucs-S** (tested on Qucs-S 26.1.1 on Linux). Vary circuit parameters in real time using sliders, inspect live waveforms, and visualize electrical behavior directly over your schematic.

![Qucs-S Live Lab Qt Screenshot](docs/captura.png)

![Animated Vector Schematic Viewer](docs/captura2.png)

## Key Features

* **Direct Qucs-S Integration (`F2`):** Automatically launches after clicking *Simulate* in Qucs-S, loading the active netlist (`.cir` / `.CIR`).
* **Parallel Multi-Channel Sweep:** Add multiple independent channels (`TEMP` for NTC thermistors, `COMPONENTE` for R/V/I/C/L, or `AC` frequency), combining automatic sweeps (`Auto`) with manual live sliders.
* **Dual Real-Time Plots:**
  * **Top:** Evolution of voltages, branch currents (`I(VPr1)`), power, and custom math formulas against the swept parameter.
  * **Bottom:** Live waveform oscilloscope for selected fast nodes.
* **Animated Vector Schematic Viewer (`.sch`):** Parses the Qucs-S schematic and colors wires dynamically according to node voltage and intensity (cold blue `0 V` to bright red `12 V+`).
* **Export & Customization:** `.csv` data export, manual or adaptive (`Y1`/`Y2`) axis scaling, and customizable background image.

## System Requirements & Quick Install (Linux)

Run the automatic compatibility checker and installer, or install manually:
```bash
chmod +x instalar.sh && ./instalar.sh
```

## Running & Standalone Build
1. **Run from source:** `python3 app_qt.py /path/to/netlist.cir`
2. **Build standalone Linux binary (`dist/QucsSim_Qt`):** `chmod +x compilar.sh && ./compilar.sh`

## Automatic Integration with Qucs-S (`F2`)
1. Create the launcher `~/.local/bin/octave` pointing to `dist/QucsSim_Qt/QucsSim_Qt` with the latest `.cir` file.
2. In **Qucs-S**, set the Octave path to `~/.local/bin/octave` and check **Run script after simulation** (`Ctrl + .`).

## Repository Structure
* `app_qt.py` & `motor_qt.py`: 3-column PyQt5 GUI and parallel `NgSpiceShared` simulation worker.
* `esquema_animado.py` & `guia_textos.py`: `.sch` vector viewer with voltage heatmap and built-in manual.
* `compilar.sh`, `instalar.sh` & `docs/`: PyInstaller build script, dependency checker, and `captura.png`.

## SPICE Component Troubleshooting
* **Simulation hangs (`timestep too small`):** Isolate complex subcircuits (fans/motors) with an `R + L` load first, or add mechanical `R-C` inertia.
* **External MOSFET models:** Replace `.MODEL ... NMOS(` with `.MODEL ... VDMOS(` for Ngspice 36+ compatibility.
* **Flat zero curves:** Assign explicit wire labels in Qucs-S (`V_gate`, `V_drain`) and measure branch currents via `I(VPr1)`.

## License & AI Assistance Notice
Distributed under **GPL-3.0**. Developed with AI assistance using **Gemini**; users may encounter occasional AI-generated quirks—bug reports (*Issues*) and *Pull Requests* are welcome.
