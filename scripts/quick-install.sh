#!/usr/bin/env bash
set -euo pipefail

# One-line installer for MaterialOffice (Linux / GTK3).
# Downloads the latest (or specified) release tarball from GitHub Releases,
# verifies its SHA-256 digest, extracts it cleanly, and runs ./install.sh.

REPO="${MATERIALOFFICE_REPO:-jordilopezr/MaterialOffice}"
VERSION="latest"
LOCAL_TARBALL=""
LOCAL_CHECKSUMS=""
INSTALL_ARGS=()

is_spanish() {
  local loc="${MATERIALOFFICE_LANG:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
  [[ "${loc,,}" == es* ]]
}

usage() {
  if is_spanish; then
    cat <<'EOF'
Uso: quick-install.sh [opciones] [-- opciones para install.sh]

Opciones:
  --repo OWNER/REPO          Repositorio de GitHub (o variable MATERIALOFFICE_REPO)
  --version vX.Y.Z|latest    Versión del release a instalar (por defecto: latest)
  --local-tarball PATH       Usa un archivo .tar.gz local (sin descargar)
  --local-checksums PATH     Usa un SHA256SUMS.txt local (junto con --local-tarball)
  -h, --help                 Muestra esta ayuda

Cualquier otra opción (--mode, --palette, --lang, --runtime, --dry-run, --no-icons, --no-ribbon, --no-desktop, --no-oxt)
se reenvía directamente a ./install.sh.
EOF
  else
    cat <<'EOF'
Usage: quick-install.sh [options] [-- install.sh options]

Options:
  --repo OWNER/REPO          GitHub repository (or MATERIALOFFICE_REPO env var)
  --version vX.Y.Z|latest    Release tag to install (default: latest)
  --local-tarball PATH       Use a local .tar.gz archive (skip download)
  --local-checksums PATH     Use a local SHA256SUMS.txt (with --local-tarball)
  -h, --help                 Show this help message

Any other flags (--mode, --palette, --lang, --runtime, --dry-run, --no-icons, --no-ribbon, --no-desktop, --no-oxt)
are forwarded directly to ./install.sh.
EOF
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo)
      if [[ $# -lt 2 ]]; then
        echo "Error: --repo requiere OWNER/REPO" >&2
        exit 1
      fi
      REPO="$2"
      shift 2
      ;;
    --repo=*)
      REPO="${1#*=}"
      shift
      ;;
    --version)
      if [[ $# -lt 2 ]]; then
        echo "Error: --version requiere un valor (ej. v0.5.0 o latest)" >&2
        exit 1
      fi
      VERSION="$2"
      shift 2
      ;;
    --version=*)
      VERSION="${1#*=}"
      shift
      ;;
    --local-tarball)
      if [[ $# -lt 2 ]]; then
        echo "Error: --local-tarball requiere una ruta" >&2
        exit 1
      fi
      LOCAL_TARBALL="$2"
      shift 2
      ;;
    --local-tarball=*)
      LOCAL_TARBALL="${1#*=}"
      shift
      ;;
    --local-checksums)
      if [[ $# -lt 2 ]]; then
        echo "Error: --local-checksums requiere una ruta" >&2
        exit 1
      fi
      LOCAL_CHECKSUMS="$2"
      shift 2
      ;;
    --local-checksums=*)
      LOCAL_CHECKSUMS="${1#*=}"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      while [[ $# -gt 0 ]]; do
        INSTALL_ARGS+=("$1")
        shift
      done
      break
      ;;
    *)
      INSTALL_ARGS+=("$1")
      shift
      ;;
  esac
done

download_file() {
  local url="$1"
  local dest="$2"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$url" -o "$dest"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$dest" "$url"
  else
    echo "Error: se requiere curl o wget para descargar releases." >&2
    exit 1
  fi
}

resolve_latest_tag() {
  local api_url="https://api.github.com/repos/${REPO}/releases/latest"
  local json_tmp="$1"
  if ! download_file "$api_url" "$json_tmp"; then
    echo "Error: no se pudo consultar el último release de ${REPO} (verifica que el repositorio sea público y tenga al menos un Release publicado)." >&2
    return 1
  fi
  python3 - "$json_tmp" <<'PY'
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
tag = data.get("tag_name", "").strip()
if not tag:
    raise SystemExit("Error: no se encontró tag_name en el último release de GitHub.")
print(tag)
PY
}

TMP_DIR="$(mktemp -d -t materialoffice-install.XXXXXX)"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

if [[ -n "$LOCAL_TARBALL" ]]; then
  if [[ ! -f "$LOCAL_TARBALL" ]]; then
    echo "Error: no existe el archivo --local-tarball: $LOCAL_TARBALL" >&2
    exit 1
  fi
  TARBALL_NAME="$(basename "$LOCAL_TARBALL")"
  TARBALL_PATH="$TMP_DIR/$TARBALL_NAME"
  cp "$LOCAL_TARBALL" "$TARBALL_PATH"
  if [[ -n "$LOCAL_CHECKSUMS" ]]; then
    if [[ ! -f "$LOCAL_CHECKSUMS" ]]; then
      echo "Error: no existe el archivo --local-checksums: $LOCAL_CHECKSUMS" >&2
      exit 1
    fi
    CHECKSUMS_PATH="$TMP_DIR/SHA256SUMS.txt"
    cp "$LOCAL_CHECKSUMS" "$CHECKSUMS_PATH"
  else
    CHECKSUMS_PATH=""
  fi
else
  if [[ "$VERSION" == "latest" ]]; then
    echo "==> Consultando el último release de ${REPO}..."
    VERSION="$(resolve_latest_tag "$TMP_DIR/release.json")" || exit 1
  fi

  TARBALL_NAME="MaterialOffice-${VERSION}.tar.gz"
  BASE_URL="https://github.com/${REPO}/releases/download/${VERSION}"
  TARBALL_PATH="$TMP_DIR/$TARBALL_NAME"
  CHECKSUMS_PATH="$TMP_DIR/SHA256SUMS.txt"

  echo "==> Descargando ${TARBALL_NAME} y SHA256SUMS.txt..."
  download_file "${BASE_URL}/${TARBALL_NAME}" "$TARBALL_PATH"
  download_file "${BASE_URL}/SHA256SUMS.txt" "$CHECKSUMS_PATH"
fi

if [[ -n "${CHECKSUMS_PATH:-}" ]]; then
  if ! command -v sha256sum >/dev/null 2>&1; then
    echo "Error: se requiere sha256sum para verificar la integridad de la descarga." >&2
    exit 1
  fi
  echo "==> Verificando SHA-256 de ${TARBALL_NAME}..."
  EXPECTED_LINE="$(grep -E "[[:space:]]${TARBALL_NAME}\$" "$CHECKSUMS_PATH" || true)"
  if [[ -z "$EXPECTED_LINE" ]]; then
    echo "Error: no se encontró entrada para ${TARBALL_NAME} en SHA256SUMS.txt." >&2
    exit 1
  fi
  (cd "$TMP_DIR" && printf '%s\n' "$EXPECTED_LINE" | sha256sum -c -)
fi

echo "==> Extrayendo ${TARBALL_NAME}..."
EXTRACT_DIR="$TMP_DIR/extract"
mkdir -p "$EXTRACT_DIR"
tar -xzf "$TARBALL_PATH" -C "$EXTRACT_DIR"

INSTALL_SCRIPT="$(find "$EXTRACT_DIR" -maxdepth 2 -type f -name install.sh | head -n 1 || true)"
if [[ -z "$INSTALL_SCRIPT" ]]; then
  echo "Error: no se encontró install.sh dentro de ${TARBALL_NAME}." >&2
  exit 1
fi

SRC_DIR="$(dirname "$INSTALL_SCRIPT")"
echo "==> Ejecutando instalador desde ${SRC_DIR}..."
chmod +x "$INSTALL_SCRIPT"
bash "$INSTALL_SCRIPT" "${INSTALL_ARGS[@]}"
