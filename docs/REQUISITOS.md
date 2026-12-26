# Requisitos pendientes

Objetivo: dejar el repositorio listo para presentarlo en público, con tests y con un overlay más visual en varias versiones.

Alcance actual: una versión que funcione y se pueda enseñar como portfolio. Lo que queda para después está en "Futuro".

Origen: revisión completa del código del 2026-12-25. **[C]** = fallo comprobado ejecutando el código; **[L]** = detectado leyendo el código, sin ejecutar.

## 1. Fallos que corregir

### Graves

- [ ] **F1. `setup.py` borra carpetas fuera del repositorio.** [L] `ROOT_DIR` es la carpeta *padre* del proyecto, así que el script elimina `../build` y `../dist` enteras, sean de quien sean. No ejecutarlo hasta corregirlo.
- [x] **F2. La app depende de `pyparsing` por error.** [L] `scoreboard.py` hace `from pyparsing import Path` en vez de `from pathlib import Path`. `pyparsing` no está en `requirements.txt`: en una instalación limpia, la app no arranca.
- [x] **F3. Se puede pasar del set 3.** [C] "Siguiente set" no tiene límite: llega al set 5, 6... y los puntos sumados ahí se ven en la app, pero no se guardan ni llegan al overlay.
- [x] **F4. Al abrir la app se pierde el partido.** [C] El arranque borra nombres, colores y puntos. Si la app se cierra en directo, no se puede recuperar el marcador.
- [ ] **F5. El ejecutable no puede funcionar tal como está.** [L] `setup.py` busca `Scoreboard.py` (el archivo es `scoreboard.py`, falla en Linux), no incluye en el paquete los datos (traducciones, estilos, overlay) y exige que la carpeta se llame `Scoreboard`. También copia `overlay/scoreboard_state.json`, que ya no está en git (R3) y no existe en un clon limpio hasta abrir la app.

### Medios

- [x] **F6. Cancelar el selector de colores no cancela.** [C] El color elegido se queda en `ThemeState` aunque se pulse Cancelar.
- [x] **F7. El tema "modern" no se aplica.** [C] `modern.qss` contiene marcadores como `{surface}` que nadie sustituye, y Qt rechaza el archivo entero.
- [x] **F8. El tema inicial se ignora.** [C] Se pide "classic" al arrancar, pero acaba cargándose "modern".
- [x] **F9. Un JSON incompleto impide arrancar.** [C] Con `{}` en el archivo de estado, la app termina con `KeyError`.
- [x] **F10. La escritura del estado no es atómica.** [L] El overlay puede leer el archivo a medio escribir.
- [x] **F11. Errores ocultos.** [L] `FileWriter` captura cualquier excepción y solo hace `print`: si no puede guardar, el usuario no se entera.

### Leves

- [x] **F12.** `get_state()` devuelve una copia superficial: quien la modifica cambia el estado interno. [C]
- [x] **F13.** Los mensajes de error de `apply_theme` muestran `{MODE}` literal (falta la `f`). [C]
- [x] **F14.** El botón "Set anterior" no recibe el color dinámico de "Siguiente set". [L]

## 2. Malas prácticas

- [x] **P1. Lógica mezclada con la interfaz.** Las reglas del partido viven en la ventana, y puntos y set están duplicados entre ventana y `FileWriter`. Sacarlas a una clase sin Qt; es lo que permite probarlas bien.
- [ ] **P2. Código repetido** para local y visitante en casi todos los métodos.
- [ ] **P3. Reglas fijas en el código.** Los 3 sets se repiten en Python, JS y HTML; los puntos de cada set, en `match.py`.
- [ ] **P4. Código muerto.** `folders.py`, `theme/components/button.py`, `theme/tokens.py`, `theme/colors/base_*.py`, `theme/desing/inputs.py`, `theme/language_utils.py`, `scoreboard_state.json` de la raíz e imports sin usar. En `FileWriter.reset_scores`, el modo `scores` solo lo usan los tests. Los colores por `role` (`_setup_roles`, `ThemeState.role_colors`, `theme/colors/roles.py` y las reglas de `classic.qss`) quedan siempre tapados por los colores dinámicos.
- [ ] **P5. Erratas en nombres:** `desing`, `subtrac_visitor`, `proyect_folder`.
- [ ] **P6. Faltan type hints** en gran parte del código; hay `print` en lugar de `logging` y se usa `exec_()`, ya obsoleto.
- [ ] **P7. `setup.py` no es un `setup.py`.** El nombre está reservado por convención para instalar paquetes; renombrar a algo como `build.py`.

## 3. Lo que falta para presentarlo

