"""
Interfaz gráfica principal de Qucs-S Live Lab Qt (app_qt.py).
Organizada en 3 columnas: herramientas a la izquierda, gráficas en tiempo real
en el centro y canales de componentes variables en paralelo a la derecha.
"""

import os, sys, glob, warnings, json
warnings.filterwarnings("ignore")
os.environ.setdefault("QT_LOGGING_RULES", "*.debug=false;qt.qpa.*=false")
os.makedirs(os.path.expanduser("~/.cache/qucssim_mpl"), exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", os.path.expanduser("~/.cache/qucssim_mpl"))

from multiprocessing import Process, Queue
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QGroupBox, QLabel, QLineEdit, QPushButton, QComboBox,
                             QSlider, QTextEdit, QFileDialog, QDialog, QTabWidget,
                             QScrollArea, QStyle, QFrame)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPainter, QImage
import matplotlib
matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas, NavigationToolbar2QT
from matplotlib.figure import Figure
from motor_qt import compilar_netlist_multi, worker_spice
from esquema_animado import VentanaEsquemaAnimado
from idiomas import TEXTOS


class VentanaGuia(QDialog):
    """Diálogo con pestañas para mostrar la Guía Rápida y el Manual Completo."""

    def __init__(self, parent=None, lang='ES'):
        tx = TEXTOS.get(lang, TEXTOS['ES'])
        super().__init__(parent)
        self.setWindowTitle("Guía - Qucs-S Live Lab Qt")
        self.resize(650, 480)
        self.setStyleSheet("background-color: #282a36; color: #f8f8f2;")
        lay = QVBoxLayout(self); tabs = QTabWidget()
        t1 = QTextEdit(); t1.setReadOnly(True); t1.setPlainText(tx['guia_rap'])
        t2 = QTextEdit(); t2.setReadOnly(True); t2.setPlainText(tx['guia_man'])
        tabs.addTab(t1, tx["tab_rap"]); tabs.addTab(t2, tx["tab_man"]); lay.addWidget(tabs)


