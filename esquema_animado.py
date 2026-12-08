"""
Visor vectorial de esquema animado en tiempo real (esquema_animado.py).
Lee archivos .sch de Qucs-S, dibuja sus componentes y colorea los cables
según su tensión e intensidad eléctrica en cada paso de simulación.
"""

import os, re, math
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene, QLabel, QPushButton
from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QPen, QBrush, QColor, QPainter, QFont, QPolygonF, QTransform


def color_tension(v, vmax=12.3):
    """Convierte tensión en voltios a color HSV: Azul (0 V) -> Verde -> Rojo (12 V+)."""
    t = max(0.0, min(1.0, abs(v) / max(vmax, 0.1)))
    return QColor.fromHsv(int(225 * (1.0 - t)), int(170 + 85 * t), int(110 + 145 * (t ** 0.7)))


def parsear_sch(ruta_sch):
    """Extrae las listas de componentes y cables desde un archivo .sch de Qucs-S."""
    comps, wires = [], []
    if not os.path.exists(ruta_sch):
        return comps, wires
    sec = None
    with open(ruta_sch, errors="ignore") as f:
        for l in f:
            s = l.strip()
            if s == "<Components>": sec = "C"; continue
            if s == "<Wires>": sec = "W"; continue
            if s.startswith("</"): sec = None; continue
            if sec == "C" and s.startswith("<") and s.endswith(">"):
                cab = s[1:-1].split('"').__getitem__(0).split()
                if len(cab) >= 9:
                    vals = re.findall(r'"([^"]*)"', s)
                    tipo, nom = cab.__getitem__(0), cab.__getitem__(1)
                    val = vals.__getitem__(1) if len(vals) > 1 and tipo == "Lib" else (vals.__getitem__(0) if vals else "")
                    comps.append({"tipo": tipo, "nom": nom, "x": int(cab.__getitem__(3)), "y": int(cab.__getitem__(4)),
                                  "tx": int(cab.__getitem__(5)), "ty": int(cab.__getitem__(6)),
                                  "mir": int(cab.__getitem__(7)), "rot": int(cab.__getitem__(8)), "val": val, "raw": s.upper()})
            elif sec == "W" and s.startswith("<") and s.endswith(">"):
                cab = s[1:-1].split('"').__getitem__(0).split()
                vals = re.findall(r'"([^"]*)"', s)
                if len(cab) >= 4:
                    wires.append({"x1": int(cab.__getitem__(0)), "y1": int(cab.__getitem__(1)),
                                  "x2": int(cab.__getitem__(2)), "y2": int(cab.__getitem__(3)),
                                  "lbl": vals.__getitem__(0).lower() if vals else ""})
    return comps, wires


class LienzoEsquema(QGraphicsView):
    """Vista gráfica vectorial con arrastre con ratón y zoom mediante rueda."""

    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setStyleSheet("background-color: #1a1b26; border: 1px solid #6272a4;")

    def wheelEvent(self, ev):
        f = 1.15 if ev.angleDelta().y() > 0 else 1 / 1.15
        self.scale(f, f)


