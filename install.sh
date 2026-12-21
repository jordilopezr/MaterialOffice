#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FLATPAK_APP_ID="org.libreoffice.LibreOffice"
MODE="auto"
PALETTE="blue"
LANG_OPT="auto"
RUNTIME="auto"
DRY_RUN=0
INSTALL_OXT=1
INSTALL_ICONS=1
INSTALL_RIBBON=1
INSTALL_DESKTOP=1

is_spanish() {
  if [[ "$LANG_OPT" == "es" ]]; then
    return 0
  elif [[ "$LANG_OPT" == "en" ]]; then
    return 1
  fi
  local loc="${MATERIALOFFICE_LANG:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
  [[ "${loc,,}" == es* ]]
}

usage() {
  if is_spanish; then
    cat <<'EOF'
Uso: ./install.sh [opciones]

Opciones:
  --mode auto|light|dark            Modo inicial del launcher aislado (por defecto: auto)
  --palette NOMBRE                  Paleta MD3 predeterminada: blue, teal, violet, green o graphite
  --lang auto|en|es|pt|fr|de|it     Idioma de etiquetas de grupo en la Ribbon (por defecto: auto)
  --runtime auto|native|flatpak     Entorno LibreOffice objetivo (por defecto: auto)
  --list-palettes                   Lista las paletas MD3 disponibles y sale
  --dry-run                         Compila y muestra las acciones sin modificar tu usuario
  --no-oxt                          No instala las extensiones .oxt con unopkg
  --no-icons                        No instala MaterialOffice-MD3-Icons.oxt (mantiene Colibre)
  --no-ribbon                       No instala los overrides de Notebookbar estilo Office
  --no-desktop                      No crea overrides .desktop en ~/.local/share/applications
  -h, --help                        Muestra esta ayuda
EOF
  else
    cat <<'EOF'
Usage: ./install.sh [options]

Options:
  --mode auto|light|dark            Initial mode for the isolated launcher (default: auto)
  --palette NAME                    Default MD3 palette: blue, teal, violet, green, or graphite
  --lang auto|en|es|pt|fr|de|it     Language for custom Ribbon group labels (default: auto)
  --runtime auto|native|flatpak     Target LibreOffice runtime (default: auto)
  --list-palettes                   List available MD3 palettes and exit
  --dry-run                         Build and print actions without modifying your user profile
  --no-oxt                          Skip installing .oxt extensions via unopkg
  --no-icons                        Skip MaterialOffice-MD3-Icons.oxt (keep system Colibre)
  --no-ribbon                       Skip Office-style Notebookbar overrides
  --no-desktop                      Skip creating .desktop overrides in ~/.local/share/applications
  -h, --help                        Show this help message
EOF
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)
      [[ $# -lt 2 ]] && { echo "Error: --mode requires auto|light|dark" >&2; exit 1; }
      MODE="$2"; shift 2 ;;
    --mode=*)
      MODE="${1#*=}"; shift ;;
    --palette)
      [[ $# -lt 2 ]] && { echo "Error: --palette requires blue|teal|violet|green|graphite" >&2; exit 1; }
      PALETTE="$2"; shift 2 ;;
    --palette=*)
      PALETTE="${1#*=}"; shift ;;
    --lang)
      [[ $# -lt 2 ]] && { echo "Error: --lang requires auto|en|es|pt|fr|de|it" >&2; exit 1; }
      LANG_OPT="$2"; shift 2 ;;
    --lang=*)
      LANG_OPT="${1#*=}"; shift ;;
    --runtime)
      [[ $# -lt 2 ]] && { echo "Error: --runtime requires auto|native|flatpak" >&2; exit 1; }
      RUNTIME="$2"; shift 2 ;;
    --runtime=*)
      RUNTIME="${1#*=}"; shift ;;
    --list-palettes)
      python3 "$REPO_DIR/scripts/build.py" --list-palettes
      exit 0 ;;
    --dry-run)
      DRY_RUN=1; shift ;;
    --no-oxt)
      INSTALL_OXT=0; shift ;;
    --no-icons)
      INSTALL_ICONS=0; shift ;;
    --no-ribbon)
      INSTALL_RIBBON=0; shift ;;
    --no-desktop)
      INSTALL_DESKTOP=0; shift ;;
    -h|--help)
      usage; exit 0 ;;
    *)
      if is_spanish; then
        echo "Error: opción desconocida: $1" >&2
      else
        echo "Error: unknown option: $1" >&2
      fi
      usage >&2
      exit 1 ;;
  esac
done

