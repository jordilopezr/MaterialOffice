# MaterialOffice — Material Design 3 para LibreOffice (Linux / GTK3)

![Versión](https://img.shields.io/badge/version-0.6.0-0B57D0?style=flat-square)
![Licencia](https://img.shields.io/badge/license-MIT-188038?style=flat-square)
![LibreOffice](https://img.shields.io/badge/LibreOffice-25.2%2B-18A303?style=flat-square)
![GTK3](https://img.shields.io/badge/GTK-3.24%2B-4A86CF?style=flat-square)

[English](README.md) | **Español**

**MaterialOffice** moderniza LibreOffice en Linux con estética **Material Design 3** (Google Blue `#0B57D0` Light / `#A8C7FA` Dark), iconos SVG redondeados propios y ergonomía de Ribbon inspirada en **Microsoft Office** — **sin forkear LibreOffice en C++**, **sin permisos root** y **sin modificar el tema de otras apps de GNOME**.

## Capturas

### Vista general de la suite

| Writer (Light — Home) | Calc (Dark — Home) |
| :---: | :---: |
| ![Writer Light Home](docs/screenshots/writer-light-home.png) | ![Calc Dark Home](docs/screenshots/calc-dark-home.png) |

| Impress (Dark — Home) | Draw (Dark — Home) |
| :---: | :---: |
| ![Impress Dark Home](docs/screenshots/impress-dark-home.png) | ![Draw Dark Home](docs/screenshots/draw-dark-home.png) |

### Paletas MD3 (Claro y Oscuro)

| Paleta | Light | Dark |
| :---: | :---: | :---: |
| **Blue** (`--palette blue`) | ![Blue Light](docs/screenshots/palette-blue-light.png) | ![Blue Dark](docs/screenshots/palette-blue-dark.png) |
| **Teal** (`--palette teal`) | ![Teal Light](docs/screenshots/palette-teal-light.png) | ![Teal Dark](docs/screenshots/palette-teal-dark.png) |
| **Violet** (`--palette violet`) | ![Violet Light](docs/screenshots/palette-violet-light.png) | ![Violet Dark](docs/screenshots/palette-violet-dark.png) |
| **Green** (`--palette green`) | ![Green Light](docs/screenshots/palette-green-light.png) | ![Green Dark](docs/screenshots/palette-green-dark.png) |
| **Graphite** (`--palette graphite`) | ![Graphite Light](docs/screenshots/palette-graphite-light.png) | ![Graphite Dark](docs/screenshots/palette-graphite-dark.png) |

## Qué incluye (v0.6.0)

1. **5 paletas dinámicas Material Design 3 (`tokens/md3-*.json`):** única fuente de verdad para modo claro y oscuro, intercambiables al vuelo con `--palette`:

   | Paleta | Clave `--palette` | Acento Light | Acento Dark |
   | :--- | :--- | :---: | :---: |
   | Blue (predeterminada) | `blue` | `#0B57D0` | `#A8C7FA` |
   | Teal | `teal` | `#006A6A` | `#6AD8D6` |
   | Violet | `violet` | `#6750A4` | `#D0BCFF` |
   | Green | `green` | `#146C2E` | `#6DD58C` |
   | Graphite | `graphite` | `#444746` | `#C4C7C5` |

2. **Temas GTK3 aislados + override prioridad usuario (`800`):**
   - 10 temas `MaterialOffice-MD3-*` (5 paletas × Claro/Oscuro) sobre Adwaita (`gtk-contained.css` / `gtk-contained-dark.css`).
   - El launcher `material-office` inyecta `overrides/<paleta>/<modo>.css` en un `XDG_CONFIG_HOME` aislado (`xdg-<paleta>-<modo>`) en nativo — o dentro del perfil GTK de la app Flatpak — para sobrescribir limpiamente el CSS interno (prioridad `600`) de LibreOffice 26.8 sin afectar a otras apps de GNOME.
3. **Extensión multiplataforma de colores (`MaterialOffice-MD3.oxt`):**
   - Registra los **10 esquemas de color** (5 paletas × Claro/Oscuro) en `Herramientas > Opciones > LibreOffice > Apariencia` (con contraste tonal WCAG AA/AAA en botones y encabezados seleccionados de Calc).
   - Activa `NotebookbarColorTransparency = 255` y la interfaz **En pestañas (`notebookbar.ui`)** para Writer, Calc, Impress y Draw usando `oor:op="fuse"`.
4. **Pack de iconos MD3 Rounded (`MaterialOffice-MD3-Icons.oxt`):**
   - **127 comandos × 3 tamaños (`16`, `24`, `32`) × 5 paletas × Claro/Oscuro = 10 iconsets coordinados**, superpuestos **localmente** sobre `colibre_svg` / `colibre_dark_svg` del sistema (>4.500 iconos cubiertos) para que cambiar de paleta actualice juntos GTK3, el lienzo y los acentos de los iconos SVG.
5. **Notebookbar con ergonomía Microsoft Office (Writer, Calc, Impress y Draw):**
   - Parchea en build las `notebookbar.ui` del sistema y las carga en espacio de usuario mediante un *shadow* ligero de symlinks (`~/.local/share/material-office/lo-share/` + `-env:BRAND_SHARE_SUBDIR=<relpath>`).
   - **Writer:** *Bordes* junto a *Sombreado*, *Editing* (*Buscar*, *Seleccionar todo*, *Ortografía*, *Comentario*) y *Header & Footer* en *Layout*.
   - **Calc:** *Editing* (*AutoSum*, *Ordenar*, *AutoFiltro*, *Buscar*, *Limpiar*), *Sheet Tools* (*Inmovilizar paneles*, *Tabla dinámica*, *Gráfico*, *Comentario*) y *Sheet Options* en *Layout*.
   - **Impress:** *Insert & Draw* compacto (cuadrícula 2×3) + *Present* visibles sin `>>`; *Slide Design* y *Slide Views* en *Layout*.
   - **Draw:** *Shapes & Insert* + *Arrange* en *Home*; *Canvas & Zoom* en *Layout*.
6. **Localización (i18n):**
   - Los botones añadidos en la Ribbon omiten `tooltip-text` fijo para que **LibreOffice traduzca cada comando nativamente a 100+ idiomas**.
   - Los 12 títulos de grupo propios se entregan en **6 idiomas** (`en`, `es`, `pt`, `fr`, `de`, `it` en `i18n/labels.json`), detectados automáticamente desde `ooLocale` o `LC_*`/`LANG` (`--lang auto|en|es|pt|fr|de|it`).
   - Mensajes CLI bilingües (**Inglés / Español**) en todos los scripts.
7. **Soporte nativo + Flatpak (`org.libreoffice.LibreOffice`):**
   - Detecta automáticamente instalaciones nativas o Flatpak (`--runtime auto|native|flatpak`), construye un shadow `BRAND_SHARE_SUBDIR` apuntando a `/app/libreoffice` y gestiona extensiones `.oxt`, overrides de permisos y accesos `.desktop` de Flatpak.
8. **Launcher aislado con sincronización bidireccional (*2-way sync*, `material-office`):**
   - Detecta automáticamente el modo claro/oscuro de GNOME (`gsettings`) o acepta `--light` / `--dark` / `--auto` y `--palette` en cualquier orden antes de `--`.
   - **Sync bidireccional + «Reiniciar ahora» transparente:** al cambiar de esquema en `Herramientas > Opciones > LibreOffice > Apariencia` y pulsar **Reiniciar ahora**, recarga automáticamente el tema GTK3, los acentos de la Ribbon y los iconos SVG coordinados sin pasar por la terminal.
   - Sincroniza atómicamente `CurrentColorScheme`, `LibreOfficeTheme`, `ApplicationAppearance` y `SymbolStyle` en `registrymodifications.xcu` (esperando brevemente al cierre de `soffice.bin` y mostrando un aviso claro si queda otra ventana abierta; crea respaldo único `.materialoffice.bak`).
9. **Instalador y desinstalador 100% reversibles (`install.sh` / `uninstall.sh`)** con limpieza automática de instalaciones previas legacy (*LibreTheme*) y overrides de Flatpak.

## Requisitos y compatibilidad

- **LibreOffice `25.2+`** (probado en `26.8.3.1` con `libvclplug_gtk3lo.so`)
- **GTK `3.24+`** y **Python `3.10+`** (solo librería estándar para compilar)
- Detección automática multi-distro: Debian/Ubuntu/Arch (`/usr/lib/libreoffice`), Fedora/RHEL/openSUSE (`/usr/lib64/libreoffice`), `/usr/local/lib/libreoffice` y `/opt/libreoffice*`.

> **Nota sobre distribución y licencias:** Los archivos propios de MaterialOffice (scripts, tokens, CSS, documentación y SVGs propios) se publican bajo licencia **MIT**. El instalador construye `MaterialOffice-MD3-Icons.oxt` y los parches de `notebookbar.ui` **en tu máquina** a partir de tu LibreOffice instalado: así se garantiza compatibilidad exacta con tu versión y **no se redistribuyen** archivos ni iconos upstream de Colibre.

## Instalación

Cierra LibreOffice antes de instalar.

### Opción 1 — Instalador rápido en 1 línea (Linux)

```bash
curl -fsSL https://raw.githubusercontent.com/jordilopezr/MaterialOffice/main/scripts/quick-install.sh | bash
```

### Opción 2 — Release `.tar.gz` desde GitHub Releases

Descarga `MaterialOffice-v0.6.0.tar.gz` y `SHA256SUMS.txt` desde la pestaña **Releases**:

```bash
sha256sum -c --ignore-missing SHA256SUMS.txt
tar -xzf MaterialOffice-v0.6.0.tar.gz
cd MaterialOffice-v0.6.0
./install.sh --dry-run   # simulación previa opcional
./install.sh
```

### Opción 3 — Clonar el repositorio

```bash
git clone https://github.com/jordilopezr/MaterialOffice.git
cd MaterialOffice
./install.sh
```

### Opción 4 — Solo paleta de colores (multiplataforma: Linux / Windows / macOS)

Descarga `MaterialOffice-MD3-v0.6.0.oxt` desde **Releases** y ábrelo en LibreOffice (o instálalo con `unopkg add MaterialOffice-MD3-v0.6.0.oxt`). Incluye los 10 esquemas claro y oscuro (5 paletas) y la interfaz en pestañas sin necesitar GTK3.

## Opciones del instalador

- `--mode auto|light|dark` — modo inicial (por defecto: `auto`).
- `--palette blue|teal|violet|green|graphite` — paleta MD3 predeterminada y acento de iconos SVG (por defecto: `blue`).
- `--lang auto|en|es|pt|fr|de|it` — idioma de las etiquetas de grupo de la Ribbon (por defecto: `auto`).
- `--runtime auto|native|flatpak` — instalación de LibreOffice objetivo (por defecto: `auto`).
- `--list-palettes` — muestra las paletas disponibles y sale.
- `--dry-run` — compila y muestra las acciones sin tocar tu perfil.
- `--no-icons` — mantiene los iconos del sistema (no instala `MaterialOffice-MD3-Icons.oxt`).
- `--no-ribbon` — omite los parches de `notebookbar.ui`.
- `--no-desktop` — no crea overrides `.desktop` en `~/.local/share/applications`.
- `--no-oxt` — no registra extensiones con `unopkg`.

## Uso

```bash
material-office --light --writer
material-office --calc --dark --palette teal
material-office --impress --auto --palette violet   # sigue el modo claro/oscuro de GNOME
material-office --runtime flatpak --dark            # abre LibreOffice Flatpak
material-office --list-palettes
```

- Flags adicionales: `--no-sync`, `--no-ribbon`, `--print-env`, `--help-material-office`.
- **Atajo opcional en terminal:** añade `alias libreoffice="$HOME/.local/bin/material-office"` a tu `~/.bashrc`.
- **Si tu perfil ya tenía la barra clásica:** actívala una vez en **Ver > Interfaz de usuario > En pestañas**.

## Desinstalación

```bash
./uninstall.sh
```

Elimina extensiones `.oxt`, temas GTK3, launcher, configuración, shadow de Notebookbar y restaura tus `.desktop` originales (conserva el respaldo único `registrymodifications.xcu.materialoffice.bak`).

## Desarrollo y empaquetado de releases (para maintainers)

```bash
# Compilar y ejecutar la suite completa de verificación
python3 scripts/build.py
python3 scripts/verify.py

# Generar dist/release/ (tarball + .oxt standalone + SHA256SUMS.txt)
python3 scripts/package_release.py
```

### Publicar una nueva versión en GitHub

1. Actualiza `version` en [`tokens/md3-blue.json`](tokens/md3-blue.json), [`src/oxt/description.xml`](src/oxt/description.xml), [`src/oxt-icons/description.xml`](src/oxt-icons/description.xml) y `CHANGELOG.md`.
2. Crea y sube el tag (GitHub Actions compila, verifica y publica el Release automáticamente):
   ```bash
   git tag -a v0.6.0 -m "MaterialOffice v0.6.0"
   git push origin main --tags
   ```

## Hoja de ruta

- [x] **Fase 1 — Base visual MD3 Claro + Oscuro + Auto-sync** (`GTK3` + `ColorSchemes.xcu` + `Common.xcu` + `material-office`).
- [x] **Fase 2 — Iconos Material Design 3 Rounded (`.oxt`):** pack SVG en claro y oscuro superpuesto localmente sobre `colibre_svg` / `colibre_dark_svg`.
- [x] **Fase 3 — Ergonomía tipo Microsoft Office (`.ui`):** grupos y comandos clave en *Home* y *Layout* de Writer, Calc, Impress y Draw.
- [x] **Distribución pública v0.5.0:** rebranding a MaterialOffice, detección multi-distro, `package_release.py`, `quick-install.sh`, CI y Release automático en GitHub Actions.
- [ ] **Portal de Extensiones de LibreOffice (`extensions.libreoffice.org`):** `MaterialOffice-MD3.oxt` enviado — a la espera de revisión y aprobación.
- [x] **v0.6.0 — Paletas dinámicas MD3:** 5 presets tonales (`blue`, `teal`, `violet`, `green`, `graphite`) intercambiables con `--palette` o desde *Apariencia*, 10 esquemas integrados, 10 iconsets SVG coordinados y recarga automática al pulsar **Reiniciar ahora**.
- [x] **v0.6.0 — Localización (i18n):** tooltips nativos traducidos por LibreOffice a más de 100 idiomas, etiquetas de grupo en 6 idiomas (`en`, `es`, `pt`, `fr`, `de`, `it`) y CLI bilingüe EN/ES.
- [x] **v0.6.0 — Soporte Flatpak:** detección automática de `org.libreoffice.LibreOffice` y launcher/instalador/desinstalador compatibles con Flatpak.
- [ ] **v0.7.0:** GUI GTK3 `MaterialOffice Settings`, detección oscura universal vía XDG Portal + acento Material You (`--seed`), ~250 iconos MD3 y empaquetado `.deb` / AUR.
- [ ] **Empaquetado comunitario:** paquete AUR (`PKGBUILD`) para Arch/Manjaro.
