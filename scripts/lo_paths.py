#!/usr/bin/env python3
"""Multi-distro and Flatpak LibreOffice path discovery helpers (stdlib only)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

FLATPAK_APP_ID = "org.libreoffice.LibreOffice"
FLATPAK_SANDBOX_LO_BASE = Path("/app/libreoffice")

CANDIDATE_BASES = (
    Path("/usr/lib/libreoffice"),
    Path("/usr/lib64/libreoffice"),
    Path("/usr/share/libreoffice"),
    Path("/usr/local/lib/libreoffice"),
)


def _is_valid_lo_base(path: Path) -> bool:
    return (path / "share" / "config" / "soffice.cfg" / "modules").is_dir()


def find_flatpak_libreoffice_base() -> Path | None:
    """Locate the installed Flatpak LibreOffice root directory on the host."""
    env_fp = os.environ.get("MATERIALOFFICE_FLATPAK_BASE")
    if env_fp:
        candidate = Path(env_fp).expanduser()
        if _is_valid_lo_base(candidate):
            return candidate

    candidates = [
        Path.home() / ".local" / "share" / "flatpak" / "app" / FLATPAK_APP_ID / "current" / "active" / "files" / "libreoffice",
        Path("/var/lib/flatpak/app") / FLATPAK_APP_ID / "current" / "active" / "files" / "libreoffice",
    ]
    for candidate in candidates:
        if _is_valid_lo_base(candidate):
            return candidate

    if shutil.which("flatpak"):
        try:
            res = subprocess.run(
                ["flatpak", "info", "--show-location", FLATPAK_APP_ID],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if res.returncode == 0:
                loc = res.stdout.strip()
                if loc:
                    candidate = Path(loc) / "files" / "libreoffice"
                    if _is_valid_lo_base(candidate):
                        return candidate
        except Exception:
            pass

    return None


def _find_native_libreoffice_base() -> Path | None:
    env_home = os.environ.get("LIBREOFFICE_HOME")
    if env_home:
        candidate = Path(env_home).expanduser()
        if _is_valid_lo_base(candidate):
            return candidate

    for cmd in ("libreoffice", "soffice"):
        found = shutil.which(cmd)
        if not found:
            continue
        resolved = Path(found).resolve()
        # Typical layouts: <base>/program/soffice or <base>/program/soffice.bin
        if resolved.parent.name == "program" and _is_valid_lo_base(resolved.parent.parent):
            return resolved.parent.parent

    for candidate in CANDIDATE_BASES:
        if _is_valid_lo_base(candidate):
            return candidate

    opt_dir = Path("/opt")
    if opt_dir.is_dir():
        for candidate in sorted(opt_dir.glob("libreoffice*"), reverse=True):
            if _is_valid_lo_base(candidate):
                return candidate

    return None


def detect_runtime(preferred: str = "auto") -> str:
    """Resolve LibreOffice runtime ('native' or 'flatpak')."""
    if preferred not in ("auto", "native", "flatpak"):
        raise ValueError(f"Invalid runtime {preferred!r}. Expected auto, native, or flatpak.")
    if preferred in ("native", "flatpak"):
        return preferred
    if _find_native_libreoffice_base() is not None:
        return "native"
    if find_flatpak_libreoffice_base() is not None:
        return "flatpak"
    return "native"


def find_libreoffice_base(runtime: str = "auto") -> Path:
    """Locate the installed LibreOffice root directory across Linux distros and Flatpak."""
    if runtime not in ("auto", "native", "flatpak"):
        raise ValueError(f"Invalid runtime {runtime!r}. Expected auto, native, or flatpak.")

    if runtime in ("auto", "native"):
        native = _find_native_libreoffice_base()
        if native is not None:
            return native
        if runtime == "native":
            raise FileNotFoundError(
                "Could not locate native LibreOffice installation directory. "
                "Set LIBREOFFICE_HOME to your LibreOffice root (containing share/config/soffice.cfg/modules)."
            )

    fp = find_flatpak_libreoffice_base()
    if fp is not None:
        return fp

    raise FileNotFoundError(
        "Could not locate LibreOffice installation directory (native or Flatpak). "
        "Set LIBREOFFICE_HOME or MATERIALOFFICE_FLATPAK_BASE."
    )


def find_libreoffice_bin() -> Path:
    """Locate the native LibreOffice launcher executable across Linux distros."""
    for var in ("MATERIALOFFICE_LO_BIN", "LIBREOFFICE_BIN"):
        val = os.environ.get(var)
        if val:
            candidate = Path(val).expanduser()
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return candidate

    for cmd in ("libreoffice", "soffice"):
        found = shutil.which(cmd)
        if found:
            return Path(found)

    for fallback in (Path("/usr/bin/libreoffice"), Path("/usr/bin/soffice")):
        if fallback.is_file() and os.access(fallback, os.X_OK):
            return fallback

    base_bin = find_libreoffice_base(runtime="native") / "program" / "soffice"
    if base_bin.is_file() and os.access(base_bin, os.X_OK):
        return base_bin

    raise FileNotFoundError(
        "Could not locate libreoffice/soffice binary. "
        "Set MATERIALOFFICE_LO_BIN to the executable path."
    )


def find_config_dirs(runtime: str = "auto") -> list[Path]:
    """Return existing <lo-base>/share/config directories, deduplicated."""
    if runtime not in ("auto", "native", "flatpak"):
        raise ValueError(f"Invalid runtime {runtime!r}. Expected auto, native, or flatpak.")

    candidates: list[Path] = []
    if runtime == "flatpak":
        fp = find_flatpak_libreoffice_base()
        if fp is not None:
            candidates.append(fp / "share" / "config")
    else:
        native = _find_native_libreoffice_base()
        if native is not None:
            candidates.append(native / "share" / "config")
        for base in CANDIDATE_BASES:
            candidates.append(base / "share" / "config")
        opt_dir = Path("/opt")
        if opt_dir.is_dir():
            for base in sorted(opt_dir.glob("libreoffice*"), reverse=True):
                candidates.append(base / "share" / "config")
        if runtime == "auto":
            fp = find_flatpak_libreoffice_base()
            if fp is not None:
                candidates.append(fp / "share" / "config")

    seen: set[Path] = set()
    result: list[Path] = []
    for directory in candidates:
        if not directory.is_dir():
            continue
        resolved = directory.resolve()
        if resolved not in seen:
            seen.add(resolved)
            result.append(directory)
    return result