case "$MODE" in
  auto|light|dark) ;;
  *)
    is_spanish && echo "Error: --mode debe ser auto, light o dark (recibido: $MODE)" >&2 \
               || echo "Error: --mode must be auto, light, or dark (got: $MODE)" >&2
    exit 1 ;;
esac

case "$PALETTE" in
  blue|teal|violet|green|graphite) ;;
  *)
    is_spanish && echo "Error: --palette debe ser blue, teal, violet, green o graphite (recibido: $PALETTE)" >&2 \
               || echo "Error: --palette must be blue, teal, violet, green, or graphite (got: $PALETTE)" >&2
    exit 1 ;;
esac

case "$LANG_OPT" in
  auto|en|es|pt|fr|de|it) ;;
  *)
    is_spanish && echo "Error: --lang no soportado: $LANG_OPT" >&2 \
               || echo "Error: unsupported --lang: $LANG_OPT" >&2
    exit 1 ;;
esac

case "$RUNTIME" in
  auto|native|flatpak) ;;
  *)
    is_spanish && echo "Error: --runtime debe ser auto, native o flatpak (recibido: $RUNTIME)" >&2 \
               || echo "Error: --runtime must be auto, native, or flatpak (got: $RUNTIME)" >&2
    exit 1 ;;
esac

if [[ "$RUNTIME" == "auto" ]]; then
  if command -v libreoffice >/dev/null 2>&1 || command -v soffice >/dev/null 2>&1 || [[ -x /usr/bin/libreoffice ]]; then
    RUNTIME="native"
  elif [[ -n "${MATERIALOFFICE_FLATPAK_BASE:-}" ]]; then
    RUNTIME="flatpak"
  elif command -v flatpak >/dev/null 2>&1 && flatpak info "$FLATPAK_APP_ID" >/dev/null 2>&1; then
    RUNTIME="flatpak"
  else
    RUNTIME="native"
  fi
fi

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  else
    "$@"
  fi
}

echo "==> Building MaterialOffice MD3 (palette=$PALETTE, lang=$LANG_OPT, runtime=$RUNTIME)..."
python3 "$REPO_DIR/scripts/build.py" --palette "$PALETTE" --lang "$LANG_OPT" --runtime "$RUNTIME"

if [[ "$INSTALL_OXT" -eq 1 && "$DRY_RUN" -eq 0 ]]; then
  if pgrep -x soffice.bin >/dev/null 2>&1; then
    if is_spanish; then
      echo "Error: LibreOffice está en ejecución (soffice.bin). Ciérralo antes de instalar la extensión .oxt." >&2
    else
      echo "Error: LibreOffice is currently running (soffice.bin). Please close it before installing .oxt extensions." >&2
    fi
    exit 1
  fi
fi

THEMES_DEST="${XDG_DATA_HOME:-$HOME/.local/share}/themes"
BIN_DEST="$HOME/.local/bin"
APPS_DEST="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
CONFIG_DEST="${XDG_CONFIG_HOME:-$HOME/.config}/material-office"
DATA_DEST="${XDG_DATA_HOME:-$HOME/.local/share}/material-office"
OVERRIDES_DEST="$DATA_DEST/overrides"
BACKUP_DEST="$DATA_DEST/backup"
LAUNCHER_DEST="$BIN_DEST/material-office"

# Clean up any legacy LibreTheme installation cleanly
LEGACY_CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/libretheme"
LEGACY_DATA="${XDG_DATA_HOME:-$HOME/.local/share}/libretheme"
LEGACY_BIN="$BIN_DEST/libretheme-lo"
if [[ "$INSTALL_OXT" -eq 1 && "$RUNTIME" == "native" ]] && command -v unopkg >/dev/null 2>&1; then
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] (legacy cleanup) unopkg remove org.libretheme.md3 org.libretheme.md3.icons (if present)"
  else
    unopkg remove org.libretheme.md3 >/dev/null 2>&1 || true
    unopkg remove org.libretheme.md3.icons >/dev/null 2>&1 || true
  fi
fi
if [[ -d "$THEMES_DEST/LibreTheme-MD3-Light" || -d "$THEMES_DEST/LibreTheme-MD3-Dark" ]]; then
  run_cmd rm -rf "$THEMES_DEST/LibreTheme-MD3-Light" "$THEMES_DEST/LibreTheme-MD3-Dark"
fi
if [[ -e "$LEGACY_BIN" || -L "$LEGACY_BIN" ]]; then
  run_cmd rm -f "$LEGACY_BIN"
fi
if [[ -d "$LEGACY_CONFIG" ]]; then
  run_cmd rm -rf "$LEGACY_CONFIG"
fi

