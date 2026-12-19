#!/usr/bin/env python3
"""Localization (i18n) helpers for MaterialOffice Ribbon group labels (stdlib only)."""

from __future__ import annotations

import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Mapping

SUPPORTED_LANGS = ("en", "es", "pt", "fr", "de", "it")
DEFAULT_LANG = "en"
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LABELS_PATH = REPO_ROOT / "i18n" / "labels.json"
OOR_NS = "http://openoffice.org/2001/registry"
FLATPAK_APP_ID = "org.libreoffice.LibreOffice"


def normalize_lang(raw: str | None) -> str | None:
    """Normalize locale strings like 'es_CL.UTF-8' or 'pt-BR' to a supported 2-letter code."""
    if not raw:
        return None
    cleaned = raw.strip().lower()
    if not cleaned or cleaned in ("c", "posix"):
        return None
    match = re.match(r"^([a-z]{2})(?:[_-]|$|\.)", cleaned)
    if not match:
        return None
    code = match.group(1)
    return code if code in SUPPORTED_LANGS else None


def _default_profile_dirs() -> list[Path]:
    home = Path.home()
    xdg_cfg = os.environ.get("XDG_CONFIG_HOME", "")
    if xdg_cfg and "/material-office/xdg-" not in xdg_cfg:
        native_cfg = Path(xdg_cfg)
    else:
        native_cfg = home / ".config"
    return [
        native_cfg / "libreoffice" / "4",
        home / ".var" / "app" / FLATPAK_APP_ID / "config" / "libreoffice" / "4",
    ]


def read_libreoffice_locale(profile_dirs: list[Path] | None = None) -> str | None:
    """Read ooLocale from LibreOffice's registrymodifications.xcu if present."""
    dirs = profile_dirs if profile_dirs is not None else _default_profile_dirs()
    path_attr = f"{{{OOR_NS}}}path"
    name_attr = f"{{{OOR_NS}}}name"
    for pdir in dirs:
        reg_path = pdir / "user" / "registrymodifications.xcu"
        if not reg_path.is_file():
            continue
        try:
            root = ET.parse(reg_path).getroot()
        except Exception:
            continue
        for item in root:
            if item.tag != "item" or item.get(path_attr) != "/org.openoffice.Setup/L10N":
                continue
            for child in item:
                if child.tag == "prop" and child.get(name_attr) == "ooLocale":
                    val = child.find("value")
                    if val is not None and val.text:
                        code = normalize_lang(val.text)
                        if code is not None:
                            return code
    return None


def detect_lang(
    requested: str = "auto",
    profile_dirs: list[Path] | None = None,
    env: Mapping[str, str] | None = None,
) -> str:
    """Resolve the active UI language.

    Priority:
      1. Explicit `requested` (when not 'auto')
      2. MATERIALOFFICE_LANG env var
      3. LibreOffice ooLocale from registrymodifications.xcu
      4. LC_ALL / LC_MESSAGES / LANG env vars
      5. Default 'en'
    """
    if requested != "auto":
        code = normalize_lang(requested)
        if code is None:
            valid = ", ".join(("auto",) + SUPPORTED_LANGS)
            raise ValueError(f"Unsupported language {requested!r}. Valid options: {valid}")
        return code

    environ = env if env is not None else os.environ

    env_override = normalize_lang(environ.get("MATERIALOFFICE_LANG"))
    if env_override is not None:
        return env_override

    lo_locale = read_libreoffice_locale(profile_dirs=profile_dirs)
    if lo_locale is not None:
        return lo_locale

    for key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        code = normalize_lang(environ.get(key))
        if code is not None:
            return code

    return DEFAULT_LANG


def load_labels(lang: str = DEFAULT_LANG, labels_path: Path | None = None) -> dict[str, str]:
    """Load Ribbon group labels for the given language (falling back to English)."""
    path = labels_path if labels_path is not None else DEFAULT_LABELS_PATH
    data = json.loads(path.read_text(encoding="utf-8"))
    code = normalize_lang(lang) or DEFAULT_LANG
    fallback = data[DEFAULT_LANG]
    selected = data.get(code, fallback)
    return {key: selected.get(key, val) for key, val in fallback.items()}
