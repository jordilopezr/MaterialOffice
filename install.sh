#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="auto"
PALETTE="blue"
DRY_RUN=0
INSTALL_OXT=1
INSTALL_ICONS=1
INSTALL_RIBBON=1
INSTALL_DESKTOP=1

usage() {
  cat <<'EOF'
Uso: ./install.sh [opciones]

Opciones:
  --mode auto|light|dark   Modo inicial del launcher aislado (por defecto: auto)
  --palette NOMBRE         Paleta MD3 predeterminada: blue, teal, violet, green o graphite
  --list-palettes          Lista las paletas MD3 disponibles y sale
  --dry-run                Compila y muestra las acciones sin modificar tu usuario
  --no-oxt                 No instala las extensiones .oxt con unopkg
  --no-icons               No instala MaterialOffice-MD3-Icons.oxt (mantiene Colibre)
  --no-ribbon              No instala los overrides de Notebookbar estilo Office
  --no-desktop             No crea overrides .desktop en ~/.local/share/applications
  -h, --help               Muestra esta ayuda
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode)
      if [[ $# -lt 2 ]]; then
        echo "Error: --mode requiere un valor (auto|light|dark)" >&2
        exit 1
      fi
      MODE="$2"
      shift 2
      ;;
    --mode=*)
      MODE="${1#*=}"
      shift
      ;;
    --palette)
      if [[ $# -lt 2 ]]; then
        echo "Error: --palette requiere un nombre (blue|teal|violet|green|graphite)" >&2
        exit 1
      fi
      PALETTE="$2"
      shift 2
      ;;
    --palette=*)
      PALETTE="${1#*=}"
      shift
      ;;
    --list-palettes)
      python3 "$REPO_DIR/scripts/build.py" --list-palettes
      exit 0
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --no-oxt)
      INSTALL_OXT=0
      shift
      ;;
    --no-icons)
      INSTALL_ICONS=0
      shift
      ;;
    --no-ribbon)
      INSTALL_RIBBON=0
      shift
      ;;
    --no-desktop)
      INSTALL_DESKTOP=0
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

case "$MODE" in
  auto|light|dark) ;;
  *)
    echo "Error: --mode debe ser auto, light o dark (recibido: $MODE)" >&2
    exit 1
    ;;
esac

case "$PALETTE" in
  blue|teal|violet|green|graphite) ;;
  *)
    echo "Error: --palette debe ser blue, teal, violet, green o graphite (recibido: $PALETTE)" >&2
    exit 1
    ;;
esac

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  else
    "$@"
  fi
}

echo "==> Compilando MaterialOffice MD3 (paleta predeterminada: $PALETTE)..."
python3 "$REPO_DIR/scripts/build.py" --palette "$PALETTE"

if [[ "$INSTALL_OXT" -eq 1 && "$DRY_RUN" -eq 0 ]]; then
  if pgrep -x soffice.bin >/dev/null 2>&1; then
    echo "Error: LibreOffice está en ejecución (soffice.bin). Ciérralo antes de instalar la extensión .oxt." >&2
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
if [[ "$INSTALL_OXT" -eq 1 ]] && command -v unopkg >/dev/null 2>&1; then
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

echo "==> Instalando temas GTK3 (5 paletas × claro/oscuro) en $THEMES_DEST..."
run_cmd mkdir -p "$THEMES_DEST"
shopt -s nullglob
for old_theme in "$THEMES_DEST"/MaterialOffice-MD3-*; do
  run_cmd rm -rf "$old_theme"
done
for theme_dir in "$REPO_DIR"/dist/gtk-themes/MaterialOffice-MD3-*; do
  run_cmd cp -r "$theme_dir" "$THEMES_DEST/"
done
shopt -u nullglob

