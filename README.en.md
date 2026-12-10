🌐 **Idioma / Language:** [🇪🇸 Español](README.es.md) | [🇬🇧 English](README.en.md)

# Qucs-S Live Lab Qt (Real-Time Interactive Simulation with Ngspice)

Interactive testbench built with **Python + PyQt5 + Ngspice (`libngspice`)** designed to integrate seamlessly with **Qucs-S** (tested on Qucs-S 26.1.1 on Linux). Vary circuit parameters in real time using sliders, inspect live waveforms, and visualize electrical node voltages directly over your schematic.

![Qucs-S Live Lab Qt Screenshot](docs/captura.png)

## Key Features
* **Direct Qucs-S Integration (`F2`):** Automatically launches after simulation in Qucs-S, loading the active netlist (`.cir` / `.CIR`).
* **Parallel Multi-Channel Sweep:** Add independent channels (`TEMP` for NTC thermistors, `COMPONENTE` for R/V/I/C/L, or `AC` frequency) with per-channel `Auto` sweep toggles.
* **Dual Live Plots:** Top plot tracks voltages, currents (`I(VPr1)`), power, and custom formulas; bottom plot acts as a live oscilloscope.
* **Animated Vector Schematic Viewer (`.sch`):** Colors schematic wires in real time according to node voltage and intensity (cold blue `0 V` to bright red `12 V+`).

## Quick Compatibility Check & Installation (Linux)
```bash
chmod +x instalar.sh && ./instalar.sh
```

## License
Distributed under the **GPL-3.0** license.
