# Traducciones

Los textos de la aplicación están en esta carpeta, en un archivo JSON por idioma: `es.json` (español) y `en.json` (inglés). El nombre del archivo es el código del idioma.

## Añadir un idioma

1. Copia `en.json` con el código del idioma nuevo, por ejemplo `fr.json`.
2. En `language_name`, escribe el nombre que saldrá en el menú, por ejemplo `"Français"`.
3. Traduce los demás valores, pero no las claves.
4. Reinicia la aplicación y elígelo en **Opciones > Idioma**. La elección se recuerda.
5. Ejecuta `pytest tests/theme/test_language_manager.py`: comprueba que todos los idiomas tienen las mismas claves y ningún texto vacío.

No hay que cambiar código: la aplicación carga todos los JSON de la carpeta.

## Claves

El código pide cada texto como `categoría.clave`, por ejemplo `menu.dark`.

| Categoría | Textos |
|---|---|
| `menu` | Menú de opciones |
| `scoreboard` | Ventana principal y avisos de la barra de estado |
| `designs` | Nombres de los diseños del overlay |
| `new_match` | Confirmación de partido nuevo |
| `color_picker` | Selector de colores |

En `designs`, cada clave es el nombre de un archivo de `overlay/styles/`, sin `.css`. Un diseño sin traducción aparece en el menú con el nombre de su archivo.

## Añadir un texto

1. Añade la clave a **todos** los archivos JSON.
2. Úsala en el código con `language_manager.get("categoría.clave", "Default text")`. El segundo valor, en inglés, se muestra si falta la traducción.

Los textos fijos se ponen en:

- **Ventana principal:** `retranslate()`, en `gui_files/scoreboard_ui.py`.
- **Selector de colores:** `gui_files/color_selector_wrapper.py`. No edites `ui_color_selector.py`: lo genera Qt Designer y perderías los cambios.
