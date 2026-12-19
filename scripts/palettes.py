#!/usr/bin/env python3
"""MaterialOffice MD3 palette loader and manifest builder (stdlib only)."""

from __future__ import annotations

import json
from pathlib import Path

PALETTE_ORDER = ("blue", "teal", "violet", "green", "graphite")
DEFAULT_PALETTE = "blue"
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TOKENS_DIR = REPO_ROOT / "tokens"


def load_palette(name: str, tokens_dir: Path | None = None) -> dict:
    """Load a single palette token file by name."""
    if name not in PALETTE_ORDER:
        valid = ", ".join(PALETTE_ORDER)
        raise ValueError(f"Unknown palette {name!r}. Valid palettes: {valid}")
    base = tokens_dir if tokens_dir is not None else DEFAULT_TOKENS_DIR
    path = base / f"md3-{name}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Palette token file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_all_palettes(tokens_dir: Path | None = None) -> dict[str, dict]:
    """Load all registered MD3 palettes in canonical order."""
    return {name: load_palette(name, tokens_dir) for name in PALETTE_ORDER}


def build_palettes_manifest(palettes: dict[str, dict]) -> dict:
    """Build a compact runtime manifest consumed by sync_profile.py and launchers."""
    manifest: dict[str, dict] = {}
    for name, tokens in palettes.items():
        manifest[name] = {
            "label": tokens.get("meta", {}).get("palette_label", name.capitalize()),
            "light": {
                "scheme_name": tokens["light"]["scheme_name"],
                "gtk_theme_name": tokens["light"]["gtk_theme_name"],
                "icon_style": tokens["light"]["icon_style"],
            },
            "dark": {
                "scheme_name": tokens["dark"]["scheme_name"],
                "gtk_theme_name": tokens["dark"]["gtk_theme_name"],
                "icon_style": tokens["dark"]["icon_style"],
            },
        }
    return manifest
