# 002. El overlay va junto al ejecutable
Fecha: 2026-12-26 · Estado: aceptada

## Contexto
OBS lee la carpeta `overlay` y la app escribe en ella el marcador. Al crear el ejecutable hay que decidir dónde queda esa carpeta.

## Opciones consideradas
- **Junto al ejecutable:** es fácil de encontrar desde OBS y de añadirle diseños, y todos los datos quedan en una sola carpeta. Falla si la app está en una carpeta sin permiso de escritura.
- **En la carpeta de usuario:** siempre se puede escribir, pero queda más escondida y hay que copiarla y actualizarla.

## Decisión
En el ejecutable, `overlay` va junto a él y no en la carpeta de usuario.

## Consecuencias
La app tiene que estar en una carpeta con permiso de escritura.
