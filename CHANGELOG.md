# Changelog

Todos los cambios relevantes de **MaterialOffice** se documentan en este archivo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Versionado Semántico](https://semver.org/lang/es/).

## [0.6.0] - 2026-12-23

### Añadido
- **5 paletas dinámicas Material Design 3** en `tokens/`: `blue` (Google Blue, predeterminada), `teal`, `violet`, `green` y `graphite`, todas con variantes Light y Dark verificadas con contraste WCAG >= 4.5:1 (`scripts/palettes.py`).
- **10 esquemas de color integrados** en `MaterialOffice-MD3.oxt` (5 paletas × Claro/Oscuro), manteniendo `MaterialOffice MD3 Light/Dark` como nombres retrocompatibles para `blue`.
- **10 iconsets SVG coordinados** (`5 paletas × Claro/Oscuro`, 127 comandos × 3 tamaños) empaquetados localmente en `MaterialOffice-MD3-Icons.oxt`, con `icon_style` propio por paleta para que los iconos cambien siempre con el color elegido.
- **Sincronización bidireccional (*2-way sync*)** en `scripts/sync_profile.py` (`--detect-scheme`, `--print-scheme`, `--check-needed`) y `material-office` (`last-synced-scheme`): respeta cualquier cambio realizado en *Herramientas > Opciones > LibreOffice > Apariencia*.
- **Recarga automática al pulsar «Reiniciar ahora» (`exit 81`/`79`):** `material-office` ejecuta `soffice.bin` directamente en instalaciones nativas para interceptar el reinicio interno y recargar GTK3, `XDG_CONFIG_HOME` e iconos SVG con la nueva paleta.
- **Espera segura al cierre y aviso multi-ventana:** espera hasta 2 s si `soffice.bin` está cerrándose antes de omitir el sync e imprime un aviso bilingüe (EN/ES) si otra ventana de LibreOffice sigue abierta.
- **Cambio de paleta en tiempo de ejecución** mediante `--palette blue|teal|violet|green|graphite` y `--list-palettes` en `material-office` y `install.sh` (aislando los overrides CSS en `overrides/<paleta>/<modo>.css` y `xdg-<paleta>-<modo>`).
- **Localización (i18n):**
  - Se omiten los `tooltip-text` fijos en inglés en los botones `mo_*` de `notebookbar.ui` para que LibreOffice traduzca automáticamente todos los comandos a **100+ idiomas**.
  - Diccionario `i18n/labels.json` + helper `scripts/i18n.py` para los **12 títulos de grupo nuevos de la Ribbon** en 6 idiomas (`en`, `es`, `pt`, `fr`, `de`, `it`), con detección automática desde `ooLocale` en `registrymodifications.xcu` o variables `LC_*`/`LANG` (`--lang auto|en|es|pt|fr|de|it`).
  - **CLI bilingüe (EN/ES)** en `install.sh`, `uninstall.sh`, `material-office-launch` y `quick-install.sh`.
- **Soporte para LibreOffice Flatpak (`org.libreoffice.LibreOffice`):**
  - Detección automática en `scripts/lo_paths.py` y flag `--runtime auto|native|flatpak` en `build.py`, `setup_lo_share.py`, `install.sh` y `material-office`.
  - Shadow `BRAND_SHARE_SUBDIR` específico para Flatpak (`lo-share-flatpak` apuntando a `/app/libreoffice/share/...`).
  - Overrides de permisos persistentes (`xdg-data/themes:ro`, `xdg-data/material-office:ro`), instalación/desinstalación de `.oxt` vía `flatpak run --command=/app/libreoffice/program/unopkg`, CSS GTK3 dentro del perfil de la app Flatpak y limpieza limpia en `uninstall.sh`.
- **Galería de las 10 capturas Light y Dark** de todas las paletas MD3 en `docs/screenshots/`, `README.md` y `README.es.md`.

## [0.5.0] - 2026-12-19

### Cambiado
- **Rebranding completo a MaterialOffice** (anteriormente llamado *LibreTheme* durante el prototipado): extensiones `org.materialoffice.md3` y `org.materialoffice.md3.icons`, temas GTK3 `MaterialOffice-MD3-Light` / `MaterialOffice-MD3-Dark`, launcher aislado `material-office`, y rutas XDG `~/.config/material-office` y `~/.local/share/material-office`.
- **Migración automática desde instalaciones previas:** `install.sh` y `uninstall.sh` detectan y limpian residuos legacy sin sobrescribir respaldos reales del usuario.
- **Detección multi-distro de LibreOffice (`scripts/lo_paths.py`):** soporte automático para `/usr/lib/libreoffice` (Debian/Ubuntu/Arch), `/usr/lib64/libreoffice` (Fedora/RHEL/openSUSE), `/usr/share/libreoffice`, `/usr/local/lib/libreoffice` y `/opt/libreoffice*`.
- Compactación del grupo *Insert & Draw* en *Impress → Home* (cuadrícula 2×3 de iconos) para mostrar *Present* sin menú de desbordamiento `>>`.

### Añadido
- **LibreOffice Draw** con ergonomía estilo Visio/Office: grupos *Shapes & Insert* y *Arrange* en *Home*, y *Canvas & Zoom* en *Layout*.
- **Empaquetado de releases (`scripts/package_release.py`):** genera `MaterialOffice-v0.5.0.tar.gz`, `MaterialOffice-MD3-v0.5.0.oxt` y `SHA256SUMS.txt` de forma reproducible.
- **Instalador rápido en 1 línea (`scripts/quick-install.sh`)** con verificación SHA-256.
- Workflows de **GitHub Actions** (`ci.yml` y `release.yml`) para validación y publicación automática en tags `v*`.
- Documentación abierta: `LICENSE` (MIT), `CONTRIBUTING.md`, `CHANGELOG.md` y capturas reales en `docs/screenshots/`.

## [0.4.x] - 2026-12-19

### Añadido
- Ergonomía estilo Microsoft Office en **Writer**, **Calc** e **Impress** mediante parches limpios a `notebookbar.ui` cargados con `-env:BRAND_SHARE_SUBDIR=<relpath>` sobre un *shadow* ligero de symlinks en espacio de usuario (`scripts/setup_lo_share.py`).

## [0.3.x] - 2026-12-19

### Añadido
- Pack de iconos **Material Design 3 Rounded SVG** (`127` comandos × `3` tamaños × `2` modos = `762` SVGs) superpuesto localmente sobre `colibre_svg` / `colibre_dark_svg` del sistema (>4.500 iconos totales).

## [0.2.x] - 2026-12-19

### Añadido
- Sincronización automática y atómica del perfil (`scripts/sync_profile.py`) para `CurrentColorScheme`, `LibreOfficeTheme`, `ApplicationAppearance` y `SymbolStyle` con respaldo único `.bak`.

## [0.1.0] - 2026-12-19

### Añadido
- Base visual **Material Design 3** (Google Blue `#0B57D0` Light / `#A8C7FA` Dark): `tokens/md3-blue.json`, temas GTK 3.24 sobre Adwaita, override aislado a prioridad usuario `800` y extensión `.oxt` con `ColorSchemes.xcu`, `ToolbarMode.xcu` y `Common.xcu`.
- Contraste tonal WCAG AAA en los encabezados seleccionados de Calc (`CalcCellFocus`).
