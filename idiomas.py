"""
Diccionario de internacionalización (idiomas.py) para Qucs-S Live Lab Qt.
Contiene las traducciones completas al castellano (ES) e inglés (EN) de la
interfaz gráfica, ayudas contextuales y manuales integrados.
"""

from guia_textos import TEXTO_GUIA_RAPIDA, TEXTO_GUIA_COMPLETA

TEXTOS = {
    "ES": {
        "g_cir": "1. Circuito Netlist", "btn_ult": " Último", "g_nod": "2. Nodos y Curvas",
        "lbl_osc": "Osciloscopio:", "lbl_cur": "Curvas superiores:", "btn_play": " Play",
        "btn_pausa": " Pausa", "g_esc": "3. Escalas Gráficas", "esc_auto": "Escala: Auto",
        "esc_man": "Escala: Manual", "btn_add": " + Añadir componente variable",
        "btn_esq": " Esquema Animado", "canal": "Canal", "min": "Mín:", "max": "Máx:",
        "paso": "Paso:", "ej_x": "Pasos de simulación", "ej_t": "Tiempo (ms)",
        "ej_v": "Tensión (V)", "ej_c1": "Canal 1 (°C / Ω / Hz)",
        "esq_info": "Mapa de calor eléctrico: Azul (0 V) → Verde (6 V) → Rojo (12 V+) | Rueda: Zoom | Arrastrar: Mover",
        "esq_fit": "Ajustar Vista", "tab_rap": "Guía Rápida", "tab_man": "Manual Completo",
        "guia_rap": TEXTO_GUIA_RAPIDA, "guia_man": TEXTO_GUIA_COMPLETA
    },
    "EN": {
        "g_cir": "1. Circuit Netlist", "btn_ult": " Latest", "g_nod": "2. Nodes & Curves",
        "lbl_osc": "Oscilloscope:", "lbl_cur": "Top curves:", "btn_play": " Play",
        "btn_pausa": " Pause", "g_esc": "3. Plot Scales", "esc_auto": "Scale: Auto",
        "esc_man": "Scale: Manual", "btn_add": " + Add variable component",
        "btn_esq": " Animated Schematic", "canal": "Channel", "min": "Min:", "max": "Max:",
        "paso": "Step:", "ej_x": "Simulation steps", "ej_t": "Time (ms)",
        "ej_v": "Voltage (V)", "ej_c1": "Channel 1 (°C / Ω / Hz)",
        "esq_info": "Electrical heatmap: Blue (0 V) → Green (6 V) → Red (12 V+) | Wheel: Zoom | Drag: Pan",
        "esq_fit": "Fit View", "tab_rap": "Quick Guide", "tab_man": "Full Manual",
        "guia_rap": "QUICK GUIDE (QUCS-S LIVE LAB QT)\n\n1. Open your .sch in Qucs-S and press F2 (Simulate).\n2. Click '+ Add variable component' on the right to sweep NTC temperature (TEMP), components (COMPONENTE) or frequency (AC) in parallel.\n3. Toggle 'Auto' per channel or drag sliders manually in real time.\n4. Click 'Animated Schematic' to inspect live node voltage colors.",
        "guia_man": "FULL MANUAL (QUCS-S LIVE LAB QT)\n\n- Left Column: Load .cir/.CIR netlist, set oscilloscope nodes, custom math formulas (I(VPr1) in mA, P(VPr1, V) in mW), Play/Pause, Reset, CSV export, Background image, Language ES/EN, and Y1/Y2 scales.\n- Center Plots: Top evolution plot & bottom live waveform oscilloscope.\n- Right Column: Independent parallel sweep channels & Animated Schematic viewer."
    }
}
