🌐 **Idioma / Language:** [🇪🇸 Español](README.md) | [🇬🇧 English](README.en.md)

---

# Qucs-S Live Lab Qt (Simulación Interactiva en Tiempo Real con Ngspice)

Banco de pruebas interactivo desarrollado en **Python + PyQt5 + Ngspice (`libngspice`)** diseñado para integrarse directamente con **Qucs-S** (probado en Qucs-S 26.1.1 sobre Linux). Permite variar parámetros de circuitos en tiempo real mediante deslizadores, analizar formas de onda en vivo y visualizar el comportamiento eléctrico directamente sobre el esquema.

![Captura de Qucs-S Live Lab Qt](docs/captura.png)

![Visor de Esquema Animado en Tiempo Real](docs/captura2.png)

## Características Principales

* **Integración directa con Qucs-S (`F2`):** Se lanza automáticamente al pulsar *Simular* en Qucs-S cargando el netlist activo (`.cir` / `.CIR`).
* **Simulación Multicanal en Paralelo:** Permite añadir múltiples canales independientes (`TEMP` en termistores NTC, `COMPONENTE` en resistencias/fuentes/condensadores/bobinas o frecuencia `AC`), combinando canales en barrido automático (`Auto`) con canales ajustables manualmente.
* **Doble Gráfica en Tiempo Real:**
  * **Superior:** Evolución de tensiones, corrientes (`I(VPr1)`), potencias y expresiones matemáticas personalizadas frente al parámetro barrido.
  * **Inferior:** Osciloscopio en vivo de los nodos rápidos seleccionados.
* **Visor Vectorial de Esquema Animado (`.sch`):** Interpreta el esquema original de Qucs-S y colorea los cables en tiempo real según su tensión e intensidad eléctrica (de azul frío a rojo vivo).
* **Exportación y Personalización:** Exportación de datos a `.csv`, control de escalas manuales o adaptativas (`Y1`/`Y2`), y fondo personalizable con imagen genérica incrustada.

## Requisitos del Sistema (Linux)

```bash
sudo apt install libngspice0-dev python3-pyqt5 python3-matplotlib python3-numpy
pip install PySpice pyinstaller
```

## Ejecución y Compilación Portable

1. **Ejecutar desde código fuente:**
   ```bash
   python3 app_qt.py /ruta/al/netlist.cir
   ```
2. **Compilar ejecutable autónomo (`dist/QucsSim_Qt`):**
   ```bash
   chmod +x compilar.sh && ./compilar.sh
   ```

## Integración Automática con Qucs-S (`F2`)

1. Crea el lanzador `~/.local/bin/octave`:
   ```bash
   cat << 'EOS' > ~/.local/bin/octave
   #!/bin/bash
   CIR=\$(find ~/.local/share/qucs-s ~/.qucs ~/QucsWorkspace -iname "*.cir" -printf "%T@ %p\n" 2>/dev/null | sort -n | tail -n 1 | cut -d' ' -f2-)
   setsid -f /ruta/a/QucsSim_Lab/dist/QucsSim_Qt/QucsSim_Qt "\$CIR" </dev/null >/dev/null 2>&1
   EOS
   chmod +x ~/.local/bin/octave
   ```
2. En **Qucs-S**, configura la ruta de Octave hacia `~/.local/bin/octave` y marca **«Ejecutar script después de la simulación»** (`Ctrl + .`) en tu esquema.

## Estructura del Repositorio

* `app_qt.py`: Interfaz gráfica principal de 3 columnas en PyQt5 y gestión de gráficas.
* `motor_qt.py`: Compilador de netlists multicanal y proceso paralelo de simulación con `NgSpiceShared`.
* `esquema_animado.py`: Analizador de archivos `.sch` de Qucs-S y renderizador vectorial con mapa de calor eléctrico.
* `guia_textos.py`: Documentación rápida y manual completo integrados en la aplicación.
* `fondo_paleta.bmp`: Imagen de fondo genérica empaquetada en el binario.
* `compilar.sh`: Script de empaquetado con PyInstaller.
* `docs/`: Recursos visuales del proyecto (`captura.png`).

## Licencia

Distribuido bajo licencia **GPL-3.0** (compatible con el ecosistema Qucs-S y Ngspice).
# QucsSim_Lab

## Solución de Problemas con Componentes SPICE

Si al simular un esquema propio algún componente complejo (motores, ventiladores con tacómetro, MOSFET de potencia o integrados de librerías externas) provoca bloqueos, lentitud extrema o curvas planas a cero:

1. **Verificar primero en Qucs-S (`F2`):** Si el registro de Ngspice muestra *`timestep too small`* o *`singular matrix`*, aísla el bloque sustituyendo temporalmente el componente complejo por una carga equivalente (`R + L` serie) para confirmar la estabilidad del resto del circuito.
2. **Modelos externos (LTspice / MegaPack):** Adapta las cabeceras de MOSFET de potencia de `.MODEL ... NMOS(` a `.MODEL ... VDMOS(` para compatibilidad nativa con Ngspice 36+.
3. **Subcircuitos con realimentación instantánea (ventiladores/motores):** Añade una red `R-C` de inercia mecánica (como hace `motor_qt.py` con `L_coil` y `B_tach`) para evitar oscilaciones numéricas de alta frecuencia.
4. **Etiquetado fijo de nodos y sondas:** Asigna siempre nombres explícitos a los cables clave en Qucs-S (`V_gate`, `V_drain`, etc.) para evitar que se renumeren (`_net0`, `_net1`...) al editar el esquema, y usa sondas de corriente (`I(VPr1)`) para medir ramas.