class TarjetaVariable(QFrame):
    """Tarjeta individual para variar un componente o temperatura en paralelo."""

    def __init__(self, idx, elementos, tiene_ntc=False, removable=True, on_remove=None, on_change=None):
        super().__init__()
        self.dir_auto = 1; self.on_change = on_change
        self.setStyleSheet("QFrame { background-color: rgba(30, 32, 44, 210); border: 1px solid #6272a4; border-radius: 6px; }")
        v = QVBoxLayout(self); v.setContentsMargins(6, 6, 6, 6); v.setSpacing(4)

        # Fila superior: nombre del canal, modo (TEMP/COMPONENTE/AC), elemento y botón eliminar
        h1 = QHBoxLayout()
        self.lbl_tit = QLabel(f"Canal {idx+1}"); self.lbl_tit.setStyleSheet("color: #8be9fd; font-weight: bold; border: none;")
        self.cb_modo = QComboBox(); self.cb_modo.addItems(["TEMP", "COMPONENTE", "AC"])
        self.cb_modo.setToolTip("Modo de barrido: TEMP (°C en NTC), COMPONENTE (Ω/V/F/H), AC (Frecuencia Hz)")
        self.cb_elem = QComboBox(); self.cb_elem.addItems(elementos)
        self.cb_elem.setToolTip("Elemento del esquema que modificará este canal")
        h1.addWidget(self.lbl_tit); h1.addWidget(self.cb_modo); h1.addWidget(self.cb_elem)
        if removable:
            btn_x = QPushButton("✕"); btn_x.setMaximumWidth(24); btn_x.setToolTip("Eliminar este componente variable")
            btn_x.setStyleSheet("background-color: #ff5555; color: #282a36; border: none; padding: 2px;")
            btn_x.clicked.connect(lambda: on_remove(self)); h1.addWidget(btn_x)
        v.addLayout(h1)

        # Fila intermedia: rango mínimo, máximo e incremento por paso
        h2 = QHBoxLayout()
        self.ed_min = QLineEdit("10" if tiene_ntc else "100")
        self.ed_max = QLineEdit("100" if tiene_ntc else "10000")
        self.ed_paso = QLineEdit("1.5" if tiene_ntc else "100")
        self.ed_min.setToolTip("Valor mínimo del rango"); self.ed_max.setToolTip("Valor máximo del rango"); self.ed_paso.setToolTip("Incremento por paso en barrido Auto")
        h2.addWidget(QLabel("Mín:")); h2.addWidget(self.ed_min); h2.addWidget(QLabel("Máx:")); h2.addWidget(self.ed_max); h2.addWidget(QLabel("Paso:")); h2.addWidget(self.ed_paso)
        v.addLayout(h2)

        # Fila inferior: lectura actual, deslizador en vivo y conmutador Auto por canal
        h3 = QHBoxLayout()
        self.lbl_val = QLabel("25.00" if tiene_ntc else "1000.0")
        self.lbl_val.setMinimumWidth(52); self.lbl_val.setStyleSheet("color: #50fa7b; font-weight: bold; border: none;")
        self.slider = QSlider(Qt.Horizontal); self.slider.setRange(0, 1000); self.slider.setValue(167)
        self.slider.setToolTip("Deslizador en tiempo real (conserva este valor al mover otros canales)")
        self.slider.valueChanged.connect(lambda: self.lbl_val.setText(f"{self.valor():.2f}"))
        self.cb_modo.currentTextChanged.connect(self._al_cambiar_modo)
        self.btn_auto_ch = QPushButton("Auto"); self.btn_auto_ch.setCheckable(True); self.btn_auto_ch.setMaximumWidth(44)
        self.btn_auto_ch.setToolTip("Activar o desactivar barrido automático independiente en este canal")
        self.btn_auto_ch.setStyleSheet("QPushButton:checked { background-color: #8be9fd; color: #282a36; }")
        h3.addWidget(self.lbl_val); h3.addWidget(self.slider); h3.addWidget(self.btn_auto_ch); v.addLayout(h3)
        if not tiene_ntc: self.cb_modo.setCurrentText("COMPONENTE")

    def _al_cambiar_modo(self, m):
        if m == "TEMP": self.ed_min.setText("10"); self.ed_max.setText("100"); self.ed_paso.setText("1.5")
        elif m == "AC": self.ed_min.setText("10"); self.ed_max.setText("5000"); self.ed_paso.setText("50")
        self.lbl_val.setText(f"{self.valor():.2f}")
        if self.on_change: self.on_change()

    def valor(self):
        try: vmin, vmax = float(self.ed_min.text()), float(self.ed_max.text())
        except ValueError: vmin, vmax = 0.0, 100.0
        return vmin + (vmax - vmin) * (self.slider.value() / 1000.0)

    def avanzar_auto(self):
        try: paso = float(self.ed_paso.text())
        except ValueError: paso = 1.5
        vmin, vmax = float(self.ed_min.text()), float(self.ed_max.text())
        delta = max(1, int((paso / max(vmax - vmin, 1e-6)) * 1000)) * self.dir_auto
        nv = self.slider.value() + delta
        if nv >= 1000: nv = 1000; self.dir_auto = -1
        elif nv <= 0: nv = 0; self.dir_auto = 1
        self.slider.setValue(nv)


