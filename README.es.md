# Scoreboard

[![Tests](https://github.com/XabierEgea/Scoreboard/actions/workflows/tests.yml/badge.svg)](https://github.com/XabierEgea/Scoreboard/actions/workflows/tests.yml)

[English](README.md) · **Español**

Marcador en directo para retransmisiones de **pelota vasca** con OBS Studio. Una aplicación de escritorio controla el partido y un overlay transparente lo muestra en la emisión.

![La aplicación suma puntos y cambia el diseño, y el overlay la sigue](docs/images/demo-es.gif)

- **Reglas incluidas:** pala, con dos sets a 15 puntos y un tercero a 10.
- **Cuatro diseños de overlay**, que se cambian en directo desde el menú. Uno nuevo es solo un archivo CSS.
- **No se pierde nada:** si la aplicación se cierra, el partido sigue donde estaba.
- **Se lee con cualquier color de equipo**, en los botones y en el overlay.
- **Modo oscuro y claro**, en español y en inglés.
- **Todo se queda en tu equipo:** sin cuentas y sin necesidad de conexión a internet.

> **Estado: beta.** Funciona para partidos de pala. Están previstos otros deportes y el control desde el móvil.

## Diseños del overlay

| Clásico | Compacto |
|---|---|
| ![Tabla con todos los sets](docs/images/design-classic.png) | ![Cuadro pequeño para una esquina](docs/images/design-compact.png) |
| **Televisión** | **Frontón** |
| ![Franja ancha para la parte inferior](docs/images/design-tv.png) | ![Tablero verde inspirado en el frontón](docs/images/design-fronton.png) |

Se eligen en **Opciones > Diseño del overlay**. Para verlos todos con datos de ejemplo, abre `overlay/preview.html` en el navegador.

**Crear uno propio:** añade un archivo CSS a `overlay/styles/` y reinicia la aplicación. En el nombre, usa solo letras sin tilde, números y guiones. El HTML es el mismo para todos los diseños, y `overlay/base.css` explica las variables disponibles.

## Primeros pasos

Necesitas Python 3.11 o posterior.

```bash
git clone https://github.com/XabierEgea/Scoreboard.git
cd Scoreboard
pip install -r requirements.txt
python scoreboard.py
```

### Añadir el overlay a OBS

Abre la aplicación al menos una vez y después:

1. En **Fuentes**, haz clic en **+** y elige **Navegador**.
2. Marca **Archivo local** y selecciona `overlay/index.html`.
3. Pon el tamaño a 800 × 200 y haz clic en **Aceptar**.

El overlay sigue cada cambio en medio segundo, más o menos.

## La aplicación

![Ventana principal en modo oscuro y claro](docs/images/window-es.png)

- **REINICIAR** pone los puntos a cero y conserva los nombres y colores.
- **Opciones > Partido nuevo** borra también los nombres y colores.
- **Opciones > Colores** cambia el color de cada equipo.

## Cómo funciona

```
Aplicación de escritorio  →  overlay/scoreboard_state.json  →  Overlay en OBS
```

Las dos partes solo comparten un archivo JSON: la aplicación lo escribe después de cada cambio y el overlay lo lee dos veces por segundo. Las reglas del partido están en una clase que no depende de la ventana ni de los archivos, así que se pueden añadir otros controles sin cambiarla.

En [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) está el mapa del código (en inglés), y en [docs/decisions/](docs/decisions/), los motivos del diseño.

## Desarrollo

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

Los tests cubren las reglas, el archivo guardado, la ventana y el overlay, que se ejecuta en un navegador real. GitHub los pasa en cada push.

### Crear el ejecutable

```bash
python build.py
```

El resultado queda en `dist/Scoreboard/` y funciona sin instalar Python. Copia la **carpeta entera** a un sitio donde se pueda escribir, porque el partido se guarda dentro. En OBS, selecciona el `overlay/index.html` que está junto al ejecutable.

- **Cierra la aplicación** antes de volver a crearlo. Se sustituye `dist/Scoreboard/` entera, con el partido y los diseños que haya dentro.
- **Solo funciona en el sistema en el que se crea:** para usarlo en Windows, créalo en Windows. macOS no está soportado.
- **En Linux**, el otro equipo necesita la misma versión de glibc o una más nueva. Con X11 necesita además las bibliotecas de Qt para X11 (como `libxcb-cursor0`), salvo que estuvieran instaladas donde se creó.

## Licencia

[MIT](LICENSE). La fuente Inter de `overlay/fonts/` tiene su propia licencia, la [SIL Open Font License](overlay/fonts/LICENSE.txt).