echo "==> Instalando overrides GTK3 de prioridad usuario (800) en $OVERRIDES_DEST..."
run_cmd mkdir -p "$OVERRIDES_DEST"
for p_dir in "$REPO_DIR"/dist/gtk-overrides/*; do
  if [[ -d "$p_dir" ]]; then
    p_name="$(basename "$p_dir")"
    run_cmd mkdir -p "$OVERRIDES_DEST/$p_name"
    run_cmd cp "$p_dir/light.css" "$OVERRIDES_DEST/$p_name/light.css"
    run_cmd cp "$p_dir/dark.css" "$OVERRIDES_DEST/$p_name/dark.css"
  fi
done

echo "==> Instalando launcher aislado en $LAUNCHER_DEST..."
run_cmd mkdir -p "$BIN_DEST" "$CONFIG_DEST" "$DATA_DEST"
run_cmd cp "$REPO_DIR/dist/bin/material-office" "$LAUNCHER_DEST"
run_cmd chmod 755 "$LAUNCHER_DEST"
run_cmd cp "$REPO_DIR/dist/share/sync_profile.py" "$DATA_DEST/sync_profile.py"
run_cmd chmod 755 "$DATA_DEST/sync_profile.py"
run_cmd cp "$REPO_DIR/dist/share/setup_lo_share.py" "$DATA_DEST/setup_lo_share.py"
run_cmd chmod 755 "$DATA_DEST/setup_lo_share.py"
run_cmd cp "$REPO_DIR/dist/share/lo_paths.py" "$DATA_DEST/lo_paths.py"
run_cmd chmod 644 "$DATA_DEST/lo_paths.py"
run_cmd cp "$REPO_DIR/dist/share/tokens.json" "$DATA_DEST/tokens.json"
run_cmd cp "$REPO_DIR/dist/share/palettes.json" "$DATA_DEST/palettes.json"
if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[dry-run] write '$MODE' > $CONFIG_DEST/mode"
  echo "[dry-run] write '$PALETTE' > $CONFIG_DEST/palette"
else
  printf '%s\n' "$MODE" > "$CONFIG_DEST/mode"
  printf '%s\n' "$PALETTE" > "$CONFIG_DEST/palette"
fi

if [[ "$INSTALL_OXT" -eq 1 ]]; then
  echo "==> Instalando extensión MaterialOffice-MD3.oxt..."
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] unopkg add --force --suppress-license $REPO_DIR/dist/MaterialOffice-MD3.oxt"
  else
    unopkg add --force --suppress-license "$REPO_DIR/dist/MaterialOffice-MD3.oxt"
  fi
  if [[ "$INSTALL_ICONS" -eq 1 ]]; then
    echo "==> Instalando pack de iconos MaterialOffice-MD3-Icons.oxt..."
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] unopkg add --force --suppress-license $REPO_DIR/dist/MaterialOffice-MD3-Icons.oxt"
    else
      unopkg add --force --suppress-license "$REPO_DIR/dist/MaterialOffice-MD3-Icons.oxt"
    fi
  else
    echo "==> Omitiendo instalación de iconos MD3 (--no-icons)."
  fi
else
  echo "==> Omitiendo instalación de .oxt (--no-oxt)."
fi

if [[ "$INSTALL_RIBBON" -eq 1 ]]; then
  echo "==> Instalando Notebookbar estilo Microsoft Office (shadow BRAND_SHARE_SUBDIR)..."
  # Remove any legacy user/config overrides so the profile stays clean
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
      echo "    (omitido: $src no existe)"
      continue
    fi
    run_cmd mkdir -p "$DATA_DEST/notebookbar/$mod"
    run_cmd cp "$src" "$dst"
  done
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] python3 $DATA_DEST/setup_lo_share.py --notebookbar-dir $DATA_DEST/notebookbar --dest $DATA_DEST/lo-share"
  else
    python3 "$DATA_DEST/setup_lo_share.py" --notebookbar-dir "$DATA_DEST/notebookbar" --dest "$DATA_DEST/lo-share"
  fi
else
  echo "==> Omitiendo Notebookbar estilo Office (--no-ribbon)."
fi

DESKTOP_FILES=(
  "libreoffice-startcenter.desktop"
  "libreoffice-writer.desktop"
  "libreoffice-calc.desktop"
  "libreoffice-impress.desktop"
  "libreoffice-draw.desktop"
  "libreoffice-math.desktop"
)

find_desktop_src() {
  local name="$1"
  for dir in /usr/share/applications /usr/local/share/applications; do
    if [[ -f "$dir/$name" ]]; then
      printf '%s\n' "$dir/$name"
      return 0
    fi
  done
  return 1
}

if [[ "$INSTALL_DESKTOP" -eq 1 ]]; then
  echo "==> Configurando accesos .desktop aislados en $APPS_DEST..."
  run_cmd mkdir -p "$APPS_DEST"
  for name in "${DESKTOP_FILES[@]}"; do
    src="$(find_desktop_src "$name" || true)"
    dst="$APPS_DEST/$name"
    if [[ -z "$src" ]]; then
      echo "    (omitido: $name no encontrado en /usr/share/applications)"
      continue
    fi
    if [[ -f "$dst" ]]; then
      if grep -q '^# Managed by LibreTheme$' "$dst"; then
        # Migrate legacy managed override without overwriting real user backup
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
      echo "[dry-run] write managed override $dst (Exec -> $LAUNCHER_DEST)"
    else
      python3 - "$src" "$dst" "$LAUNCHER_DEST" <<'PY'
import re
import sys
from pathlib import Path

src, dst, launcher = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
text = src.read_text(encoding="utf-8")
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
  echo "==> Omitiendo overrides .desktop (--no-desktop)."
fi

if [[ -d "$LEGACY_DATA" ]]; then
  run_cmd rm -rf "$LEGACY_DATA"
fi

cat <<EOF

Instalación completada$( [[ "$DRY_RUN" -eq 1 ]] && printf ' (simulación --dry-run)' || true ).

Cómo probarlo (auto-sync de colores e iconos incluido):
  1. Abre LibreOffice desde el menú de GNOME o ejecuta:
       $LAUNCHER_DEST --light   # o --dark / --auto
     Puedes cambiar paleta y modo en cualquier orden:
       $LAUNCHER_DEST --calc --dark --palette teal
       $LAUNCHER_DEST --impress --light --palette violet
     (Paletas disponibles: blue, teal, violet, green, graphite; usa --no-sync para no tocar registrymodifications.xcu).
  2. Opcional: si usas mucho la terminal, añade a tu ~/.bashrc:
       alias libreoffice="$LAUNCHER_DEST"
  3. Si tu perfil ya tenía guardada la barra clásica, actívala una vez en:
       Ver > Interfaz de usuario > En pestañas.

Para revertir todo por completo:
  ./uninstall.sh
EOF