echo "==> Installing GTK3 themes (5 palettes x Light/Dark) into $THEMES_DEST..."
run_cmd mkdir -p "$THEMES_DEST"
shopt -s nullglob
for old_theme in "$THEMES_DEST"/MaterialOffice-MD3-*; do
  run_cmd rm -rf "$old_theme"
done
for theme_dir in "$REPO_DIR"/dist/gtk-themes/MaterialOffice-MD3-*; do
  run_cmd cp -r "$theme_dir" "$THEMES_DEST/"
done
shopt -u nullglob

echo "==> Installing user-priority (800) GTK3 overrides into $OVERRIDES_DEST..."
run_cmd mkdir -p "$OVERRIDES_DEST"
for p_dir in "$REPO_DIR"/dist/gtk-overrides/*; do
  if [[ -d "$p_dir" ]]; then
    p_name="$(basename "$p_dir")"
    run_cmd mkdir -p "$OVERRIDES_DEST/$p_name"
    run_cmd cp "$p_dir/light.css" "$OVERRIDES_DEST/$p_name/light.css"
    run_cmd cp "$p_dir/dark.css" "$OVERRIDES_DEST/$p_name/dark.css"
  fi
done

echo "==> Installing isolated launcher at $LAUNCHER_DEST..."
run_cmd mkdir -p "$BIN_DEST" "$CONFIG_DEST" "$DATA_DEST"
run_cmd cp "$REPO_DIR/dist/bin/material-office" "$LAUNCHER_DEST"
run_cmd chmod 755 "$LAUNCHER_DEST"
run_cmd cp "$REPO_DIR/dist/share/sync_profile.py" "$DATA_DEST/sync_profile.py"
run_cmd chmod 755 "$DATA_DEST/sync_profile.py"
run_cmd cp "$REPO_DIR/dist/share/setup_lo_share.py" "$DATA_DEST/setup_lo_share.py"
run_cmd chmod 755 "$DATA_DEST/setup_lo_share.py"
run_cmd cp "$REPO_DIR/dist/share/lo_paths.py" "$DATA_DEST/lo_paths.py"
run_cmd chmod 644 "$DATA_DEST/lo_paths.py"
run_cmd cp "$REPO_DIR/dist/share/i18n.py" "$DATA_DEST/i18n.py"
run_cmd chmod 644 "$DATA_DEST/i18n.py"
run_cmd cp "$REPO_DIR/dist/share/tokens.json" "$DATA_DEST/tokens.json"
run_cmd cp "$REPO_DIR/dist/share/palettes.json" "$DATA_DEST/palettes.json"
if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[dry-run] write '$MODE' > $CONFIG_DEST/mode"
  echo "[dry-run] write '$PALETTE' > $CONFIG_DEST/palette"
  echo "[dry-run] write '$RUNTIME' > $CONFIG_DEST/runtime"
  echo "[dry-run] write '$LANG_OPT' > $CONFIG_DEST/lang"
  echo "[dry-run] rm -f $CONFIG_DEST/last-synced-scheme"
else
  printf '%s\n' "$MODE" > "$CONFIG_DEST/mode"
  printf '%s\n' "$PALETTE" > "$CONFIG_DEST/palette"
  printf '%s\n' "$RUNTIME" > "$CONFIG_DEST/runtime"
  printf '%s\n' "$LANG_OPT" > "$CONFIG_DEST/lang"
  rm -f "$CONFIG_DEST/last-synced-scheme"
fi

if [[ "$RUNTIME" == "flatpak" ]]; then
  echo "==> Configuring Flatpak filesystem overrides for $FLATPAK_APP_ID..."
  run_cmd flatpak override --user --filesystem=xdg-data/themes:ro --filesystem=xdg-data/material-office:ro "$FLATPAK_APP_ID"
fi

if [[ "$INSTALL_OXT" -eq 1 ]]; then
  if [[ "$RUNTIME" == "flatpak" ]]; then
    echo "==> Installing MaterialOffice-MD3.oxt (Flatpak)..."
    run_cmd flatpak run --command=/app/libreoffice/program/unopkg --filesystem="$REPO_DIR/dist:ro" "$FLATPAK_APP_ID" \
      add --force --suppress-license "$REPO_DIR/dist/MaterialOffice-MD3.oxt"
    if [[ "$INSTALL_ICONS" -eq 1 ]]; then
      echo "==> Installing MaterialOffice-MD3-Icons.oxt (Flatpak)..."
      run_cmd flatpak run --command=/app/libreoffice/program/unopkg --filesystem="$REPO_DIR/dist:ro" "$FLATPAK_APP_ID" \
        add --force --suppress-license "$REPO_DIR/dist/MaterialOffice-MD3-Icons.oxt"
    else
      echo "==> Skipping MD3 icon pack (--no-icons)."
    fi
  else
    echo "==> Installing MaterialOffice-MD3.oxt..."
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] unopkg add --force --suppress-license $REPO_DIR/dist/MaterialOffice-MD3.oxt"
    else
      unopkg add --force --suppress-license "$REPO_DIR/dist/MaterialOffice-MD3.oxt"
    fi
    if [[ "$INSTALL_ICONS" -eq 1 ]]; then
      echo "==> Installing MaterialOffice-MD3-Icons.oxt..."
      if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "[dry-run] unopkg add --force --suppress-license $REPO_DIR/dist/MaterialOffice-MD3-Icons.oxt"
      else
        unopkg add --force --suppress-license "$REPO_DIR/dist/MaterialOffice-MD3-Icons.oxt"
      fi
    else
      echo "==> Skipping MD3 icon pack (--no-icons)."
    fi
  fi
else
  echo "==> Skipping .oxt installation (--no-oxt)."
fi

if [[ "$INSTALL_RIBBON" -eq 1 ]]; then
  echo "==> Installing Microsoft Office-style Notebookbar (BRAND_SHARE_SUBDIR shadow)..."
  LO_CFG_BASE="${XDG_CONFIG_HOME:-$HOME/.config}/libreoffice/4/user/config/soffice.cfg/modules"
  for mod in swriter scalc simpress sdraw; do
    legacy="$LO_CFG_BASE/$mod/ui/notebookbar.ui"
    if [[ -f "$legacy" ]] && grep -qE '^<!-- Managed by (MaterialOffice|LibreTheme) -->$' "$legacy"; then
      run_cmd rm -f "$legacy"
      for bak in "$BACKUP_DEST/notebookbar/$mod/notebookbar.ui" "$LEGACY_DATA/backup/notebookbar/$mod/notebookbar.ui"; do
        if [[ -f "$bak" ]]; then
          run_cmd cp -p "$bak" "$legacy"
          break
        fi
      done
    fi

    src="$REPO_DIR/dist/notebookbar/$mod/notebookbar.ui"
    dst="$DATA_DEST/notebookbar/$mod/notebookbar.ui"
    if [[ ! -f "$src" ]]; then
      echo "    (skipped: $src not found)"
      continue
    fi
    run_cmd mkdir -p "$DATA_DEST/notebookbar/$mod"
    run_cmd cp "$src" "$dst"
  done
  if [[ "$RUNTIME" == "flatpak" ]]; then
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] python3 $DATA_DEST/setup_lo_share.py --runtime flatpak --notebookbar-dir $DATA_DEST/notebookbar --dest $DATA_DEST/lo-share-flatpak"
    else
      python3 "$DATA_DEST/setup_lo_share.py" --runtime flatpak --notebookbar-dir "$DATA_DEST/notebookbar" --dest "$DATA_DEST/lo-share-flatpak"
    fi
  else
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] python3 $DATA_DEST/setup_lo_share.py --runtime native --notebookbar-dir $DATA_DEST/notebookbar --dest $DATA_DEST/lo-share"
    else
      python3 "$DATA_DEST/setup_lo_share.py" --runtime native --notebookbar-dir "$DATA_DEST/notebookbar" --dest "$DATA_DEST/lo-share"
    fi
  fi
else
  echo "==> Skipping Office-style Notebookbar (--no-ribbon)."
fi

if [[ "$RUNTIME" == "flatpak" ]]; then
  DESKTOP_FILES=(
    "org.libreoffice.LibreOffice.desktop"
    "org.libreoffice.LibreOffice.writer.desktop"
    "org.libreoffice.LibreOffice.calc.desktop"
    "org.libreoffice.LibreOffice.impress.desktop"
    "org.libreoffice.LibreOffice.draw.desktop"
    "org.libreoffice.LibreOffice.math.desktop"
  )
  DESKTOP_SEARCH_DIRS=(
    "$HOME/.local/share/flatpak/exports/share/applications"
    "/var/lib/flatpak/exports/share/applications"
  )
else
  DESKTOP_FILES=(
    "libreoffice-startcenter.desktop"
    "libreoffice-writer.desktop"
    "libreoffice-calc.desktop"
    "libreoffice-impress.desktop"
    "libreoffice-draw.desktop"
    "libreoffice-math.desktop"
  )
  DESKTOP_SEARCH_DIRS=(
    "/usr/share/applications"
    "/usr/local/share/applications"
  )
fi

find_desktop_src() {
  local name="$1"
  for dir in "${DESKTOP_SEARCH_DIRS[@]}"; do
    if [[ -f "$dir/$name" ]]; then
      printf '%s\n' "$dir/$name"
      return 0
    fi
  done
  return 1
}

if [[ "$INSTALL_DESKTOP" -eq 1 ]]; then
  echo "==> Configuring isolated .desktop overrides in $APPS_DEST..."
  run_cmd mkdir -p "$APPS_DEST"
  for name in "${DESKTOP_FILES[@]}"; do
    src="$(find_desktop_src "$name" || true)"
    dst="$APPS_DEST/$name"
    if [[ -z "$src" ]]; then
      echo "    (skipped: $name not found)"
      continue
    fi
    if [[ -f "$dst" ]]; then
      if grep -q '^# Managed by LibreTheme$' "$dst"; then
        if [[ -f "$LEGACY_DATA/backup/$name" && ! -f "$BACKUP_DEST/$name" ]]; then
          run_cmd mkdir -p "$BACKUP_DEST"
          run_cmd cp -p "$LEGACY_DATA/backup/$name" "$BACKUP_DEST/$name"
        fi
      elif ! grep -q '^# Managed by MaterialOffice$' "$dst"; then
        run_cmd mkdir -p "$BACKUP_DEST"
        run_cmd cp -p "$dst" "$BACKUP_DEST/$name"
      fi
    fi
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] write managed override $dst (Exec -> $LAUNCHER_DEST --runtime $RUNTIME)"
    else
      python3 - "$src" "$dst" "$LAUNCHER_DEST" "$RUNTIME" <<'PY'
import re
import sys
from pathlib import Path

src, dst, launcher, runtime = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
text = src.read_text(encoding="utf-8")
if runtime == "flatpak":
    text = re.sub(
        r"^Exec=.*org\.libreoffice\.LibreOffice(?:\s+|$)",
        f"Exec={launcher} --runtime flatpak ",
        text,
        flags=re.MULTILINE,
    )
else:
    text = re.sub(
        r"^Exec=(?:/usr/bin/|/usr/local/bin/)?(?:libreoffice(?:[\d.]+)?|soffice)(\s|$)",
        rf"Exec={launcher}\1",
        text,
        flags=re.MULTILINE,
    )
header = "# Managed by MaterialOffice\n"
dst.write_text(header + text, encoding="utf-8")
PY
    fi
  done
  if command -v update-desktop-database >/dev/null 2>&1; then
    run_cmd update-desktop-database "$APPS_DEST"
  fi
else
  echo "==> Skipping .desktop overrides (--no-desktop)."
fi

if [[ -d "$LEGACY_DATA" ]]; then
  run_cmd rm -rf "$LEGACY_DATA"
fi

if is_spanish; then
  cat <<EOF

Instalación completada$( [[ "$DRY_RUN" -eq 1 ]] && printf ' (simulación --dry-run)' || true ).

Cómo probarlo (auto-sync de colores e iconos incluido, runtime=$RUNTIME):
  1. Abre LibreOffice desde el menú de GNOME o ejecuta:
       $LAUNCHER_DEST --light   # o --dark / --auto
     Puedes cambiar paleta y modo en cualquier orden:
       $LAUNCHER_DEST --calc --dark --palette teal
       $LAUNCHER_DEST --impress --light --palette violet
     (Paletas disponibles: blue, teal, violet, green, graphite; usa --no-sync para no tocar registrymodifications.xcu).
  2. Opcional: añade a tu ~/.bashrc:
       alias libreoffice="$LAUNCHER_DEST"
  3. Si tu perfil aún muestra la barra clásica, actívala una vez en:
       Ver > Interfaz de usuario > En pestañas.

Para revertir todo por completo:
  ./uninstall.sh
EOF
else
  cat <<EOF

Installation complete$( [[ "$DRY_RUN" -eq 1 ]] && printf ' (--dry-run simulation)' || true ).

How to launch (with automatic color/icon sync, runtime=$RUNTIME):
  1. Open LibreOffice from your app menu or run:
       $LAUNCHER_DEST --light   # or --dark / --auto
     Mix palette and mode flags in any order:
       $LAUNCHER_DEST --calc --dark --palette teal
       $LAUNCHER_DEST --impress --light --palette violet
     (Palettes: blue, teal, violet, green, graphite; add --no-sync to skip modifying registrymodifications.xcu).
  2. Optional shell alias for ~/.bashrc:
       alias libreoffice="$LAUNCHER_DEST"
  3. If your profile still shows the classic toolbar, enable Tabbed mode once via:
       View > User Interface > Tabbed.

To revert everything cleanly:
  ./uninstall.sh
EOF
fi
