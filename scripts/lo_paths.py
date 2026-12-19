#!/usr/bin/env python3
"""Multi-distro LibreOffice path discovery helpers (stdlib only)."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

CANDIDATE_BASES = (
    Path("/usr/lib/libreoffice"),
    Path("/usr/lib64/libreoffice"),
    Path("/usr/share/libreoffice"),
    Path("/usr/local/lib/libreoffice"),
)


def _is_valid_lo_base(path: Path) -> bool:
    return (path / "share" / "config" / "soffice.cfg" / "modules").is_dir()


def find_libreoffice_base() -> Path:
    """Locate the installed LibreOffice root directory across Linux distros."""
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

    raise FileNotFoundError(
        "Could not locate LibreOffice installation directory. "
        "Set LIBREOFFICE_HOME to your LibreOffice root (containing share/config/soffice.cfg/modules)."
    )


def find_libreoffice_bin() -> Path:
    """Locate the LibreOffice launcher executable across Linux distros."""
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

    base_bin = find_libreoffice_base() / "program" / "soffice"
    if base_bin.is_file() and os.access(base_bin, os.X_OK):
        return base_bin

    raise FileNotFoundError(
        "Could not locate libreoffice/soffice binary. "
        "Set MATERIALOFFICE_LO_BIN to the executable path."
    )


def find_config_dirs() -> list[Path]:
    """Return existing <lo-base>/share/config directories, deduplicated."""
    candidates: list[Path] = []
    try:
        candidates.append(find_libreoffice_base() / "share" / "config")
    except FileNotFoundError:
        pass

    for base in CANDIDATE_BASES:
        candidates.append(base / "share" / "config")

    opt_dir = Path("/opt")
    if opt_dir.is_dir():
        for base in sorted(opt_dir.glob("libreoffice*"), reverse=True):
            candidates.append(base / "share" / "config")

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
