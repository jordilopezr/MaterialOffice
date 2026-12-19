#!/usr/bin/env bash
set -euo pipefail

FLATPAK_APP_ID="org.libreoffice.LibreOffice"
DRY_RUN=0

is_spanish() {
  local loc="${MATERIALOFFICE_LANG:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
  [[ "${loc,,}" == es* ]]
}

usage() {
  if is_spanish; then
    cat <<'EOF'
Uso: ./uninstall.sh [opciones]

Opciones:
  --dry-run   Muestra las acciones de desinstalación sin modificar archivos
  -h, --help  Muestra esta ayuda
EOF
  else
    cat <<'EOF'
Usage: ./uninstall.sh [options]

Options:
  --dry-run   Show uninstall actions without modifying any files
  -h, --help  Show this help message
EOF
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      if is_spanish; then
        echo "Error: opción desconocida: $1" >&2
      else
        echo "Error: unknown option: $1" >&2
      fi
      usage >&2
      exit 1
      ;;
  esac
done

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  else
    "$@"
  fi
}

if [[ "$DRY_RUN" -eq 0 ]]; then
  if pgrep -x soffice.bin >/dev/null 2>&1; then
    if is_spanish; then
      echo "Error: LibreOffice está en ejecución (soffice.bin). Ciérralo antes de desinstalar." >&2
    else
      echo "Error: LibreOffice is currently running (soffice.bin). Please close it before uninstalling." >&2
    fi
    exit 1
  fi
fi

THEMES_DEST="${XDG_DATA_HOME:-$HOME/.local/share}/themes"
BIN_DEST="$HOME/.local/bin"
APPS_DEST="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
CONFIG_DEST="${XDG_CONFIG_HOME:-$HOME/.config}/material-office"
STATE_DEST="${XDG_DATA_HOME:-$HOME/.local/share}/material-office"
BACKUP_DEST="$STATE_DEST/backup"
LEGACY_CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/libretheme"
LEGACY_STATE="${XDG_DATA_HOME:-$HOME/.local/share}/libretheme"
LEGACY_BACKUP="$LEGACY_STATE/backup"
FLATPAK_GTK_DIR="$HOME/.var/app/$FLATPAK_APP_ID/config/gtk-3.0"

echo "==> Removing MaterialOffice extensions (native + Flatpak + legacy if present)..."
if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[dry-run] unopkg remove org.materialoffice.md3 org.materialoffice.md3.icons"
  echo "[dry-run] unopkg remove org.libretheme.md3 org.libretheme.md3.icons"
  if command -v flatpak >/dev/null 2>&1; then
    echo "[dry-run] flatpak remove extension ids + reset overrides for $FLATPAK_APP_ID"
  fi
else
  if command -v unopkg >/dev/null 2>&1; then
    unopkg remove org.materialoffice.md3 >/dev/null 2>&1 || true
    unopkg remove org.materialoffice.md3.icons >/dev/null 2>&1 || true
    unopkg remove org.libretheme.md3 >/dev/null 2>&1 || true
    unopkg remove org.libretheme.md3.icons >/dev/null 2>&1 || true
  fi
  if command -v flatpak >/dev/null 2>&1 && flatpak info "$FLATPAK_APP_ID" >/dev/null 2>&1; then
    flatpak run --command=/app/libreoffice/program/unopkg "$FLATPAK_APP_ID" remove org.materialoffice.md3 >/dev/null 2>&1 || true
    flatpak run --command=/app/libreoffice/program/unopkg "$FLATPAK_APP_ID" remove org.materialoffice.md3.icons >/dev/null 2>&1 || true
    flatpak override --user --nofilesystem=xdg-data/themes:ro --nofilesystem=xdg-data/material-office:ro "$FLATPAK_APP_ID" >/dev/null 2>&1 || true
  fi
fi

