#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=0

usage() {
  cat <<'EOF'
Uso: ./uninstall.sh [opciones]

Opciones:
  --dry-run   Muestra las acciones de desinstalación sin modificar archivos
  -h, --help  Muestra esta ayuda
EOF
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
      echo "Error: opción desconocida: $1" >&2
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
    echo "Error: LibreOffice está en ejecución (soffice.bin). Ciérralo antes de desinstalar la extensión .oxt." >&2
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

echo "==> Quitando extensiones de MaterialOffice (y residuos legacy si existen)..."
if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[dry-run] unopkg remove org.materialoffice.md3"
  echo "[dry-run] unopkg remove org.materialoffice.md3.icons"
  echo "[dry-run] unopkg remove org.libretheme.md3"
  echo "[dry-run] unopkg remove org.libretheme.md3.icons"
elif command -v unopkg >/dev/null 2>&1; then
  unopkg remove org.materialoffice.md3 >/dev/null 2>&1 || true
  unopkg remove org.materialoffice.md3.icons >/dev/null 2>&1 || true
  unopkg remove org.libretheme.md3 >/dev/null 2>&1 || true
  unopkg remove org.libretheme.md3.icons >/dev/null 2>&1 || true
else
  echo "    (aviso: unopkg no está en PATH, se omitió el desregistro de extensiones)"
fi

echo "==> Quitando temas GTK3..."
shopt -s nullglob
MO_THEMES=("$THEMES_DEST"/MaterialOffice-MD3-*)
shopt -u nullglob
if [[ ${#MO_THEMES[@]} -gt 0 ]]; then
  run_cmd rm -rf "${MO_THEMES[@]}"
fi
run_cmd rm -rf \
  "$THEMES_DEST/LibreTheme-MD3-Light" \
  "$THEMES_DEST/LibreTheme-MD3-Dark"

echo "==> Quitando launcher y configuración..."
run_cmd rm -f "$BIN_DEST/material-office" "$BIN_DEST/libretheme-lo"
for dir in "$CONFIG_DEST" "$LEGACY_CONFIG"; do
  if [[ -d "$dir" ]]; then
    run_cmd rm -rf "$dir"
  fi
done

echo "==> Restaurando Notebookbar original (Writer, Calc, Impress y Draw)..."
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

echo "==> Restaurando archivos .desktop..."
if [[ -d "$APPS_DEST" ]]; then
  shopt -s nullglob
  for file in "$APPS_DEST"/libreoffice-*.desktop; do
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

echo "Desinstalación completada$( [[ "$DRY_RUN" -eq 1 ]] && printf ' (simulación --dry-run)' || true )."

for BAK_FILE in \
  "${XDG_CONFIG_HOME:-$HOME/.config}/libreoffice/4/user/registrymodifications.xcu.materialoffice.bak" \
  "${XDG_CONFIG_HOME:-$HOME/.config}/libreoffice/4/user/registrymodifications.xcu.libretheme.bak"; do
  if [[ -f "$BAK_FILE" ]]; then
    echo ""
    echo "Nota: se conservó el respaldo previo de tu perfil de LibreOffice en:"
    echo "  $BAK_FILE"
  fi
done
