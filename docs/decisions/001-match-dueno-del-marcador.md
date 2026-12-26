# 001. El marcador vive en una clase `Match` que avisa de los cambios
Fecha: 2026-12-26 · Estado: aceptada

## Contexto
Los puntos y las reglas estaban repartidos entre la ventana y `FileWriter`, y podían discrepar: al pasar del set 3, los puntos se perdían. En el futuro se quiere controlar el marcador desde un móvil o un teclado y añadir otros deportes. Ahora el objetivo es una versión que funcione para el portfolio.

## Criterios
Sencillez, facilidad para cambiarlo después y facilidad para probarlo. Privacidad: sin diferencias, todo se queda en el equipo.

## Opciones consideradas
- **A. `Match` avisa de los cambios** (planteamiento de Xabier: una clase aparte que usen la ventana y el móvil): no depende de Qt ni de archivos; exige montar el aviso.
- **B. `Match` guarda directamente**: fácil de seguir, pero une reglas y archivo, y no resuelve cómo se entera la ventana.
- **C. Reglas dentro de `FileWriter`**: pocos cambios ahora, pero mezcla responsabilidades y se complica con cada deporte.

## Decisión
Opción A: "que `Match` avise, así luego añado el móvil sin tocarla".

## Consecuencias
Las reglas se prueban sin ventana ni archivos, y se pueden añadir controles sin tocar `Match`. A cambio, el flujo es menos directo: hay que mirar quién recibe los avisos. Los demás deportes no quedan resueltos; tendrán su propia decisión.
