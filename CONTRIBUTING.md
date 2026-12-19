# Contribuir a MaterialOffice

¡Gracias por ayudar a mejorar **MaterialOffice**!

## Requisitos de desarrollo

- Linux con LibreOffice `25.2+` (Writer, Calc, Impress, Draw y estilo de iconos `colibre`)
- Python `3.10+` (solo librería estándar para compilar)
- `python3-gi` y `gir1.2-gtk-3.0` (para validar CSS con `Gtk.CssProvider` en `verify.py`)

## Flujo de trabajo

1. **Ajustar colores o tokens:** edita [`tokens/md3-blue.json`](tokens/md3-blue.json). Es la única fuente de verdad para GTK3, el override prioridad `800`, `ColorSchemes.xcu` y la paleta SVG.
2. **Añadir o editar iconos MD3:** edita [`scripts/icons_catalog.py`](scripts/icons_catalog.py) usando la retícula óptica `24×24` con trazo redondeado (`1.85px`). Los tres tamaños (`16`, `24`, `32`) y los modos claro/oscuro se generan automáticamente.
3. **Ajustar la Ribbon estilo Office:** edita [`scripts/build_notebookbar.py`](scripts/build_notebookbar.py). Todo widget nuevo debe usar un ID único con prefijo `mo_`.
4. **Compilar y verificar antes de abrir un PR:**
   ```bash
   python3 scripts/build.py
   python3 scripts/verify.py
   ```
   Asegúrate de que termine con `ALL CHECKS PASSED`.
5. **Probar sin tocar tu usuario:**
   ```bash
   ./install.sh --dry-run
   python3 scripts/package_release.py --skip-build
   ```

## Notas sobre licencias

No subas archivos binarios ni iconos extraídos de `/usr/lib/libreoffice` (`images_colibre_svg.zip`, etc.). MaterialOffice siempre se superpone localmente en el equipo del usuario durante `./install.sh`.
