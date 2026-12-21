#!/usr/bin/env python3
"""Build MaterialOffice Material Design 3 Rounded SVG icon extension (.oxt).

Overlays our MD3 Rounded SVGs onto the system's Colibre SVG base archives
(when available) for all 5 MD3 palettes x Light/Dark (10 iconsets total), so
switching palettes updates 100% of GTK3, canvas, and SVG icon accents cleanly.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from icons_catalog import render_catalog, wrap_svg
from lo_paths import find_config_dirs

REPO_ROOT = Path(__file__).resolve().parent.parent
OXT_ICONS_SRC_DIR = REPO_ROOT / "src" / "oxt-icons"


def _find_base_zip(filename: str, runtime: str = "auto") -> Path | None:
    for directory in find_config_dirs(runtime=runtime):
        candidate = directory / filename
        if candidate.is_file():
            return candidate
    return None


def _load_base_entries(base_zip: Path | None) -> list[tuple[str, bytes]]:
    if base_zip is None or not base_zip.is_file():
        return []
    entries: list[tuple[str, bytes]] = []
    with zipfile.ZipFile(base_zip, "r") as in_zf:
        for info in in_zf.infolist():
            entries.append((info.filename, in_zf.read(info.filename)))
    return entries


def _add_zip_bytes(
    zf: zipfile.ZipFile,
    arcname: str,
    data: bytes,
    compress_type: int = zipfile.ZIP_DEFLATED,
) -> None:
    info = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = compress_type
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def build_icon_zip(palette: dict[str, str], base_entries: list[tuple[str, bytes]]) -> tuple[bytes, int]:
    catalog = render_catalog(palette)
    overrides: dict[str, bytes] = {}
    for cmd, body in catalog.items():
        overrides[f"cmd/sc_{cmd}.svg"] = wrap_svg(body, 16).encode("utf-8")
        overrides[f"cmd/lc_{cmd}.svg"] = wrap_svg(body, 24).encode("utf-8")
        overrides[f"cmd/32/{cmd}.svg"] = wrap_svg(body, 32).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as out_zf:
        for name, data in base_entries:
            if name in overrides:
                continue
            if name == "links.txt":
                # Filter out any alias whose left-hand side would shadow our MD3 SVG,
                # while keeping aliases that point *to* our MD3 SVGs.
                kept_lines: list[str] = []
                for line in data.decode("utf-8", errors="ignore").splitlines():
                    parts = line.split()
                    if len(parts) >= 2 and parts[0] in overrides:
                        continue
                    kept_lines.append(line)
                data = ("\n".join(kept_lines) + "\n").encode("utf-8")
            _add_zip_bytes(out_zf, name, data)

        for name in sorted(overrides):
            _add_zip_bytes(out_zf, name, overrides[name])

    return buf.getvalue(), len(catalog)


def build_icons_oxt(
    all_palettes: dict[str, dict],
    dist_dir: Path,
    runtime: str = "auto",
) -> tuple[Path, int, int]:
    light_entries = _load_base_entries(_find_base_zip("images_colibre_svg.zip", runtime=runtime))
    dark_entries = _load_base_entries(_find_base_zip("images_colibre_dark_svg.zip", runtime=runtime))

    oxt_path = dist_dir / "MaterialOffice-MD3-Icons.oxt"
    desc_bytes = (OXT_ICONS_SRC_DIR / "description.xml").read_bytes()
    manifest_bytes = (OXT_ICONS_SRC_DIR / "META-INF" / "manifest.xml").read_bytes()
    paths_bytes = (OXT_ICONS_SRC_DIR / "Paths.xcu").read_bytes()

    cmd_count = 0
    iconset_count = 0
    with zipfile.ZipFile(oxt_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        _add_zip_bytes(zf, "description.xml", desc_bytes)
        _add_zip_bytes(zf, "META-INF/manifest.xml", manifest_bytes)
        _add_zip_bytes(zf, "Paths.xcu", paths_bytes)
        # Store inner icon ZIPs uncompressed to avoid double compression & speed startup
        for tokens in all_palettes.values():
            for mode, base_entries in (("light", light_entries), ("dark", dark_entries)):
                variant = tokens[mode]
                icon_bytes, count = build_icon_zip(variant["icon_palette"], base_entries)
                cmd_count = count
                _add_zip_bytes(
                    zf,
                    f"iconsets/images_{variant['icon_style']}.zip",
                    icon_bytes,
                    compress_type=zipfile.ZIP_STORED,
                )
                iconset_count += 1

    return oxt_path, cmd_count, iconset_count
