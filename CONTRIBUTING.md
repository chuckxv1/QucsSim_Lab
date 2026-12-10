# Guía de Contribución (Qucs-S Live Lab Qt)

¡Gracias por tu interés en mejorar **Qucs-S Live Lab Qt**! Para mantener el proyecto ordenado y fácil de mantener, sigue estas indicaciones antes de enviar cualquier propuesta:

## 1. Idioma del Proyecto
* Todo el código nuevo, los comentarios internos, los textos de la interfaz gráfica y la documentación deben redactarse en **castellano**.

## 2. Reportar Fallos o Proponer Ideas
* Abre una incidencia (*Issue*) describiendo claramente el problema o la mejora propuesta.
* Si se trata de un error de simulación con un circuito concreto, indica la versión de **Qucs-S** y **Ngspice** utilizada y adjunta el esquema (`.sch`) o netlist (`.cir`) de ejemplo.

## 3. Enviar Mejoras de Código (*Pull Requests*)
1. Haz una bifurcación (*Fork*) del repositorio en tu cuenta de GitHub.
2. Crea una rama descriptiva para tu cambio (por ejemplo: `mejora-visor-esquema`).
3. Comprueba que la aplicación arranca sin errores desde código fuente (`python3 app_qt.py`) y que compila limpiamente con `./compilar.sh`.
4. Envía tu solicitud de cambio (*Pull Request*) apuntando a la rama **`main`** explicando qué problema resuelve.

## 4. Licencia
* Al enviar una contribución aceptas que tu código se distribuya bajo la misma licencia **GPL-3.0** del proyecto.