class QucsLiveLabQt(QMainWindow):
    """Ventana principal de 3 columnas: controles, gráficas y canales paralelos."""

    def __init__(self, cir_inicial=""):
        super().__init__()
        self.setWindowTitle("Qucs-S Live Lab (Qt + Ngspice Tiempo Real)")
        self.resize(1420, 820)
        self.proceso, self.cola_in, self.cola_out = None, None, None
        self.pausado, self.auto_sweep, self.ocupado = True, False, False
        self.paso_idx, self.l_var, self.win_esq = 0, None, None
        self.hist_x, self.hist_v, self.hist_y, self.l_tend, self.l_osc = [], [], {}, {}, {}
        self.tarjetas, self.elementos_cir, self.tiene_ntc = [], [], False

        # Carga del fondo genérico interno o personalizado guardado en configuración
        self.cfg_path = os.path.expanduser("~/.config/qucssim_qt.json")
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        self.lang = "ES"; self.ruta_bg_def = os.path.join(base_dir, "fondo_paleta.bmp")
        ruta_bg = self.ruta_bg_def
        if os.path.exists(self.cfg_path):
            try:
                c = json.load(open(self.cfg_path))
                if c.get("lang") in ("ES", "EN"): self.lang = c["lang"]
                if c.get("fondo") and os.path.exists(c["fondo"]): ruta_bg = c["fondo"]
            except Exception: pass
        self.bg_img = QImage(ruta_bg) if os.path.exists(ruta_bg) else None

        # Hoja de estilos oscura semitransparente para dejar ver el fondo
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1f29; }
            QWidget { background: transparent; color: #f8f8f2; font-family: Sans-Serif; font-size: 8.5pt; }
            QGroupBox { background-color: rgba(25, 26, 35, 165); border: 1px solid #6272a4; border-radius: 6px; margin-top: 8px; padding-top: 6px; font-weight: bold; color: #8be9fd; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 3px; }
            QLineEdit, QComboBox, QTextEdit { background-color: rgba(35, 37, 48, 235); border: 1px solid #6272a4; border-radius: 4px; padding: 2px 4px; color: #f8f8f2; }
            QComboBox QAbstractItemView { background-color: #282a36; color: #f8f8f2; selection-background-color: #6272a4; selection-color: #ffffff; border: 1px solid #6272a4; }
            QPushButton { background-color: rgba(68, 71, 90, 230); border: 1px solid #6272a4; border-radius: 4px; padding: 4px 6px; font-weight: bold; color: #f8f8f2; }
            QPushButton:hover { background-color: #6272a4; }
            QLabel { background: transparent; }
            QSlider::groove:horizontal { height: 5px; background: #44475a; border-radius: 3px; }
            QSlider::handle:horizontal { background: #ffffff; border: 2px solid #8be9fd; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }
        """)


class QucsLiveLabQt(QMainWindow):
    """Ventana principal de 3 columnas: controles, gráficas y canales paralelos."""

    def __init__(self, cir_inicial=""):
        super().__init__()
        self.setWindowTitle("Qucs-S Live Lab (Qt + Ngspice Tiempo Real)")
        self.resize(1420, 820)
        self.proceso, self.cola_in, self.cola_out = None, None, None
        self.pausado, self.auto_sweep, self.ocupado = True, False, False
        self.paso_idx, self.l_var, self.win_esq = 0, None, None
        self.hist_x, self.hist_v, self.hist_y, self.l_tend, self.l_osc = [], [], {}, {}, {}
        self.tarjetas, self.elementos_cir, self.tiene_ntc = [], [], False

        # Carga del fondo genérico interno o personalizado guardado en configuración
        self.cfg_path = os.path.expanduser("~/.config/qucssim_qt.json")
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        self.lang = "ES"; self.ruta_bg_def = os.path.join(base_dir, "fondo_paleta.bmp")
        ruta_bg = self.ruta_bg_def
        if os.path.exists(self.cfg_path):
            try:
                c = json.load(open(self.cfg_path))
                if c.get("lang") in ("ES", "EN"): self.lang = c["lang"]
                if c.get("fondo") and os.path.exists(c["fondo"]): ruta_bg = c["fondo"]
            except Exception: pass
        self.bg_img = QImage(ruta_bg) if os.path.exists(ruta_bg) else None

        # Hoja de estilos oscura semitransparente para dejar ver el fondo
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1f29; }
            QWidget { background: transparent; color: #f8f8f2; font-family: Sans-Serif; font-size: 8.5pt; }
            QGroupBox { background-color: rgba(25, 26, 35, 165); border: 1px solid #6272a4; border-radius: 6px; margin-top: 8px; padding-top: 6px; font-weight: bold; color: #8be9fd; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 3px; }
            QLineEdit, QComboBox, QTextEdit { background-color: rgba(35, 37, 48, 235); border: 1px solid #6272a4; border-radius: 4px; padding: 2px 4px; color: #f8f8f2; }
            QComboBox QAbstractItemView { background-color: #282a36; color: #f8f8f2; selection-background-color: #6272a4; selection-color: #ffffff; border: 1px solid #6272a4; }
            QPushButton { background-color: rgba(68, 71, 90, 230); border: 1px solid #6272a4; border-radius: 4px; padding: 4px 6px; font-weight: bold; color: #f8f8f2; }
            QPushButton:hover { background-color: #6272a4; }
            QLabel { background: transparent; }
            QSlider::groove:horizontal { height: 5px; background: #44475a; border-radius: 3px; }
            QSlider::handle:horizontal { background: #ffffff; border: 2px solid #8be9fd; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }
        """)

        central = QWidget(); lay_main = QHBoxLayout(central); lay_main.setContentsMargins(6, 6, 6, 6); lay_main.setSpacing(6)
        st = self.style()

        # Columna izquierda estrecha: carga de netlist, nodos, botonera y escalas
        v_izq = QVBoxLayout(); w_izq = QWidget(); w_izq.setLayout(v_izq); w_izq.setFixedWidth(255)
        self.g1 = QGroupBox("1. Circuito Netlist"); g1 = self.g1; v1 = QVBoxLayout(g1)
        self.ed_cir = QLineEdit(cir_inicial); self.ed_cir.setToolTip("Ruta al archivo .cir / .CIR activo")
        h_c = QHBoxLayout()
        btn_b = QPushButton(st.standardIcon(QStyle.SP_DirOpenIcon), ""); btn_b.setToolTip("Buscar archivo netlist (.cir / .CIR)"); btn_b.clicked.connect(self.buscar_cir)
        self.btn_q = QPushButton(st.standardIcon(QStyle.SP_BrowserReload), " Último"); btn_q = self.btn_q; btn_q.setToolTip("Cargar el último netlist generado por Qucs-S"); btn_q.clicked.connect(self.cargar_ultimo_qucs)
        h_c.addWidget(btn_b); h_c.addWidget(btn_q); v1.addWidget(self.ed_cir); v1.addLayout(h_c); v_izq.addWidget(g1)

        self.g4 = QGroupBox("2. Nodos y Curvas"); g4 = self.g4; v4 = QVBoxLayout(g4)
        self.ed_osc = QLineEdit("v_rpm, v_catodo_comun"); self.ed_osc.setToolTip("Nodos para el osciloscopio inferior separados por coma")
        self.lbl_osc = QLabel("Osciloscopio:"); v4.addWidget(self.lbl_osc); v4.addWidget(self.ed_osc)
        self.txt_expr = QTextEdit("V_fan (V) = _net1 - v_drain\nV_gate (V) = v_gate\nI_LED (mA) = I(VPr1)")
        self.txt_expr.setToolTip("Expresiones para la gráfica superior (una por línea: Etiqueta = Fórmula)")
        self.lbl_cur = QLabel("Curvas superiores:"); v4.addWidget(self.lbl_cur); v4.addWidget(self.txt_expr); v_izq.addWidget(g4)

        h_b1 = QHBoxLayout()
        self.btn_init = QPushButton(st.standardIcon(QStyle.SP_MediaPlay), " Play"); self.btn_init.setToolTip("Iniciar o reanudar la simulación en tiempo real"); self.btn_init.clicked.connect(self.activar_manual)
        self.btn_pausa = QPushButton(st.standardIcon(QStyle.SP_MediaPause), " Pausa"); self.btn_pausa.setToolTip("Pausar simulación para explorar con lupa y flechas"); self.btn_pausa.clicked.connect(self.pausar_sim)
        h_b1.addWidget(self.btn_init); h_b1.addWidget(self.btn_pausa); v_izq.addLayout(h_b1)

        h_b2 = QHBoxLayout()
        btn_clr = QPushButton(st.standardIcon(QStyle.SP_DialogResetButton), ""); btn_clr.setToolTip("Limpiar gráficas y reiniciar trazos"); btn_clr.clicked.connect(self.limpiar_grafica)
        btn_csv = QPushButton(st.standardIcon(QStyle.SP_DialogSaveButton), ""); btn_csv.setToolTip("Exportar historial de simulación a archivo CSV"); btn_csv.clicked.connect(self.exportar_csv)
        btn_bg = QPushButton(st.standardIcon(QStyle.SP_DesktopIcon), ""); btn_bg.setToolTip("Cambiar imagen de fondo personalizada (Cancelar restaura el fondo interno)"); btn_bg.clicked.connect(self.cambiar_fondo)
        btn_guia = QPushButton(st.standardIcon(QStyle.SP_MessageBoxQuestion), ""); btn_guia.setToolTip("Abrir Guía Rápida y Manual Completo"); btn_guia.clicked.connect(lambda: VentanaGuia(self, self.lang).exec_())
        self.btn_lang = QPushButton(self.lang); self.btn_lang.setMaximumWidth(34); self.btn_lang.setToolTip("Cambiar idioma / Switch language (ES / EN)"); self.btn_lang.clicked.connect(self.alternar_idioma)
        h_b2.addWidget(btn_clr); h_b2.addWidget(btn_csv); h_b2.addWidget(btn_bg); h_b2.addWidget(self.btn_lang); h_b2.addWidget(btn_guia); v_izq.addLayout(h_b2)

        self.g_sc = QGroupBox("3. Escalas Gráficas"); g_sc = self.g_sc; v_sc = QVBoxLayout(g_sc)
        self.btn_scale = QPushButton("Escala: Auto"); self.btn_scale.setCheckable(True); self.btn_scale.setToolTip("Alternar entre escala automática adaptativa o manual fija")
        self.btn_scale.toggled.connect(lambda on: self.btn_scale.setText(TEXTOS[self.lang]["esc_man"] if on else TEXTOS[self.lang]["esc_auto"]))
        h_y = QHBoxLayout()
        self.ed_y1min, self.ed_y1max, self.ed_y2min, self.ed_y2max = QLineEdit("0"), QLineEdit("15"), QLineEdit("0"), QLineEdit("15")
        for w_e, tip in ((self.ed_y1min, "Y1 Mín"), (self.ed_y1max, "Y1 Máx"), (self.ed_y2min, "Y2 Mín"), (self.ed_y2max, "Y2 Máx")):
            w_e.setMaximumWidth(38); w_e.setToolTip(tip)
        h_y.addWidget(QLabel("Y1:")); h_y.addWidget(self.ed_y1min); h_y.addWidget(self.ed_y1max); h_y.addWidget(QLabel("Y2:")); h_y.addWidget(self.ed_y2min); h_y.addWidget(self.ed_y2max)
        v_sc.addWidget(self.btn_scale); v_sc.addLayout(h_y); v_izq.addWidget(g_sc); lay_main.addWidget(w_izq)

        # Columna central: gráfica superior de magnitudes y osciloscopio inferior
        v_der = QVBoxLayout()
        self.fig = Figure(facecolor=(0.11, 0.12, 0.16, 0.35))
        self.ax1 = self.fig.add_subplot(211, facecolor=(0.15, 0.16, 0.21, 0.55))
        self.ax1_v = self.ax1.twinx()
        self.ax2 = self.fig.add_subplot(212, facecolor=(0.15, 0.16, 0.21, 0.55))
        for ax in (self.ax1, self.ax1_v, self.ax2):
            ax.tick_params(colors="#f8f8f2", labelsize=8)
            for sp in ax.spines.values(): sp.set_color("#6272a4")
        self.ax1.grid(True, color="#44475a", linestyle="--", alpha=0.5); self.ax2.grid(True, color="#44475a", linestyle="--", alpha=0.5)
        self.ax1.set_ylabel("V / mA", color="#f8f8f2", fontsize=9); self.ax1_v.set_ylabel("Canal 1 (°C / Ω / Hz)", color="#8be9fd", fontsize=9)
        self.ax1.set_xlabel("Pasos de simulación", color="#f8f8f2", fontsize=8)
        self.ax2.set_ylabel("Tensión (V)", color="#f8f8f2", fontsize=9); self.ax2.set_xlabel("Tiempo (ms)", color="#f8f8f2", fontsize=9)
        self.canvas = FigureCanvas(self.fig); self.canvas.setStyleSheet("background: transparent;")
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        self.toolbar.setStyleSheet("QToolBar { background: rgba(30, 31, 41, 180); border: none; } QToolButton { background-color: #f8f8f2; border-radius: 4px; padding: 2px; margin: 2px; } QToolButton:hover { background-color: #8be9fd; }")
        v_der.addWidget(self.toolbar); v_der.addWidget(self.canvas); lay_main.addLayout(v_der, 1)

        # Columna derecha estrecha: canales variables paralelos y botón Esquema Animado
        v_vars = QVBoxLayout(); w_vars = QWidget(); w_vars.setLayout(v_vars); w_vars.setFixedWidth(265)
        self.btn_add = QPushButton(st.standardIcon(QStyle.SP_FileDialogNewFolder), " + Añadir componente variable"); btn_add = self.btn_add
        btn_add.setToolTip("Añade un canal paralelo para variar otro componente o temperatura sin perder los actuales")
        btn_add.setStyleSheet("background-color: #50fa7b; color: #282a36; padding: 6px;")
        btn_add.clicked.connect(self.anadir_tarjeta); v_vars.addWidget(btn_add)

        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.cont_vars = QWidget(); self.lay_tarjetas = QVBoxLayout(self.cont_vars); self.lay_tarjetas.setAlignment(Qt.AlignTop); self.lay_tarjetas.setSpacing(6)
        scroll.setWidget(self.cont_vars); v_vars.addWidget(scroll)

        self.btn_esq = QPushButton(st.standardIcon(QStyle.SP_FileDialogContentsView), " Esquema Animado"); btn_esq = self.btn_esq
        btn_esq.setToolTip("Abrir ventana de esquema animado con mapa de color eléctrico")
        btn_esq.setStyleSheet("background-color: #bd93f9; color: #282a36; padding: 6px;")
        btn_esq.clicked.connect(self.abrir_esquema); v_vars.addWidget(btn_esq); lay_main.addWidget(w_vars)

        self.setCentralWidget(central)
        if not self.ed_cir.text(): self.cargar_ultimo_qucs()
        else: self.analizar_cir()
        self.aplicar_idioma(); self.timer = QTimer(self); self.timer.timeout.connect(self.bucle_tick); self.timer.start(80)

    def paintEvent(self, event):
        """Dibuja la imagen de fondo escalada al tamaño actual de la ventana."""
        if self.bg_img and not self.bg_img.isNull():
            p = QPainter(self); p.drawImage(self.rect(), self.bg_img)
        super().paintEvent(event)

    def buscar_cir(self):
        r, _ = QFileDialog.getOpenFileName(self, "Netlist", os.path.expanduser("~/circuitoselec"), "Netlist (*.cir *.CIR)")
        if r: self.ed_cir.setText(r); self.analizar_cir()

    def cargar_ultimo_qucs(self):
        cands = glob.glob(os.path.expanduser("~/.local/share/qucs-s/**/*.[cC][iI][rR]"), recursive=True) + glob.glob(os.path.expanduser("~/.qucs/**/*.[cC][iI][rR]"), recursive=True) + glob.glob(os.path.expanduser("~/circuitoselec/*.[cC][iI][rR]"))
        if cands: self.ed_cir.setText(max(cands, key=os.path.getmtime)); self.analizar_cir()

    def analizar_cir(self):
        """Detecta componentes variables y termistores NTC en el .cir cargado."""
        ruta = self.ed_cir.text().strip()
        if not os.path.exists(ruta): return
        self.elementos_cir.clear(); self.tiene_ntc = False
        with open(ruta, errors="ignore") as f:
            for l in f:
                s = l.strip(); p = s.split()
                if "T_op=" in s: self.tiene_ntc = True
                if p and p.__getitem__(0).__getitem__(0).upper() in ("R", "V", "I", "C", "L") and not p.__getitem__(0).startswith("."):
                    self.elementos_cir.append(p.__getitem__(0))
        while self.tarjetas:
            t = self.tarjetas.pop(); self.lay_tarjetas.removeWidget(t); t.deleteLater()
        self.anadir_tarjeta(removable=False, ntc=self.tiene_ntc)

    def anadir_tarjeta(self, _checked=False, removable=True, ntc=False):
        t = TarjetaVariable(len(self.tarjetas), self.elementos_cir, tiene_ntc=ntc, removable=removable, on_remove=self.quitar_tarjeta, on_change=self.reiniciar_si_activo)
        self.tarjetas.append(t); self.lay_tarjetas.addWidget(t); self.reiniciar_si_activo()

    def quitar_tarjeta(self, t):
        if t in self.tarjetas:
            self.tarjetas.remove(t); self.lay_tarjetas.removeWidget(t); t.deleteLater()
            for idx, card in enumerate(self.tarjetas): card.lbl_tit.setText(f"Canal {idx+1}")
            self.reiniciar_si_activo()

    def reiniciar_si_activo(self):
        if not self.pausado: self.iniciar_motor()

    def alternar_idioma(self):
        self.lang = "EN" if self.lang == "ES" else "ES"; self.btn_lang.setText(self.lang)
        try:
            c = json.load(open(self.cfg_path)) if os.path.exists(self.cfg_path) else {}
            c["lang"] = self.lang; json.dump(c, open(self.cfg_path, "w"))
        except Exception: pass
        self.aplicar_idioma()

    def aplicar_idioma(self):
        tx = TEXTOS[self.lang]
        self.g1.setTitle(tx["g_cir"]); self.btn_q.setText(tx["btn_ult"]); self.g4.setTitle(tx["g_nod"])
        self.lbl_osc.setText(tx["lbl_osc"]); self.lbl_cur.setText(tx["lbl_cur"])
        self.btn_init.setText(tx["btn_play"]); self.btn_pausa.setText(tx["btn_pausa"]); self.g_sc.setTitle(tx["g_esc"])
        self.btn_scale.setText(tx["esc_man"] if self.btn_scale.isChecked() else tx["esc_auto"])
        self.btn_add.setText(tx["btn_add"]); self.btn_esq.setText(tx["btn_esq"])
        self.ax1.set_xlabel(tx["ej_x"]); self.ax1_v.set_ylabel(tx["ej_c1"]); self.ax2.set_ylabel(tx["ej_v"]); self.ax2.set_xlabel(tx["ej_t"])
        for i, t in enumerate(self.tarjetas): t.lbl_tit.setText(f"{tx['canal']} {i+1}")
        self.canvas.draw_idle()

    def cambiar_fondo(self):
        r, _ = QFileDialog.getOpenFileName(self, "Seleccionar imagen de fondo (Cancelar = Fondo interno)", os.path.expanduser("~/Imágenes"), "Imágenes (*.png *.jpg *.jpeg *.bmp *.webp)")
        ruta = r if r and os.path.exists(r) else self.ruta_bg_def
        self.bg_img = QImage(ruta) if os.path.exists(ruta) else None
        try: c = json.load(open(self.cfg_path)) if os.path.exists(self.cfg_path) else {}; c["fondo"] = r if r else ""; json.dump(c, open(self.cfg_path, "w"))
        except Exception: pass
        self.update()

    def iniciar_motor(self):
        """Compila el netlist multicanal e inicia el subproceso de Ngspice."""
        if not self.tarjetas: return
        if self.proceso and self.proceso.is_alive(): self.proceso.terminate()
        self.cola_in, self.cola_out = Queue(), Queue(); self.ocupado = True
        canales = [{"modo": t.cb_modo.currentText(), "elem": t.cb_elem.currentText(), "val": t.valor()} for t in self.tarjetas]
        modos = [c["modo"] for c in canales]
        cod = compilar_netlist_multi(self.ed_cir.text().strip(), canales)
        osci = [x.strip().lower() for x in self.ed_osc.text().split(",") if x.strip()]
        raw_t = self.txt_expr.toPlainText().replace(" V_gate", "\nV_gate").replace(" I_LED", "\nI_LED")
        tend = {l.split("=",1).__getitem__(0).strip(): l.split("=",1).__getitem__(1).strip() for l in raw_t.splitlines() if "=" in l}
        self.proceso = Process(target=worker_spice, args=(self.cola_in, self.cola_out, cod, modos, 200e-3, osci, tend), daemon=True)
        self.proceso.start()

    def activar_manual(self):
        self.pausado = False; self.btn_init.setStyleSheet("background-color: #50fa7b; color: #282a36;"); self.btn_pausa.setStyleSheet(""); self.iniciar_motor()

    def pausar_sim(self):
        self.pausado = True; self.btn_pausa.setStyleSheet("background-color: #ffb86c; color: #282a36;"); self.btn_init.setStyleSheet("")

    def limpiar_grafica(self):
        self.paso_idx = 0; self.hist_x.clear(); self.hist_v.clear()
        for k in self.hist_y: self.hist_y[k].clear()
        for l in self.l_tend.values(): l.set_data([], [])
        for l in self.l_osc.values(): l.set_data([], [])
        if self.l_var: self.l_var.set_data([], [])
        self.ax1.relim(); self.ax1.autoscale_view(); self.ax1_v.relim(); self.ax1_v.autoscale_view(); self.canvas.draw_idle()

    def exportar_csv(self):
        if not self.hist_x: return
        r, _ = QFileDialog.getSaveFileName(self, "Guardar CSV", os.path.expanduser("~/circuitoselec/simulacion.csv"), "CSV (*.csv)")
        if not r: return
        cols = list(self.hist_y.keys())
        with open(r, "w") as f:
            f.write("Paso;Canal1;" + ";".join(cols) + "\n")
            for i in range(len(self.hist_x)):
                vals = [f"{self.hist_y[c].__getitem__(i):.6g}" if i < len(self.hist_y[c]) else "" for c in cols]
                f.write(f"{self.hist_x.__getitem__(i)};{self.hist_v.__getitem__(i):.6g};" + ";".join(vals) + "\n")

    def abrir_esquema(self):
        cir = self.ed_cir.text().strip(); sch = os.path.splitext(cir).__getitem__(0) + ".sch" if os.path.exists(cir) else ""
        if not os.path.exists(sch) and os.path.exists(cir):
            with open(cir, errors="ignore") as f: prim = f.readline().strip()
            idx, ini = prim.lower().find(".sch"), prim.find("/")
            if idx != -1 and ini != -1 and ini < idx: sch = prim[ini:idx+4].strip()
        if not os.path.exists(sch):
            cands = glob.glob(os.path.expanduser("~/circuitoselec/**/*.[sS][cC][hH]"), recursive=True)
            if cands: sch = max(cands, key=os.path.getmtime)
        if os.path.exists(sch):
            if getattr(self, "win_esq", None): self.win_esq.close()
            self.win_esq = VentanaEsquemaAnimado(sch, self, self.lang); self.win_esq.show()

    def bucle_tick(self):
        """Lee resultados de Ngspice, actualiza gráficas/esquema y envía nuevos valores."""
        if self.pausado or not self.cola_out or not self.tarjetas: return
        while not self.cola_out.empty():
            msg = self.cola_out.get()
            if not isinstance(msg, tuple): continue
            tipo, res = msg.__getitem__(0), msg.__getitem__(1)
            if tipo == "READY": self.ocupado = False
            elif tipo == "OK":
                self.ocupado = False; self.paso_idx += 1; self.hist_x.append(self.paso_idx); self.hist_v.append(self.tarjetas.__getitem__(0).valor())
                if len(self.hist_x) > 150: self.hist_x.pop(0); self.hist_v.pop(0)
                colores = ["#ff5555", "#50fa7b", "#f1fa8c", "#bd93f9"]
                for idx, (nom, val_y) in enumerate(res.get("tend", {}).items()):
                    self.hist_y.setdefault(nom, []).append(val_y)
                    if len(self.hist_y[nom]) > 150: self.hist_y[nom].pop(0)
                    if nom not in self.l_tend:
                        (self.l_tend[nom],) = self.ax1.plot([], [], label=nom, color=colores.__getitem__(idx % len(colores)), lw=2.2)
                        self.ax1.legend(loc="upper left", facecolor="#282a36", labelcolor="#f8f8f2", fontsize=8)
                    self.l_tend[nom].set_data(self.hist_x, self.hist_y[nom])
                if self.l_var is None:
                    (self.l_var,) = self.ax1_v.plot([], [], label="Canal 1", color="#8be9fd", linestyle="--", lw=1.6)
                    self.ax1_v.legend(loc="upper right", facecolor="#282a36", labelcolor="#8be9fd", fontsize=8)
                self.l_var.set_data(self.hist_x, self.hist_v); self.ax1.relim(); self.ax1.autoscale_view(); self.ax1_v.relim(); self.ax1_v.autoscale_view()
                t_ms = res.get("t_ms", [])
                for idx, (n_osc, y_osc) in enumerate(res.get("osci", {}).items()):
                    if n_osc not in self.l_osc:
                        (self.l_osc[n_osc],) = self.ax2.plot([], [], label=n_osc, color=colores.__getitem__(idx % len(colores)), lw=1.6)
                        self.ax2.legend(loc="upper right", facecolor="#282a36", labelcolor="#f8f8f2", fontsize=8)
                    self.l_osc[n_osc].set_data(t_ms, y_osc)
                self.ax2.relim(); self.ax2.autoscale_view()
                if getattr(self, "win_esq", None) and self.win_esq.isVisible(): self.win_esq.actualizar_nodos(res.get("nodos", {}))
                if self.btn_scale.isChecked():
                    try: self.ax1.set_ylim(float(self.ed_y1min.text()), float(self.ed_y1max.text())); self.ax2.set_ylim(float(self.ed_y2min.text()), float(self.ed_y2max.text()))
                    except ValueError: pass
                self.canvas.draw_idle()
            elif tipo in ("ERR", "FATAL"): self.ocupado = False
        if not self.ocupado and self.cola_in:
            for t in self.tarjetas:
                if t.btn_auto_ch.isChecked(): t.avanzar_auto()
            self.ocupado = True; self.cola_in.put([t.valor() for t in self.tarjetas])

if __name__ == "__main__":
    app = QApplication(sys.argv); win = QucsLiveLabQt(sys.argv.pop(1) if len(sys.argv) > 1 else ""); win.show(); sys.exit(app.exec_())
