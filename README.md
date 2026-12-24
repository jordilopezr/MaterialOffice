# MaterialOffice — Material Design 3 for LibreOffice (Linux / GTK3)

![Version](https://img.shields.io/badge/version-0.6.0-0B57D0?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-188038?style=flat-square)
![LibreOffice](https://img.shields.io/badge/LibreOffice-25.2%2B-18A303?style=flat-square)
![GTK3](https://img.shields.io/badge/GTK-3.24%2B-4A86CF?style=flat-square)

**English** | [Español](README.es.md)

**MaterialOffice** modernizes LibreOffice on Linux with a **Material Design 3** aesthetic (Google Blue `#0B57D0` Light / `#A8C7FA` Dark), custom rounded SVG icons, and **Microsoft Office**–inspired Ribbon ergonomics — **without forking LibreOffice in C++**, **without root privileges**, and **without affecting any other GNOME application**.

## Screenshots

### Suite Overview

| Writer (Light — Home) | Calc (Dark — Home) |
| :---: | :---: |
| ![Writer Light Home](docs/screenshots/writer-light-home.png) | ![Calc Dark Home](docs/screenshots/calc-dark-home.png) |

| Impress (Dark — Home) | Draw (Dark — Home) |
| :---: | :---: |
| ![Impress Dark Home](docs/screenshots/impress-dark-home.png) | ![Draw Dark Home](docs/screenshots/draw-dark-home.png) |

### MD3 Color Palettes (Light & Dark)

| Palette | Light | Dark |
| :---: | :---: | :---: |
| **Blue** (`--palette blue`) | ![Blue Light](docs/screenshots/palette-blue-light.png) | ![Blue Dark](docs/screenshots/palette-blue-dark.png) |
| **Teal** (`--palette teal`) | ![Teal Light](docs/screenshots/palette-teal-light.png) | ![Teal Dark](docs/screenshots/palette-teal-dark.png) |
| **Violet** (`--palette violet`) | ![Violet Light](docs/screenshots/palette-violet-light.png) | ![Violet Dark](docs/screenshots/palette-violet-dark.png) |
| **Green** (`--palette green`) | ![Green Light](docs/screenshots/palette-green-light.png) | ![Green Dark](docs/screenshots/palette-green-dark.png) |
| **Graphite** (`--palette graphite`) | ![Graphite Light](docs/screenshots/palette-graphite-light.png) | ![Graphite Dark](docs/screenshots/palette-graphite-dark.png) |

## What's Included (v0.6.0)

1. **5 Dynamic Material Design 3 palettes (`tokens/md3-*.json`):** single source of truth for Light and Dark modes, switchable anytime via `--palette`:

   | Palette | `--palette` key | Light Accent | Dark Accent |
   | :--- | :--- | :---: | :---: |
   | Blue (default) | `blue` | `#0B57D0` | `#A8C7FA` |
   | Teal | `teal` | `#006A6A` | `#6AD8D6` |
   | Violet | `violet` | `#6750A4` | `#D0BCFF` |
   | Green | `green` | `#146C2E` | `#6DD58C` |
   | Graphite | `graphite` | `#444746` | `#C4C7C5` |

2. **Isolated GTK3 themes + user-priority (`800`) CSS override:**
   - 10 `MaterialOffice-MD3-*` themes (5 palettes × Light/Dark) built on top of Adwaita (`gtk-contained.css` / `gtk-contained-dark.css`).
   - The `material-office` launcher loads `overrides/<palette>/<mode>.css` inside an isolated `XDG_CONFIG_HOME` (`xdg-<palette>-<mode>`) on native installs — or inside the app-scoped Flatpak config — to cleanly override LibreOffice 26.8's internal priority-`600` CSS without affecting other GNOME apps.
3. **Cross-platform color scheme extension (`MaterialOffice-MD3.oxt`):**
   - Registers all **10 color schemes** (5 palettes × Light/Dark) under `Tools > Options > LibreOffice > Appearance` (with WCAG AA/AAA tonal contrast on buttons and selected Calc headers).
   - Enables `NotebookbarColorTransparency = 255` and the **Tabbed (`notebookbar.ui`)** UI for Writer, Calc, Impress, and Draw using `oor:op="fuse"`.
4. **MD3 Rounded SVG icon pack (`MaterialOffice-MD3-Icons.oxt`):**
   - **127 core commands × 3 sizes (`16`, `24`, `32`) × 5 palettes × Light/Dark = 10 accent-matched iconsets**, overlaid **locally** onto the system's `colibre_svg` / `colibre_dark_svg` archives (4,500+ icons covered) so switching palettes updates GTK3, canvas, and SVG icon accents together.
5. **Microsoft Office–inspired Notebookbar ergonomics (Writer, Calc, Impress, and Draw):**
   - Cleanly patches your installed `notebookbar.ui` files at build time and loads them in userspace via a lightweight symlink shadow (`~/.local/share/material-office/lo-share/` passed as `-env:BRAND_SHARE_SUBDIR=<relpath>`).
   - **Writer:** *Borders* next to *Shading*, *Editing* (*Find*, *Select All*, *Spelling*, *Comment*), and *Header & Footer* on *Layout*.
   - **Calc:** *Editing* (*AutoSum*, *Sort*, *AutoFilter*, *Find*, *Clear Formatting*), *Sheet Tools* (*Freeze Panes*, *Pivot Table*, *Chart*, *Comment*), and *Sheet Options* on *Layout*.
   - **Impress:** compact *Insert & Draw* (2×3 icon grid) + *Present* visible without `>>` overflow; *Slide Design* and *Slide Views* on *Layout*.
   - **Draw:** *Shapes & Insert* + *Arrange* on *Home*; *Canvas & Zoom* on *Layout*.
6. **Localization (i18n):**
   - Custom Ribbon buttons omit hardcoded `tooltip-text`, letting **LibreOffice translate every command natively into 100+ languages**.
   - The 12 custom Ribbon group labels ship in **6 languages** (`en`, `es`, `pt`, `fr`, `de`, `it` via `i18n/labels.json`), auto-detected from LibreOffice's `ooLocale` or `LC_*`/`LANG` (`--lang auto|en|es|pt|fr|de|it`).
   - Bilingual **English / Spanish** CLI messages across all scripts.
7. **Native + Flatpak runtime support (`org.libreoffice.LibreOffice`):**
   - Automatically detects native installs or Flatpak (`--runtime auto|native|flatpak`), builds an app-sandboxed `BRAND_SHARE_SUBDIR` shadow targeting `/app/libreoffice`, and manages Flatpak `.oxt` extensions, filesystem overrides, and `.desktop` entries.
8. **Isolated launcher with 2-way Appearance sync (`material-office`):**
   - Automatically follows GNOME's Light/Dark preference (`gsettings`) or accepts `--light` / `--dark` / `--auto` and `--palette` in any position before `--`.
   - **2-way sync + seamless "Restart Now":** changing the scheme inside `Tools > Options > LibreOffice > Appearance` and clicking **Restart Now** automatically reloads the GTK3 theme, Ribbon accents, and matching SVG iconset without touching the terminal.
   - Atomically syncs `CurrentColorScheme`, `LibreOfficeTheme`, `ApplicationAppearance`, and `SymbolStyle` in `registrymodifications.xcu` (waiting briefly for a closing `soffice.bin` and printing a clear warning if another LibreOffice window is still open; creates a one-time `.materialoffice.bak` backup).
9. **100% reversible installer and uninstaller (`install.sh` / `uninstall.sh`)** with automatic cleanup of legacy *LibreTheme* and Flatpak overrides.

## Requirements & Compatibility

- **LibreOffice `25.2+`** (tested on `26.8.3.1` with `libvclplug_gtk3lo.so`)
- **GTK `3.24+`** and **Python `3.10+`** (standard library only for builds)
- Automatic multi-distro detection: Debian/Ubuntu/Arch (`/usr/lib/libreoffice`), Fedora/RHEL/openSUSE (`/usr/lib64/libreoffice`), `/usr/local/lib/libreoffice`, and `/opt/libreoffice*`.

> **Note on distribution and licensing:** MaterialOffice's own source files (scripts, tokens, CSS, documentation, and custom SVGs) are licensed under the **MIT** License. The installer builds `MaterialOffice-MD3-Icons.oxt` and the patched `notebookbar.ui` files **locally on your machine** from your installed LibreOffice, guaranteeing exact version compatibility and ensuring **upstream Colibre assets are never redistributed**.

## Installation

Close LibreOffice before installing.

### Option 1 — One-line quick installer (Linux)

```bash
curl -fsSL https://raw.githubusercontent.com/jordilopezr/MaterialOffice/main/scripts/quick-install.sh | bash
```

### Option 2 — Release `.tar.gz` from GitHub Releases

Download `MaterialOffice-v0.6.0.tar.gz` and `SHA256SUMS.txt` from the **Releases** page:

```bash
sha256sum -c --ignore-missing SHA256SUMS.txt
tar -xzf MaterialOffice-v0.6.0.tar.gz
cd MaterialOffice-v0.6.0
./install.sh --dry-run   # optional dry run
./install.sh
```

### Option 3 — Clone the repository

```bash
git clone https://github.com/jordilopezr/MaterialOffice.git
cd MaterialOffice
./install.sh
```

### Option 4 — Color palette only (cross-platform: Linux / Windows / macOS)

Download `MaterialOffice-MD3-v0.6.0.oxt` from **Releases** and open it in LibreOffice (or run `unopkg add MaterialOffice-MD3-v0.6.0.oxt`). Includes all 10 Light and Dark color schemes (5 palettes) and the Tabbed interface without requiring GTK3.

## Installer Options

- `--mode auto|light|dark` — initial mode (default: `auto`).
- `--palette blue|teal|violet|green|graphite` — default MD3 palette & SVG icon accent (default: `blue`).
- `--lang auto|en|es|pt|fr|de|it` — language for custom Ribbon group labels (default: `auto`).
- `--runtime auto|native|flatpak` — target LibreOffice installation (default: `auto`).
- `--list-palettes` — list available MD3 palettes and exit.
- `--dry-run` — build and print actions without modifying your user profile.
- `--no-icons` — keep system icons (skip installing `MaterialOffice-MD3-Icons.oxt`).
- `--no-ribbon` — skip patched `notebookbar.ui` overrides.
- `--no-desktop` — skip creating `.desktop` overrides in `~/.local/share/applications`.
- `--no-oxt` — skip registering `.oxt` extensions with `unopkg`.

## Usage

```bash
material-office --light --writer
material-office --calc --dark --palette teal
material-office --impress --auto --palette violet   # follows GNOME Light/Dark mode
material-office --runtime flatpak --dark            # launch Flatpak LibreOffice
material-office --list-palettes
```

- Additional flags: `--no-sync`, `--no-ribbon`, `--print-env`, `--help-material-office`.
- **Optional shell shortcut:** add `alias libreoffice="$HOME/.local/bin/material-office"` to your `~/.bashrc`.
- **If your profile still shows the classic toolbar:** switch once via **View > User Interface > Tabbed**.

## Uninstallation

```bash
./uninstall.sh
```

Removes `.oxt` extensions, GTK3 themes, launcher, configuration, and Notebookbar shadow, and restores your original `.desktop` entries (while keeping the one-time `registrymodifications.xcu.materialoffice.bak` backup).

## Development & Release Packaging (Maintainers)

```bash
# Build and run the full verification suite
python3 scripts/build.py
python3 scripts/verify.py

# Build dist/release/ (tarball + standalone .oxt + SHA256SUMS.txt)
python3 scripts/package_release.py
```

### Publishing a new release on GitHub

1. Bump `version` in [`tokens/md3-blue.json`](tokens/md3-blue.json), [`src/oxt/description.xml`](src/oxt/description.xml), [`src/oxt-icons/description.xml`](src/oxt-icons/description.xml), and `CHANGELOG.md`.
2. Create and push the tag (GitHub Actions builds, verifies, and publishes the Release automatically):
   ```bash
   git tag -a v0.6.0 -m "MaterialOffice v0.6.0"
   git push origin main --tags
   ```

## Roadmap

- [x] **Phase 1 — MD3 Light + Dark base + Auto-sync** (`GTK3` + `ColorSchemes.xcu` + `Common.xcu` + `material-office`).
- [x] **Phase 2 — Material Design 3 Rounded Icons (`.oxt`):** Light & Dark SVG pack overlaid locally on `colibre_svg` / `colibre_dark_svg`.
- [x] **Phase 3 — Microsoft Office–style ergonomics (`.ui`):** key groups and commands in *Home* and *Layout* across Writer, Calc, Impress, and Draw.
- [x] **Public release v0.5.0:** MaterialOffice rebrand, multi-distro detection, `package_release.py`, `quick-install.sh`, CI, and automated GitHub Releases.
- [ ] **LibreOffice Extensions Portal (`extensions.libreoffice.org`):** `MaterialOffice-MD3.oxt` submitted — awaiting review and approval.
- [x] **v0.6.0 — Dynamic MD3 Color Palettes:** 5 tonal presets (`blue`, `teal`, `violet`, `green`, `graphite`) switchable via `--palette` or in-app Appearance settings, 10 built-in color schemes, 10 accent-matched SVG iconsets, and seamless **Restart Now** reload.
- [x] **v0.6.0 — Localization (i18n):** native LibreOffice translated tooltips across 100+ languages, 6-language Ribbon group labels (`en`, `es`, `pt`, `fr`, `de`, `it`), and bilingual EN/ES CLI.
- [x] **v0.6.0 — Flatpak support:** automatic `org.libreoffice.LibreOffice` detection and Flatpak-compatible launcher/installer/uninstaller.
- [ ] **v0.7.0:** GTK3 `MaterialOffice Settings` GUI, XDG Desktop Portal dark mode + `--seed` Material You accent sync, ~250 MD3 icons, and `.deb` / AUR packaging.
- [ ] **Community packaging:** AUR package (`PKGBUILD`) for Arch/Manjaro.