echo "==> Removing GTK3 themes..."
shopt -s nullglob
MO_THEMES=("$THEMES_DEST"/MaterialOffice-MD3-*)
shopt -u nullglob
if [[ ${#MO_THEMES[@]} -gt 0 ]]; then
  run_cmd rm -rf "${MO_THEMES[@]}"
fi
run_cmd rm -rf \
  "$THEMES_DEST/LibreTheme-MD3-Light" \
  "$THEMES_DEST/LibreTheme-MD3-Dark"

echo "==> Removing launcher and configuration..."
run_cmd rm -f "$BIN_DEST/material-office" "$BIN_DEST/libretheme-lo"
for dir in "$CONFIG_DEST" "$LEGACY_CONFIG"; do
  if [[ -d "$dir" ]]; then
    run_cmd rm -rf "$dir"
  fi
done

# Clean up managed Flatpak GTK3 override files only
if [[ -L "$FLATPAK_GTK_DIR/gtk.css" ]]; then
  target="$(readlink "$FLATPAK_GTK_DIR/gtk.css" || true)"
  if [[ "$target" == *"material-office/overrides"* ]]; then
    run_cmd rm -f "$FLATPAK_GTK_DIR/gtk.css"
  fi
fi
if [[ -f "$FLATPAK_GTK_DIR/settings.ini" ]] && grep -q '^# Managed by MaterialOffice$' "$FLATPAK_GTK_DIR/settings.ini"; then
  run_cmd rm -f "$FLATPAK_GTK_DIR/settings.ini"
fi

echo "==> Restoring original Notebookbar files (Writer, Calc, Impress, Draw)..."
LO_CFG_BASE="${XDG_CONFIG_HOME:-$HOME/.config}/libreoffice/4/user/config/soffice.cfg/modules"
for mod in swriter scalc simpress sdraw; do
  dst="$LO_CFG_BASE/$mod/ui/notebookbar.ui"
  if [[ -f "$dst" ]] && grep -qE '^<!-- Managed by (MaterialOffice|LibreTheme) -->$' "$dst"; then
    run_cmd rm -f "$dst"
    for bak in "$BACKUP_DEST/notebookbar/$mod/notebookbar.ui" "$LEGACY_BACKUP/notebookbar/$mod/notebookbar.ui"; do
      if [[ -f "$bak" ]]; then
        run_cmd cp -p "$bak" "$dst"
        break
      fi
    done
  fi
done

echo "==> Restoring .desktop entries..."
if [[ -d "$APPS_DEST" ]]; then
  shopt -s nullglob
  for file in "$APPS_DEST"/libreoffice-*.desktop "$APPS_DEST"/org.libreoffice.LibreOffice*.desktop; do
    if grep -qE '^# Managed by (MaterialOffice|LibreTheme)$' "$file"; then
      base="$(basename "$file")"
      run_cmd rm -f "$file"
      for bak in "$BACKUP_DEST/$base" "$LEGACY_BACKUP/$base"; do
        if [[ -f "$bak" ]]; then
          run_cmd cp -p "$bak" "$file"
          break
        fi
      done
    fi
  done
  shopt -u nullglob
fi

for dir in "$STATE_DEST" "$LEGACY_STATE"; do
  if [[ -d "$dir" ]]; then
    run_cmd rm -rf "$dir"
  fi
done

if [[ -d "$APPS_DEST" ]] && command -v update-desktop-database >/dev/null 2>&1; then
  run_cmd update-desktop-database "$APPS_DEST"
fi

echo "Uninstall complete$( [[ "$DRY_RUN" -eq 1 ]] && printf ' (--dry-run simulation)' || true )."

for BAK_FILE in \
  "${XDG_CONFIG_HOME:-$HOME/.config}/libreoffice/4/user/registrymodifications.xcu.materialoffice.bak" \
  "${XDG_CONFIG_HOME:-$HOME/.config}/libreoffice/4/user/registrymodifications.xcu.libretheme.bak" \
  "$HOME/.var/app/$FLATPAK_APP_ID/config/libreoffice/4/user/registrymodifications.xcu.materialoffice.bak"; do
  if [[ -f "$BAK_FILE" ]]; then
    echo ""
    echo "Note: previous LibreOffice profile backup preserved at:"
    echo "  $BAK_FILE"
  fi
done
