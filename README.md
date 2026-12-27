# Scoreboard — Marcador para OBS Studio

[![Tests](https://github.com/XabierEgea/Scoreboard/actions/workflows/tests.yml/badge.svg)](https://github.com/XabierEgea/Scoreboard/actions/workflows/tests.yml)

Aplicación de marcador en tiempo real diseñada para emisiones en **OBS Studio**. Incluye una interfaz de escritorio para controlar la puntuación y un overlay HTML que se actualiza automáticamente en la retransmisión.

> **⚠️ Estado: Beta**
> El proyecto está en desarrollo activo. Actualmente solo está implementado para **pelota vasca** (pala: dos sets a 15 puntos y un tercero a 10). Faltan funcionalidades y puede haber cambios importantes en futuras versiones.

---

## ¿Cómo funciona?

El sistema tiene dos partes que trabajan juntas:

1. **Aplicación de escritorio** (`scoreboard.py`) — Panel de control para gestionar nombres de equipos, puntuaciones y colores.
2. **Overlay HTML** (`overlay/index.html`) — Tabla de puntuación transparente que se añade como fuente en OBS. Se actualiza sola cada 500 ms leyendo el estado que escribe la aplicación.

```
[Aplicación de escritorio]  →  overlay/scoreboard_state.json  →  [Overlay en OBS]
```

---

## Instalación

**Requisitos:** Python 3.11+

```bash
pip install -r requirements.txt
```

Para desarrollar (tests y linter):

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

---

## Uso

### 1. Iniciar la aplicación de escritorio

```bash
python scoreboard.py
```

Desde el panel puedes:
- Escribir el nombre de cada equipo (local y visitante)
- Sumar o restar puntos con los botones `+` / `-`
- Avanzar o retroceder entre los 3 sets con **Siguiente set** / **Set anterior**
- Cambiar los colores de cada equipo desde el menú **Colors**
- Elegir modo (oscuro o claro), estilo e idioma en el menú **Opciones**; se recuerdan entre sesiones
- Poner los puntos a cero con el botón **Reiniciar**, conservando nombres y colores
- Empezar de cero desde **Opciones > Partido nuevo**

Al abrir la aplicación se recupera el último partido, con sus nombres, colores, puntos y set.

### 2. Añadir el overlay en OBS Studio

1. En OBS, en el panel **Fuentes**, haz clic en **+** y selecciona **Navegador**.
2. Marca la opción **Archivo local**.
3. Navega hasta la carpeta del proyecto y selecciona: `overlay/index.html`
4. Ajusta el **ancho** y el **alto** según tu escena (recomendado: 800 × 200).
5. Haz clic en **Aceptar**.

El overlay empezará a mostrar la puntuación en tiempo real. Cada vez que modifiques algo en la aplicación de escritorio, el overlay se actualizará automáticamente en pocos segundos.

> **Nota:** Tanto la aplicación de escritorio como OBS deben estar abiertos a la vez durante la retransmisión.

---

## Diseños del overlay

Se eligen en **Opciones > Diseño del overlay** y OBS cambia al momento. Para verlos todos con datos de ejemplo, abre `overlay/preview.html` en el navegador.

| Diseño | Archivo | Pensado para |
|---|---|---|
| Clásico | `classic.css` | Tabla con todos los sets |
| Compacto | `compact.css` | Una esquina de la pantalla |
| Televisión | `tv.css` | Franja en la parte inferior |
| Frontón | `fronton.css` | Estética de la pelota vasca |

**Crear uno propio:** añade un archivo CSS a `overlay/styles/`, con letras sin tilde, números y guiones en el nombre, y reinicia la aplicación. El HTML es el mismo para todos; `overlay/base.css` explica las variables disponibles.

---

## Crear el ejecutable

Con las dependencias de desarrollo instaladas:

```bash
python build.py
```

El resultado queda en `dist/Scoreboard/` y funciona sin instalar Python. Copia la **carpeta entera** a un sitio donde se pueda escribir, porque el marcador se guarda dentro. En OBS, selecciona el `overlay/index.html` que está junto al ejecutable.

Antes de crearlo o compartirlo, ten en cuenta:

- **Cierra la aplicación** antes de volver a crearlo. Se sustituye `dist/Scoreboard/` entera, con el partido y los diseños que haya dentro.
- **Solo sirve para el sistema en el que se crea:** para Windows hay que crearlo en Windows. En macOS no está preparado.
- **En Linux**, el otro equipo necesita una versión de glibc igual o más nueva que la del equipo donde se creó. Si usa X11, también necesita las bibliotecas de Qt para X11 (como `libxcb-cursor0`), salvo que ya estuvieran instaladas al crearlo.

---

## Estructura del proyecto

```
Scoreboard/
├── scoreboard.py          # Aplicación de escritorio (punto de entrada)
├── match.py               # Reglas y puntos del partido
├── preferences.py         # Modo, estilo e idioma elegidos
├── filewriter.py          # Gestión del estado en JSON
├── build.py               # Crea el ejecutable
├── overlay/
│   ├── index.html         # Overlay para OBS
│   ├── scoreboard_state.json  # Estado compartido (escrito por la app)
│   ├── preview.html       # Vista previa de todos los diseños
│   ├── base.css           # Estilos comunes a todos los diseños
│   ├── fonts/             # Fuente Inter, con su licencia (OFL)
│   ├── js/overlay.js      # Lógica de actualización del overlay
│   └── styles/
│       └── *.css          # Un archivo por diseño
├── theme/                 # Sistema de temas (modo claro/oscuro, estilos)
├── translations/          # Traducciones (es/en)
├── tests/                 # Tests de la aplicación y del overlay
├── docs/                  # Arquitectura, decisiones y requisitos
└── requirements.txt
```

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (en inglés) explica cómo se relacionan las partes.

---

## Deportes soportados

| Deporte | Sets | Puntos por set |
|---|---|---|
| Pelota vasca (pala) | 3 | 15, 15 y 10 |

Se prevé añadir soporte para otros deportes en versiones futuras.

---

## Licencia

[MIT](LICENSE). La fuente Inter, incluida en `overlay/fonts/`, tiene su propia licencia: [SIL Open Font License](overlay/fonts/LICENSE.txt).