class VentanaEsquemaAnimado(QDialog):
    """Ventana secundaria que representa el esquema iluminado según tensiones en vivo."""

    def __init__(self, ruta_sch, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Esquema Animado en Tiempo Real - {os.path.basename(ruta_sch)}")
        self.resize(1050, 720)
        self.setStyleSheet("background-color: #282a36; color: #f8f8f2; font-family: Sans-Serif;")
        self.comps, self.wires = parsear_sch(ruta_sch)
        self.nodos_v, self.items_w = {}, []
        self._propagar_etiquetas()

        lay = QVBoxLayout(self); top = QHBoxLayout()
        self.lbl_info = QLabel("Mapa de calor eléctrico: Azul (0 V) → Verde (6 V) → Rojo (12 V+) | Rueda: Zoom | Arrastrar: Mover")
        btn_fit = QPushButton("Ajustar Vista"); btn_fit.setStyleSheet("background:#44475a; padding:4px 10px;")
        btn_fit.clicked.connect(lambda: self.view.fitInView(self.scene.itemsBoundingRect(), Qt.KeepAspectRatio))
        top.addWidget(self.lbl_info); top.addStretch(); top.addWidget(btn_fit); lay.addLayout(top)

        self.scene = QGraphicsScene(self); self.view = LienzoEsquema(self.scene); lay.addWidget(self.view)
        self._construir_escena()
        self.view.fitInView(self.scene.itemsBoundingRect().adjusted(-40, -40, 40, 40), Qt.KeepAspectRatio)
        self.tmr = QTimer(self); self.tmr.timeout.connect(self._animar); self.tmr.start(50)

    def _propagar_etiquetas(self):
        """Propaga nombres de nodo y masa (0) por los extremos de cables conectados."""
        pts = {}
        for w in self.wires:
            if w["lbl"]: pts[(w["x1"], w["y1"])] = pts[(w["x2"], w["y2"])] = w["lbl"]
        for c in self.comps:
            if c["tipo"] == "GND": pts[(c["x"], c["y"])] = "0"
            elif c["tipo"] == "Vdc": pts[(c["x"], c["y"] - 30)] = "_net0"
        for _ in range(15):
            for w in self.wires:
                p1, p2 = (w["x1"], w["y1"]), (w["x2"], w["y2"])
                lbl = w["lbl"] or pts.get(p1) or pts.get(p2) or ""
                if lbl: w["lbl"] = pts[p1] = pts[p2] = lbl
        self.pts_nodo = pts

    def _construir_escena(self):
        """Dibuja cables, símbolos electrónicos vectoriales y etiquetas en su posición original."""
        for w in self.wires:
            ln = self.scene.addLine(w["x1"], w["y1"], w["x2"], w["y2"], QPen(QColor("#3b82f6"), 3))
            self.items_w.append((ln, w))
        for c in self.comps:
            x, y, t, raw = c["x"], c["y"], c["tipo"], c["raw"]
            if t == "GND":
                self.scene.addLine(x, y, x, y + 10, QPen(QColor("#8be9fd"), 2))
                self.scene.addLine(x - 10, y + 10, x + 10, y + 10, QPen(QColor("#8be9fd"), 2))
                self.scene.addLine(x - 6, y + 15, x + 6, y + 15, QPen(QColor("#8be9fd"), 2)); continue
            if t.startswith("."):
                ts = self.scene.addText(f"[Sim: {c['nom']}]", QFont("Sans-Serif", 7))
                ts.setDefaultTextColor(QColor("#6272a4")); ts.setPos(x, y); continue
            grp = self.scene.createItemGroup([]); pen_c = QPen(QColor("#f8f8f2"), 1.8)
            if t == "R" or "NTC" in raw:
                grp.addToGroup(self.scene.addLine(-30, 0, -18, 0, pen_c)); grp.addToGroup(self.scene.addLine(18, 0, 30, 0, pen_c))
                grp.addToGroup(self.scene.addRect(-18, -6, 36, 12, QPen(QColor("#ffb86c"), 1.8), QBrush(QColor("#282a36"))))
                if "NTC" in raw: grp.addToGroup(self.scene.addLine(-14, 12, 14, -12, QPen(QColor("#ff5555"), 1.8)))
            elif t == "C":
                grp.addToGroup(self.scene.addLine(-30, 0, -4, 0, pen_c)); grp.addToGroup(self.scene.addLine(4, 0, 30, 0, pen_c))
                grp.addToGroup(self.scene.addLine(-4, -12, -4, 12, QPen(QColor("#8be9fd"), 2.2))); grp.addToGroup(self.scene.addLine(4, -12, 4, 12, QPen(QColor("#8be9fd"), 2.2)))
            elif t in ("Vdc", "Vac", "V"):
                grp.addToGroup(self.scene.addLine(-30, 0, -14, 0, pen_c)); grp.addToGroup(self.scene.addLine(14, 0, 30, 0, pen_c))
                grp.addToGroup(self.scene.addEllipse(-14, -14, 28, 28, QPen(QColor("#ff5555"), 1.8), QBrush(QColor("#282a36"))))
            elif "DIO" in raw or "LED" in raw or "MBR" in raw:
                grp.addToGroup(self.scene.addLine(-30, 0, -8, 0, pen_c)); grp.addToGroup(self.scene.addLine(10, 0, 30, 0, pen_c))
                grp.addToGroup(self.scene.addPolygon(QPolygonF([QPointF(-8, -10), QPointF(-8, 10), QPointF(10, 0)]), QPen(QColor("#50fa7b"), 1.8), QBrush(QColor("#282a36"))))
                grp.addToGroup(self.scene.addLine(10, -10, 10, 10, QPen(QColor("#50fa7b"), 2.2)))
            elif "MOS" in raw or "IRF" in raw:
                grp.addToGroup(self.scene.addLine(-30, 0, -10, 0, pen_c)); grp.addToGroup(self.scene.addLine(-10, -14, -10, 14, QPen(QColor("#8be9fd"), 2.2)))
                grp.addToGroup(self.scene.addLine(-4, -14, -4, 14, QPen(QColor("#f1fa8c"), 2.0)))
                grp.addToGroup(self.scene.addLine(-4, -10, 14, -10, pen_c)); grp.addToGroup(self.scene.addLine(14, -10, 14, -30, pen_c))
                grp.addToGroup(self.scene.addLine(-4, 10, 14, 10, pen_c)); grp.addToGroup(self.scene.addLine(14, 10, 14, 30, pen_c))
            elif "FAN" in raw:
                grp.addToGroup(self.scene.addEllipse(-20, -20, 40, 40, QPen(QColor("#8be9fd"), 2.0), QBrush(QColor("#282a36"))))
                grp.addToGroup(self.scene.addLine(-12, -12, 12, 12, QPen(QColor("#ffb86c"), 2.2))); grp.addToGroup(self.scene.addLine(-12, 12, 12, -12, QPen(QColor("#ffb86c"), 2.2)))
            elif t == "IProbe":
                grp.addToGroup(self.scene.addLine(-30, 0, -11, 0, pen_c)); grp.addToGroup(self.scene.addLine(11, 0, 30, 0, pen_c))
                grp.addToGroup(self.scene.addEllipse(-11, -11, 22, 22, QPen(QColor("#50fa7b"), 1.8), QBrush(QColor("#282a36"))))
                grp.addToGroup(self.scene.addLine(-6, 0, 6, 0, QPen(QColor("#50fa7b"), 1.8))); grp.addToGroup(self.scene.addLine(2, -4, 6, 0, QPen(QColor("#50fa7b"), 1.8))); grp.addToGroup(self.scene.addLine(2, 4, 6, 0, QPen(QColor("#50fa7b"), 1.8)))
            else:
                grp.addToGroup(self.scene.addRect(-20, -14, 40, 28, QPen(QColor("#bd93f9"), 1.8), QBrush(QColor("#282a36"))))
            tr = QTransform()
            if c.get("mir", 0) == 1: tr.scale(1, -1)
            tr.rotate(-c.get("rot", 0) * 90); grp.setTransform(tr); grp.setPos(x, y)
            txt = self.scene.addText(f"{c['nom']}\n{c['val']}".strip(), QFont("Sans-Serif", 7))
            txt.setDefaultTextColor(QColor("#f1fa8c")); txt.setPos(x + c.get("tx", 16), y + c.get("ty", -18))

    def actualizar_nodos(self, nodos): self.nodos_v = nodos

    def _animar(self):
        """Colorea cada cable según la tensión media de sus extremos."""
        for ln, w in self.items_w:
            n1, n2 = self.pts_nodo.get((w["x1"], w["y1"]), w["lbl"]), self.pts_nodo.get((w["x2"], w["y2"]), w["lbl"])
            v1 = self.nodos_v.get(n1, 12.3 if n1 == "_net0" else 0.0)
            v_med = 0.5 * (abs(v1) + abs(self.nodos_v.get(n2, v1)))
            ln.setPen(QPen(color_tension(v_med), 2.4 + 2.0 * min(1.0, v_med / 12.3), Qt.SolidLine, Qt.RoundCap))