- [ ] **R1. Licencia.** Sin ella, nadie tiene permiso legal para reutilizar el código.
- [x] **R2. `.gitignore` correcto.** Usar `__pycache__/` en lugar de listar archivos `.pyc` uno a uno; añadir `build/` y `dist/`.
- [x] **R3. Sacar de git el estado del partido.** `overlay/scoreboard_state.json` cambia con cada uso y contiene nombres de equipos reales.
- [x] **R4. `pyproject.toml`** con ruff y pytest. Las dependencias siguen en `requirements*.txt`: declarar el proyecto como paquete espera a F1 y P7, porque instalarlo ejecutaría el `setup.py` actual.
- [x] **R5. Versiones coherentes.** El README pide Python 3.10+, el entorno conda `scoreboard` tiene 3.9, y su PySide6 (6.8.1.1) no coincide con `requirements.txt` (6.10.1).
- [ ] **R6. README con capturas o GIF** de la app y del overlay en OBS, y versión en inglés si se busca más público.
- [ ] **R7. Integración continua** en GitHub Actions: ruff y pytest en cada push.
- [x] **R8. Selector de idioma en el menú.** Las traducciones existen, pero la interfaz no permite cambiar de idioma.
- [ ] **R11. Mejorar el aspecto de la ventana.** Puntos y número de set grandes y centrados, texto legible sobre cualquier color de botón y botones centrados bajo su título.
- [ ] **R9. `docs/ARCHITECTURE.md`** con el mapa del proyecto.
- [ ] **R10. Aclarar el deporte.** El README dice pelota vasca y `CLAUDE.md` dice voleibol.

## 4. Tests

- [x] **T1. Estado (`FileWriter`):** carga, guardado, valores por defecto, JSON corrupto o incompleto, tildes y eñes.
- [x] **T2. Reglas del partido:** límites de 0 y máximo, cambio de set en ambos extremos, conservación de puntos al volver a un set, reinicio.
- [x] **T3. Traducciones:** `es.json` y `en.json` tienen las mismas claves; clave inexistente devuelve el valor por defecto.
- [x] **T4. Tema:** modos y estilos válidos e inválidos; ningún `.qss` llega a Qt con marcadores sin sustituir.
- [x] **T5. Interfaz:** los botones actualizan pantalla y archivo; Cancelar no cambia colores.
- [ ] **T6. Regresión:** un test por cada fallo F2–F14 que se corrija, escrito antes del arreglo.

## 5. Overlay más visual y con versiones

- [ ] **O1. Conectar el estilo.** El JSON ya tiene un campo `style`, pero el overlay lo ignora: carga siempre `pelota.css`.
- [ ] **O2. Rehacer la estructura HTML** para que un mismo HTML sirva a todos los diseños. `modern.css` está escrito para otra estructura y hoy no se usa.
- [ ] **O3. Varios diseños.** Propuesta inicial:
  - **Clásico:** la tabla actual, pulida.
  - **Compacto:** barra pequeña para una esquina, con set actual y sets anteriores en pequeño.
  - **Televisión:** franja inferior ancha, con nombres grandes y animación al puntuar.
  - **Frontón:** estética propia de la pelota vasca.
- [ ] **O4. Elegir el diseño desde la app** y verlo cambiar en OBS sin recargar.
- [ ] **O5. Resaltar el set en juego.** El set actual ya está en el JSON (`current_set`).
- [ ] **O6. Texto legible con cualquier color.** Ahora es siempre negro, incluso sobre colores oscuros.
- [ ] **O7. Nombres largos** sin romper el diseño.
- [ ] **O8. Fuente incluida en el proyecto.** Se pide "Inter", pero no se distribuye: cada equipo mostrará una distinta.
- [ ] **O9. Página de vista previa** con todos los diseños y datos de ejemplo, útil también para las capturas del README.

## Futuro

Fuera del alcance actual. Se apunta para que las decisiones de ahora no lo impidan.

- [ ] **X1. Reglas configurables.** En pala se juegan dos sets a 15 y, si hay empate, un tercero a 10. La app ya usa esos puntos, pero no se pueden cambiar ni detecta el empate o quién gana.
- [ ] **X2. Otros deportes.** Fútbol y baloncesto no tienen sets; el tenis sí, pero puntúa de otra forma.
- [ ] **X3. Deportes propios.** Que cada usuario pueda definir el suyo.
- [ ] **X4. Control desde el móvil.** Si llega desde otro hilo (por ejemplo, un servidor web), sus órdenes deben pasar antes por el hilo de Qt, porque `Match` avisa a la ventana directamente.
- [ ] **X5. Control desde un teclado personalizado.**

## Decisiones pendientes

Se toman al llegar a la etapa en que hacen falta:

- Licencia (R1).
- Diseños definitivos del overlay (O3).

## Orden de trabajo

1. **Base:** R2, R3, R4, R5, F2.
2. **Tests y arreglos del estado:** T1, F9, F10, F11, F12.
3. **Reglas del partido fuera de la ventana:** T2, P1, P2, F3.
4. **Recuperar el partido y colores:** F4, F6, F14, T5.
5. **Temas, idioma y aspecto de la ventana:** primero T3, T4, F7, F8, F13, R8; después R11.
6. **Limpieza:** P3, P4, P5, P6.
7. **Overlay, base común:** O1, O2, O5.
8. **Overlay, diseños:** O3, O4, O6, O7, O8, O9.
9. **Ejecutable:** F1, F5, P7.
10. **Presentación:** R1, R6, R7, R9, R10.
