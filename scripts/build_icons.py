#!/usr/bin/env python3
"""Build MaterialOffice Material Design 3 Rounded SVG icon extension (.oxt).

Overlays our MD3 Rounded SVGs onto the system's Colibre SVG base archives
(when available) so 100% of LibreOffice's 4,500+ icons remain covered with
consistent Light/Dark polarity.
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


def build_icon_zip(palette: dict[str, str], base_zip: Path | None) -> tuple[bytes, int]:
    catalog = render_catalog(palette)
    overrides: dict[str, bytes] = {}
    for cmd, body in catalog.items():
        overrides[f"cmd/sc_{cmd}.svg"] = wrap_svg(body, 16).encode("utf-8")
        overrides[f"cmd/lc_{cmd}.svg"] = wrap_svg(body, 24).encode("utf-8")
        overrides[f"cmd/32/{cmd}.svg"] = wrap_svg(body, 32).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as out_zf:
        if base_zip is not None and base_zip.is_file():
            with zipfile.ZipFile(base_zip, "r") as in_zf:
                for info in in_zf.infolist():
                    name = info.filename
                    if name in overrides:
                        continue
                    data = in_zf.read(name)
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


def build_icons_oxt(tokens: dict, dist_dir: Path, runtime: str = "auto") -> tuple[Path, int]:
    light_base = _find_base_zip("images_colibre_svg.zip", runtime=runtime)
    dark_base = _find_base_zip("images_colibre_dark_svg.zip", runtime=runtime)

    light_bytes, count = build_icon_zip(tokens["light"]["icon_palette"], light_base)
    dark_bytes, _ = build_icon_zip(tokens["dark"]["icon_palette"], dark_base)

    oxt_path = dist_dir / "MaterialOffice-MD3-Icons.oxt"
    desc_bytes = (OXT_ICONS_SRC_DIR / "description.xml").read_bytes()
    manifest_bytes = (OXT_ICONS_SRC_DIR / "META-INF" / "manifest.xml").read_bytes()
    paths_bytes = (OXT_ICONS_SRC_DIR / "Paths.xcu").read_bytes()

    with zipfile.ZipFile(oxt_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        _add_zip_bytes(zf, "description.xml", desc_bytes)
        _add_zip_bytes(zf, "META-INF/manifest.xml", manifest_bytes)
        _add_zip_bytes(zf, "Paths.xcu", paths_bytes)
        # Store inner icon ZIPs uncompressed to avoid double compression & speed startup
        _add_zip_bytes(
            zf,
            f"iconsets/images_{tokens['light']['icon_style']}.zip",
            light_bytes,
            compress_type=zipfile.ZIP_STORED,
        )
        _add_zip_bytes(
            zf,
            f"iconsets/images_{tokens['dark']['icon_style']}.zip",
            dark_bytes,
            compress_type=zipfile.ZIP_STORED,
        )

    return oxt_path, count
