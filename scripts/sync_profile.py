#!/usr/bin/env python3
"""Safely and atomically sync LibreOffice Appearance settings with MD3 mode.

Updates only the 4 Appearance/ColorScheme/SymbolStyle entries inside
<profile-dir>/user/registrymodifications.xcu while preserving all other
user settings and XML namespaces intact.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

OOR_NS = "http://openoffice.org/2001/registry"
XS_NS = "http://www.w3.org/2001/XMLSchema"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"

DEFAULT_TOKENS = {
    "blue": {
        "light": {
            "scheme_name": "MaterialOffice MD3 Light",
            "icon_style": "materialoffice_md3_svg",
        },
        "dark": {
            "scheme_name": "MaterialOffice MD3 Dark",
            "icon_style": "materialoffice_md3_dark_svg",
        },
    },
    "teal": {
        "light": {
            "scheme_name": "MaterialOffice MD3 Teal Light",
            "icon_style": "materialoffice_md3_teal_svg",
        },
        "dark": {
            "scheme_name": "MaterialOffice MD3 Teal Dark",
            "icon_style": "materialoffice_md3_teal_dark_svg",
        },
    },
    "violet": {
        "light": {
            "scheme_name": "MaterialOffice MD3 Violet Light",
            "icon_style": "materialoffice_md3_violet_svg",
        },
        "dark": {
            "scheme_name": "MaterialOffice MD3 Violet Dark",
            "icon_style": "materialoffice_md3_violet_dark_svg",
        },
    },
    "green": {
        "light": {
            "scheme_name": "MaterialOffice MD3 Green Light",
            "icon_style": "materialoffice_md3_green_svg",
        },
        "dark": {
            "scheme_name": "MaterialOffice MD3 Green Dark",
            "icon_style": "materialoffice_md3_green_dark_svg",
        },
    },
    "graphite": {
        "light": {
            "scheme_name": "MaterialOffice MD3 Graphite Light",
            "icon_style": "materialoffice_md3_graphite_svg",
        },
        "dark": {
            "scheme_name": "MaterialOffice MD3 Graphite Dark",
            "icon_style": "materialoffice_md3_graphite_dark_svg",
        },
    },
}


def load_mode_settings(
    mode: str,
    palette: str = "blue",
    tokens_path: Path | None = None,
    palettes_path: Path | None = None,
) -> tuple[str, str, str]:
    fallback = DEFAULT_TOKENS.get(palette, DEFAULT_TOKENS["blue"])[mode]
    scheme_name = fallback["scheme_name"]
    icon_style = fallback["icon_style"]
    if palettes_path is not None and palettes_path.is_file():
        palettes = json.loads(palettes_path.read_text(encoding="utf-8"))
        variant = palettes.get(palette, {}).get(mode, {})
        if variant:
            scheme_name = variant.get("scheme_name", scheme_name)
            icon_style = variant.get("icon_style", icon_style)
            appearance_code = "1" if mode == "light" else "2"
            return scheme_name, appearance_code, icon_style
    if tokens_path is not None and tokens_path.is_file() and palette == "blue":
        data = json.loads(tokens_path.read_text(encoding="utf-8"))
        variant = data.get(mode, {})
        scheme_name = variant.get("scheme_name", scheme_name)
        icon_style = variant.get("icon_style", icon_style)
    appearance_code = "1" if mode == "light" else "2"
    return scheme_name, appearance_code, icon_style


def register_namespaces(reg_path: Path | None) -> dict[str, str]:
    namespaces: dict[str, str] = {
        "oor": OOR_NS,
        "xs": XS_NS,
        "xsi": XSI_NS,
    }
    if reg_path is not None and reg_path.is_file():
        for _event, (prefix, uri) in ET.iterparse(reg_path, events=("start-ns",)):
            if prefix and prefix not in namespaces:
                namespaces[prefix] = uri
    for prefix, uri in namespaces.items():
        ET.register_namespace(prefix, uri)
    return namespaces


def make_item(oor_path: str, prop_name: str, value: str) -> ET.Element:
    item = ET.Element("item")
    item.set(f"{{{OOR_NS}}}path", oor_path)
    prop = ET.SubElement(item, "prop")
    prop.set(f"{{{OOR_NS}}}name", prop_name)
    prop.set(f"{{{OOR_NS}}}op", "fuse")
    val = ET.SubElement(prop, "value")
    val.text = value
    return item


def upsert_item(root: ET.Element, oor_path: str, prop_name: str, value: str) -> None:
    path_attr = f"{{{OOR_NS}}}path"
    name_attr = f"{{{OOR_NS}}}name"
    matches: list[tuple[ET.Element, ET.Element]] = []

    for child in list(root):
        if child.tag != "item":
            continue
        if child.get(path_attr) != oor_path:
            continue
        prop = None
        for sub in child:
            if sub.tag == "prop" and sub.get(name_attr) == prop_name:
                prop = sub
                break
        if prop is not None:
            matches.append((child, prop))

    if matches:
        first_item, first_prop = matches[0]
        val = first_prop.find("value")
        if val is None:
            val = ET.SubElement(first_prop, "value")
        val.text = value
        # Deduplicate only if multiple items target the exact same path+prop
        for dup_item, dup_prop in matches[1:]:
            if len(dup_item) == 1:
                root.remove(dup_item)
            else:
                dup_item.remove(dup_prop)
    else:
        root.append(make_item(oor_path, prop_name, value))


def _read_current_props(reg_path: Path) -> dict[tuple[str, str], str]:
    if not reg_path.is_file():
        return {}
    try:
        root = ET.parse(reg_path).getroot()
    except Exception:
        return {}
    path_attr = f"{{{OOR_NS}}}path"
    name_attr = f"{{{OOR_NS}}}name"
    props: dict[tuple[str, str], str] = {}
    for child in root:
        if child.tag != "item":
            continue
        p = child.get(path_attr, "")
        for sub in child:
            if sub.tag == "prop":
                val = sub.find("value")
                props[(p, sub.get(name_attr, ""))] = val.text if val is not None and val.text is not None else ""
    return props


def detect_profile_scheme(
    profile_dir: Path,
    palettes_path: Path | None = None,
) -> tuple[str, str, str] | None:
    """Return (palette, mode, scheme_name) if CurrentColorScheme matches a MaterialOffice scheme."""
    reg_path = profile_dir / "user" / "registrymodifications.xcu"
    current = _read_current_props(reg_path)
    active_scheme = current.get(("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme"), "")
    if not active_scheme:
        return None

    source: dict = DEFAULT_TOKENS
    if palettes_path is not None and palettes_path.is_file():
        source = json.loads(palettes_path.read_text(encoding="utf-8"))

    for pname, pdata in source.items():
        for mode in ("light", "dark"):
            variant = pdata.get(mode, {})
            if variant.get("scheme_name") == active_scheme:
                return pname, mode, active_scheme
    return None


def is_profile_synced(
    mode: str,
    profile_dir: Path,
    tokens_path: Path | None,
    palette: str = "blue",
    palettes_path: Path | None = None,
) -> bool:
    reg_path = profile_dir / "user" / "registrymodifications.xcu"
    scheme_name, appearance_code, icon_style = load_mode_settings(
        mode, palette=palette, tokens_path=tokens_path, palettes_path=palettes_path
    )
    expected = {
        ("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme"): scheme_name,
        ("/org.openoffice.Office.Common/Appearance", "LibreOfficeTheme"): "1",
        ("/org.openoffice.Office.Common/Appearance", "ApplicationAppearance"): appearance_code,
        ("/org.openoffice.Office.Common/Misc", "SymbolStyle"): icon_style,
    }
    current = _read_current_props(reg_path)
    return all(current.get(k) == v for k, v in expected.items())


def sync_profile(
    mode: str,
    profile_dir: Path,
    tokens_path: Path | None,
    palette: str = "blue",
    palettes_path: Path | None = None,
) -> Path:
    user_dir = profile_dir / "user"
    user_dir.mkdir(parents=True, exist_ok=True)
    reg_path = user_dir / "registrymodifications.xcu"
    bak_path = user_dir / "registrymodifications.xcu.materialoffice.bak"

    scheme_name, appearance_code, icon_style = load_mode_settings(
        mode, palette=palette, tokens_path=tokens_path, palettes_path=palettes_path
    )
    targets = [
        ("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme", scheme_name),
        ("/org.openoffice.Office.Common/Appearance", "LibreOfficeTheme", "1"),
        ("/org.openoffice.Office.Common/Appearance", "ApplicationAppearance", appearance_code),
        ("/org.openoffice.Office.Common/Misc", "SymbolStyle", icon_style),
    ]

    if reg_path.is_file():
        if not bak_path.exists():
            shutil.copy2(reg_path, bak_path)
        namespaces = register_namespaces(reg_path)
        tree = ET.parse(reg_path)
        root = tree.getroot()
    else:
        namespaces = register_namespaces(None)
        root = ET.Element(f"{{{OOR_NS}}}items")
        tree = ET.ElementTree(root)

    for oor_path, prop_name, value in targets:
        upsert_item(root, oor_path, prop_name, value)

    # Preserve all namespace declarations on the root <oor:items> tag (including unused ones)
    xml_body = ET.tostring(root, encoding="unicode")
    open_end = xml_body.find(">")
    if open_end != -1:
        open_tag = xml_body[:open_end]
        missing = [
            f'xmlns:{prefix}="{uri}"'
            for prefix, uri in namespaces.items()
            if f'xmlns:{prefix}="' not in open_tag
        ]
        if missing:
            xml_body = f"{open_tag} {' '.join(missing)}{xml_body[open_end:]}"
    output = f'<?xml version="1.0" encoding="UTF-8"?>\n{xml_body}\n'

    fd, tmp_name = tempfile.mkstemp(prefix=".registrymodifications.", suffix=".tmp", dir=user_dir)
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(output)
        os.replace(tmp_path, reg_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return reg_path


def default_profile_dir() -> Path:
    xdg_cfg = os.environ.get("XDG_CONFIG_HOME", "")
    if xdg_cfg and "/material-office/xdg-" not in xdg_cfg:
        base = Path(xdg_cfg)
    else:
        base = Path.home() / ".config"
    return base / "libreoffice" / "4"


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync LibreOffice appearance with MaterialOffice mode.")
    parser.add_argument("--mode", choices=("light", "dark"), required=False)
    parser.add_argument("--palette", choices=tuple(DEFAULT_TOKENS.keys()), default="blue")
    parser.add_argument("--profile-dir", type=Path, default=default_profile_dir())
    parser.add_argument("--tokens", type=Path, default=None)
    parser.add_argument("--palettes", type=Path, default=None)
    parser.add_argument(
        "--check-needed",
        action="store_true",
        help="Exit 0 if profile already matches mode/palette, 2 if update is needed",
    )
    parser.add_argument(
        "--detect-scheme",
        action="store_true",
        help="Print '<palette> <mode> <scheme_name>' if CurrentColorScheme is a MaterialOffice scheme",
    )
    parser.add_argument(
        "--print-scheme",
        action="store_true",
        help="Print the resolved scheme_name for --mode and --palette and exit",
    )
    args = parser.parse_args()

    if args.detect_scheme:
        detected = detect_profile_scheme(args.profile_dir, palettes_path=args.palettes)
        if detected is None:
            raise SystemExit(1)
        pname, mode, scheme_name = detected
        print(f"{pname} {mode} {scheme_name}")
        return

    if not args.mode:
        parser.error("--mode is required unless --detect-scheme is passed")

    if args.print_scheme:
        scheme_name, _app, _icon = load_mode_settings(
            args.mode,
            palette=args.palette,
            tokens_path=args.tokens,
            palettes_path=args.palettes,
        )
        print(scheme_name)
        return

    if args.check_needed:
        synced = is_profile_synced(
            args.mode,
            args.profile_dir,
            args.tokens,
            palette=args.palette,
            palettes_path=args.palettes,
        )
        raise SystemExit(0 if synced else 2)

    sync_profile(args.mode, args.profile_dir, args.tokens, palette=args.palette, palettes_path=args.palettes)


if __name__ == "__main__":
    main()
