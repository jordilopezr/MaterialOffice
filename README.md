# MaterialOffice — Material Design 3 for LibreOffice (Linux / GTK3)

![Version](https://img.shields.io/badge/version-0.5.0-0B57D0?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-188038?style=flat-square)
![LibreOffice](https://img.shields.io/badge/LibreOffice-25.2%2B-18A303?style=flat-square)
![GTK3](https://img.shields.io/badge/GTK-3.24%2B-4A86CF?style=flat-square)

**English** | [Español](README.es.md)

**MaterialOffice** modernizes LibreOffice on Linux with a **Material Design 3** aesthetic (Google Blue `#0B57D0` Light / `#A8C7FA` Dark), custom rounded SVG icons, and **Microsoft Office**–inspired Ribbon ergonomics — **without forking LibreOffice in C++**, **without root privileges**, and **without affecting any other GNOME application**.

## Screenshots

| Writer (Light — Home) | Calc (Dark — Home) |
| :---: | :---: |
| ![Writer Light Home](docs/screenshots/writer-light-home.png) | ![Calc Dark Home](docs/screenshots/calc-dark-home.png) |

| Impress (Dark — Home) | Draw (Dark — Home) |
| :---: | :---: |
| ![Impress Dark Home](docs/screenshots/impress-dark-home.png) | ![Draw Dark Home](docs/screenshots/draw-dark-home.png) |

## What's Included (v0.5.0)

1. **Centralized design tokens (`tokens/md3-blue.json`):** single source of truth for both Light and Dark modes.
2. **Isolated GTK3 themes + user-priority (`800`) CSS override:**
   - `MaterialOffice-MD3-Light` and `MaterialOffice-MD3-Dark` built on top of Adwaita (`gtk-contained.css` / `gtk-contained-dark.css`).
   - The `material-office` launcher loads `gtk-3.0/gtk.css` inside an isolated `XDG_CONFIG_HOME` to cleanly override LibreOffice 26.8's internal priority-`600` CSS: pill tabs, floating rounded Ribbon card, soft input fields, slim scrollbars, and tonal active states.
3. **Cross-platform color scheme extension (`MaterialOffice-MD3.oxt`):**
   - Registers **MaterialOffice MD3 Light** and **MaterialOffice MD3 Dark** under `Tools > Options > LibreOffice > Appearance` (with WCAG AAA tonal contrast on selected Calc headers).
   - Enables `NotebookbarColorTransparency = 255` and the **Tabbed (`notebookbar.ui`)** UI for Writer, Calc, Impress, and Draw using `oor:op="fuse"`.
4. **MD3 Rounded SVG icon pack (`MaterialOffice-MD3-Icons.oxt`):**
   - **127 core commands × 3 sizes (`16`, `24`, `32`) × 2 modes** (`materialoffice_md3_svg` and `materialoffice_md3_dark_svg`), overlaid **locally** onto the system's `colibre_svg` / `colibre_dark_svg` archives (4,500+ icons covered).
5. **Microsoft Office–inspired Notebookbar ergonomics (Writer, Calc, Impress, and Draw):**
   - Cleanly patches your installed `notebookbar.ui` files at build time and loads them in userspace via a lightweight symlink shadow (`~/.local/share/material-office/lo-share/` passed as `-env:BRAND_SHARE_SUBDIR=<relpath>`).
   - **Writer:** *Borders* next to *Shading*, *Editing* (*Find*, *Select All*, *Spelling*, *Comment*), and *Header & Footer* on *Layout*.
   - **Calc:** *Editing* (*AutoSum*, *Sort*, *AutoFilter*, *Find*, *Clear Formatting*), *Sheet Tools* (*Freeze Panes*, *Pivot Table*, *Chart*, *Comment*), and *Sheet Options* on *Layout*.
   - **Impress:** compact *Insert & Draw* (2×3 icon grid) + *Present* visible without `>>` overflow; *Slide Design* and *Slide Views* on *Layout*.
   - **Draw:** *Shapes & Insert* + *Arrange* on *Home*; *Canvas & Zoom* on *Layout*.
6. **Isolated launcher with auto-sync (`material-office`):**
   - Automatically follows GNOME's Light/Dark preference (`gsettings`) or accepts `--light` / `--dark` / `--auto` in any position before `--`.
   - Atomically syncs `CurrentColorScheme`, `LibreOfficeTheme`, `ApplicationAppearance`, and `SymbolStyle` in `registrymodifications.xcu` when LibreOffice is not running (creating a one-time `.materialoffice.bak` backup).
7. **100% reversible installer and uninstaller (`install.sh` / `uninstall.sh`)** with automatic cleanup of legacy *LibreTheme* installations.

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

Download `MaterialOffice-v0.5.0.tar.gz` and `SHA256SUMS.txt` from the **Releases** page:

```bash
sha256sum -c --ignore-missing SHA256SUMS.txt
tar -xzf MaterialOffice-v0.5.0.tar.gz
cd MaterialOffice-v0.5.0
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

Download `MaterialOffice-MD3-v0.5.0.oxt` from **Releases** and open it in LibreOffice (or run `unopkg add MaterialOffice-MD3-v0.5.0.oxt`). Includes both Light and Dark color schemes and the Tabbed interface without requiring GTK3.

## Installer Options

- `--mode auto|light|dark` — initial mode (default: `auto`).
- `--dry-run` — build and print actions without modifying your user profile.
- `--no-icons` — keep system icons (skip installing `MaterialOffice-MD3-Icons.oxt`).
- `--no-ribbon` — skip patched `notebookbar.ui` overrides.
- `--no-desktop` — skip creating `.desktop` overrides in `~/.local/share/applications`.
- `--no-oxt` — skip registering `.oxt` extensions with `unopkg`.

## Usage

```bash
material-office --light --writer
material-office --calc --dark
material-office --impress --auto     # follows GNOME Light/Dark mode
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
   git tag -a v0.5.0 -m "MaterialOffice v0.5.0"
   git push origin main --tags
   ```

## Roadmap

- [x] **Phase 1 — MD3 Light + Dark base + Auto-sync** (`GTK3` + `ColorSchemes.xcu` + `Common.xcu` + `material-office`).
- [x] **Phase 2 — Material Design 3 Rounded Icons (`.oxt`):** Light & Dark SVG pack overlaid locally on `colibre_svg` / `colibre_dark_svg`.
- [x] **Phase 3 — Microsoft Office–style ergonomics (`.ui`):** key groups and commands in *Home* and *Layout* across Writer, Calc, Impress, and Draw.
- [x] **Public release v0.5.0:** MaterialOffice rebrand, multi-distro detection, `package_release.py`, `quick-install.sh`, CI, and automated GitHub Releases.
- [ ] **LibreOffice Extensions Portal (`extensions.libreoffice.org`):** `MaterialOffice-MD3.oxt` submitted — awaiting review and approval.
- [ ] **v0.6.0 — Dynamic MD3 Color Palettes *(in progress)*:** 5 tonal presets (`blue`, `teal`, `violet`, `green`, `graphite`) switchable via `--palette`, 10 built-in color schemes, and accent-matched SVG icons.
- [ ] **v0.6.0 — Localization (i18n):** native LibreOffice translated tooltips across 100+ languages, localized Ribbon group labels, and bilingual CLI.
- [ ] **v0.6.0 — Flatpak support:** automatic `org.libreoffice.LibreOffice` detection and Flatpak-compatible launcher.
- [ ] **Community packaging:** AUR package (`PKGBUILD`) for Arch/Manjaro.
