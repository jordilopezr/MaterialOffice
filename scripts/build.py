#!/usr/bin/env python3
"""Build MaterialOffice Material Design 3 artifacts across all 5 MD3 palettes."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import string
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_icons import build_icons_oxt
from build_notebookbar import build_notebookbars
from i18n import SUPPORTED_LANGS, detect_lang
from lo_paths import detect_runtime
from palettes import (
    DEFAULT_PALETTE,
    PALETTE_ORDER,
    build_palettes_manifest,
    load_all_palettes,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
CSS_TEMPLATE_PATH = REPO_ROOT / "src" / "gtk3" / "md3-base.css.tmpl"
OVERRIDE_TEMPLATE_PATH = REPO_ROOT / "src" / "gtk3" / "md3-override.css.tmpl"
OXT_SRC_DIR = REPO_ROOT / "src" / "oxt"
LAUNCHER_SRC_PATH = REPO_ROOT / "scripts" / "material-office-launch"
SYNC_SRC_PATH = REPO_ROOT / "scripts" / "sync_profile.py"
SETUP_SHARE_SRC_PATH = REPO_ROOT / "scripts" / "setup_lo_share.py"
LO_PATHS_SRC_PATH = REPO_ROOT / "scripts" / "lo_paths.py"
DIST_DIR = REPO_ROOT / "dist"


def hex_to_lo_int(hex_color: str) -> int:
    value = hex_color.strip()
    if value.startswith("#"):
        value = value[1:]
    if len(value) != 6:
        raise ValueError(f"Expected 6-digit hex color, got: {hex_color!r}")
    return int(value, 16)


def build_index_theme(theme_name: str, display_name: str, comment: str) -> str:
    return (
        "[Desktop Entry]\n"
        "Type=X-GNOME-Metatheme\n"
        f"Name={display_name}\n"
        f"Comment={comment}\n"
        "Encoding=UTF-8\n"
        "\n"
        "[X-GNOME-Metatheme]\n"
        f"GtkTheme={theme_name}\n"
        "MetacityTheme=Adwaita\n"
        "IconTheme=Adwaita\n"
        "CursorTheme=Adwaita\n"
        "ButtonLayout=close,minimize,maximize:\n"
    )


def build_gtk_themes(all_palettes: dict[str, dict]) -> int:
    tmpl = string.Template(CSS_TEMPLATE_PATH.read_text(encoding="utf-8"))
    themes_root = DIST_DIR / "gtk-themes"
    themes_root.mkdir(parents=True, exist_ok=True)
    built = 0

    for name, tokens in all_palettes.items():
        label = tokens.get("meta", {}).get("palette_label", name.capitalize())
        for key, mode_label in (("light", "Light"), ("dark", "Dark")):
            variant = tokens[key]
            theme_name = variant["gtk_theme_name"]
            theme_dir = themes_root / theme_name
            gtk3_dir = theme_dir / "gtk-3.0"
            gtk3_dir.mkdir(parents=True, exist_ok=True)

            display_name = variant["scheme_name"]
            comment = f"Material Design 3 {label} ({mode_label}) theme for LibreOffice (GTK3)"
            css_content = tmpl.substitute(variant)
            (gtk3_dir / "gtk.css").write_text(css_content, encoding="utf-8")
            (theme_dir / "index.theme").write_text(
                build_index_theme(theme_name, display_name, comment),
                encoding="utf-8",
            )
            built += 1
    return built


def build_gtk_overrides(all_palettes: dict[str, dict]) -> int:
    tmpl = string.Template(OVERRIDE_TEMPLATE_PATH.read_text(encoding="utf-8"))
    overrides_root = DIST_DIR / "gtk-overrides"
    overrides_root.mkdir(parents=True, exist_ok=True)
    built = 0

    for name, tokens in all_palettes.items():
        palette_dir = overrides_root / name
        palette_dir.mkdir(parents=True, exist_ok=True)
        for key in ("light", "dark"):
            css_content = tmpl.substitute(tokens[key])
            (palette_dir / f"{key}.css").write_text(css_content, encoding="utf-8")
            built += 1
    return built


def _color_node(name: str, hex_value: str, visible: bool | None = None) -> str:
    color_int = hex_to_lo_int(hex_value)
    lines = [f'        <node oor:name="{escape(name)}">']
    if visible is not None:
        vis_str = "true" if visible else "false"
        lines.append(
            f'          <prop oor:name="IsVisible" oor:type="xs:boolean"><value>{vis_str}</value></prop>'
        )
    lines.append(
        f'          <prop oor:name="Color" oor:type="xs:int"><value>{color_int}</value></prop>'
    )
    lines.append("        </node>")
    return "\n".join(lines)


def _build_scheme_xml(v: dict) -> str:
    entries = [
        # Document / Canvas
        ("DocColor", v["doc_bg"], None),
        ("DocBoundaries", v["doc_boundaries"], None),
        ("AppBackground", v["app_bg"], None),
        ("TableBoundaries", v["table_boundaries"], None),
        ("FontColor", v["doc_text"], None),
        ("Links", v["link"], True),
        ("LinksVisited", v["link_visited"], True),
        ("Shadow", v["shadow"], None),
        # Calc
        ("CalcGrid", v["calc_grid"], None),
        ("CalcCellFocus", v["calc_focus"], None),
        ("CalcPageBreak", v["primary"], None),
        ("CalcPageBreakManual", v["primary"], None),
        ("CalcPageBreakAutomatic", v["outline"], None),
        ("CalcNotesBackground", v["calc_notes_bg"], None),
        ("CalcComments", v["calc_comments"], None),
        # Application UI (LibreOffice 25.2+)
        ("WindowColor", v["surface_container"], None),
        ("WindowTextColor", v["on_surface"], None),
        ("BaseColor", v["surface_container_lowest"], None),
        ("ButtonColor", v["surface_container_high"], None),
        ("ButtonTextColor", v["on_surface"], None),
        ("AccentColor", v["primary_container"], None),
        ("DisabledColor", v["disabled_bg"], None),
        ("DisabledTextColor", v["disabled_text"], None),
        ("ShadowColor", v["shadow"], None),
        ("SeparatorColor", v["outline_subtle"], None),
        ("FaceColor", v["ribbon_card_bg"], None),
        ("ActiveColor", v["primary_container"], None),
        ("ActiveTextColor", v["on_primary_container"], None),
        ("ActiveBorderColor", v["primary"], None),
        ("FieldColor", v["surface_container_lowest"], None),
        ("MenuBarColor", v["surface_container"], None),
        ("MenuBarTextColor", v["on_surface"], None),
        ("MenuBarHighlightColor", v["primary_container"], None),
        ("MenuBarHighlightTextColor", v["on_primary_container"], None),
        ("MenuColor", v["menu_bg"], None),
        ("MenuTextColor", v["on_surface"], None),
        ("MenuHighlightColor", v["primary_container"], None),
        ("MenuHighlightTextColor", v["on_primary_container"], None),
        ("MenuBorderColor", v["outline_subtle"], None),
        ("InactiveColor", v["surface_container"], None),
        ("InactiveTextColor", v["on_surface_variant"], None),
        ("InactiveBorderColor", v["outline_subtle"], None),
    ]
    body = "\n".join(_color_node(name, hx, vis) for name, hx, vis in entries)
    scheme_name = escape(v["scheme_name"])
    return (
        f'      <node oor:name="{scheme_name}" oor:op="replace">\n'
        f"{body}\n"
        "      </node>"
    )


def build_color_schemes_xcu(all_palettes: dict[str, dict], default_palette: str) -> str:
    default_scheme = escape(all_palettes[default_palette]["light"]["scheme_name"])
    schemes_xml_parts: list[str] = []
    for tokens in all_palettes.values():
        schemes_xml_parts.append(_build_scheme_xml(tokens["light"]))
        schemes_xml_parts.append(_build_scheme_xml(tokens["dark"]))
    schemes_xml = "\n".join(schemes_xml_parts)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<oor:component-data xmlns:oor="http://openoffice.org/2001/registry"\n'
        '                    xmlns:xs="http://www.w3.org/2001/XMLSchema"\n'
        '                    oor:name="UI"\n'
        '                    oor:package="org.openoffice.Office">\n'
        '  <node oor:name="ColorScheme">\n'
        '    <prop oor:name="CurrentColorScheme" oor:type="xs:string">\n'
        f"      <value>{default_scheme}</value>\n"
        "    </prop>\n"
        '    <node oor:name="ColorSchemes">\n'
        f"{schemes_xml}\n"
        "    </node>\n"
        "  </node>\n"
        "</oor:component-data>\n"
    )


def build_common_xcu() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<oor:component-data xmlns:oor="http://openoffice.org/2001/registry"\n'
        '                    xmlns:xs="http://www.w3.org/2001/XMLSchema"\n'
        '                    oor:name="Common"\n'
        '                    oor:package="org.openoffice.Office">\n'
        '  <node oor:name="Misc" oor:op="fuse">\n'
        '    <prop oor:name="NotebookbarColorTransparency" oor:type="xs:int">\n'
        "      <value>255</value>\n"
        "    </prop>\n"
        "  </node>\n"
        "</oor:component-data>\n"
    )


def build_toolbar_mode_xcu() -> str:
    apps = ["Writer", "Calc", "Impress", "Draw"]
    app_nodes = "\n".join(
        f'    <node oor:name="{app}" oor:op="fuse">\n'
        '      <prop oor:name="Active" oor:type="xs:string">\n'
        "        <value>Tabbed</value>\n"
        "      </prop>\n"
        "    </node>"
        for app in apps
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<oor:component-data xmlns:oor="http://openoffice.org/2001/registry"\n'
        '                    xmlns:xs="http://www.w3.org/2001/XMLSchema"\n'
        '                    oor:name="ToolbarMode"\n'
        '                    oor:package="org.openoffice.Office.UI">\n'
        '  <prop oor:name="ActiveWriter" oor:type="xs:string">\n'
        "    <value>notebookbar.ui</value>\n"
        "  </prop>\n"
        '  <prop oor:name="ActiveCalc" oor:type="xs:string">\n'
        "    <value>notebookbar.ui</value>\n"
        "  </prop>\n"
        '  <prop oor:name="ActiveImpress" oor:type="xs:string">\n'
        "    <value>notebookbar.ui</value>\n"
        "  </prop>\n"
        '  <prop oor:name="ActiveDraw" oor:type="xs:string">\n'
        "    <value>notebookbar.ui</value>\n"
        "  </prop>\n"
        '  <node oor:name="Applications">\n'
        f"{app_nodes}\n"
        "  </node>\n"
        "</oor:component-data>\n"
    )


def _add_zip_bytes(zf: zipfile.ZipFile, arcname: str, data: bytes) -> None:
    info = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def build_oxt(all_palettes: dict[str, dict], default_palette: str) -> Path:
    oxt_path = DIST_DIR / "MaterialOffice-MD3.oxt"
    desc_bytes = (OXT_SRC_DIR / "description.xml").read_bytes()
    manifest_bytes = (OXT_SRC_DIR / "META-INF" / "manifest.xml").read_bytes()
    colors_bytes = build_color_schemes_xcu(all_palettes, default_palette).encode("utf-8")
    toolbar_bytes = build_toolbar_mode_xcu().encode("utf-8")
    common_bytes = build_common_xcu().encode("utf-8")

    with zipfile.ZipFile(oxt_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        _add_zip_bytes(zf, "description.xml", desc_bytes)
        _add_zip_bytes(zf, "META-INF/manifest.xml", manifest_bytes)
        _add_zip_bytes(zf, "registry/ColorSchemes.xcu", colors_bytes)
        _add_zip_bytes(zf, "registry/ToolbarMode.xcu", toolbar_bytes)
        _add_zip_bytes(zf, "registry/Common.xcu", common_bytes)

    return oxt_path


def build_launcher() -> Path:
    bin_dir = DIST_DIR / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    dest = bin_dir / "material-office"
    shutil.copyfile(LAUNCHER_SRC_PATH, dest)
    os.chmod(dest, 0o755)
    return dest


def build_share(all_palettes: dict[str, dict], selected_palette: str) -> Path:
    share_dir = DIST_DIR / "share"
    share_dir.mkdir(parents=True, exist_ok=True)

    sync_dest = share_dir / "sync_profile.py"
    shutil.copyfile(SYNC_SRC_PATH, sync_dest)
    os.chmod(sync_dest, 0o755)

    tokens_dest = share_dir / "tokens.json"
    tokens_dest.write_text(
        json.dumps(all_palettes[selected_palette], indent=2) + "\n",
        encoding="utf-8",
    )
    os.chmod(tokens_dest, 0o644)

    palettes_dest = share_dir / "palettes.json"
    palettes_dest.write_text(
        json.dumps(build_palettes_manifest(all_palettes), indent=2) + "\n",
        encoding="utf-8",
    )
    os.chmod(palettes_dest, 0o644)

    setup_share_dest = share_dir / "setup_lo_share.py"
    shutil.copyfile(SETUP_SHARE_SRC_PATH, setup_share_dest)
    os.chmod(setup_share_dest, 0o755)

    lo_paths_dest = share_dir / "lo_paths.py"
    shutil.copyfile(LO_PATHS_SRC_PATH, lo_paths_dest)
    os.chmod(lo_paths_dest, 0o644)

    i18n_dest = share_dir / "i18n.py"
    shutil.copyfile(SCRIPTS_DIR / "i18n.py", i18n_dest)
    os.chmod(i18n_dest, 0o644)
    return share_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Build MaterialOffice MD3 artifacts.")
    parser.add_argument(
        "--palette",
        choices=PALETTE_ORDER,
        default=DEFAULT_PALETTE,
        help="Default palette for CurrentColorScheme and SVG icon accents (default: blue)",
    )
    parser.add_argument(
        "--lang",
        choices=("auto",) + SUPPORTED_LANGS,
        default="auto",
        help="Language for custom Ribbon group labels (default: auto)",
    )
    parser.add_argument(
        "--runtime",
        choices=("auto", "native", "flatpak"),
        default="auto",
        help="LibreOffice runtime to build against (default: auto)",
    )
    parser.add_argument(
        "--list-palettes",
        action="store_true",
        help="List available MD3 color palettes and exit",
    )
    args = parser.parse_args()

    all_palettes = load_all_palettes()
    if args.list_palettes:
        for name, tokens in all_palettes.items():
            label = tokens.get("meta", {}).get("palette_label", name.capitalize())
            light_p = tokens["light"]["primary"]
            dark_p = tokens["dark"]["primary"]
            print(f"{name:10s} {label:10s} light={light_p}  dark={dark_p}")
        return

    selected_palette = args.palette
    selected_tokens = all_palettes[selected_palette]
    effective_lang = detect_lang(args.lang)
    effective_runtime = detect_runtime(args.runtime)

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    theme_count = build_gtk_themes(all_palettes)
    override_count = build_gtk_overrides(all_palettes)
    oxt_path = build_oxt(all_palettes, selected_palette)
    icons_oxt_path, icon_count, iconset_count = build_icons_oxt(all_palettes, DIST_DIR, runtime=effective_runtime)
    notebookbar_paths = build_notebookbars(DIST_DIR, lang=effective_lang, runtime=effective_runtime)
    launcher_path = build_launcher()
    share_dir = build_share(all_palettes, selected_palette)

    print(f"Built GTK3 themes:      {theme_count} ({len(all_palettes)} palettes x 2 modes)")
    print(f"Built GTK3 overrides:   {override_count} files in {DIST_DIR / 'gtk-overrides'}")
    print(f"Built OXT extension:    {oxt_path} ({len(all_palettes) * 2} color schemes, default={selected_palette})")
    print(f"Built Icons OXT:        {icons_oxt_path} ({icon_count} MD3 commands x 3 sizes x {iconset_count} iconsets, runtime={effective_runtime})")
    print(f"Built Notebookbar UIs:  {len(notebookbar_paths)} modules (lang={effective_lang}, runtime={effective_runtime})")
    print(f"Built launcher:         {launcher_path}")
    print(f"Built share files:      {share_dir}")


if __name__ == "__main__":
    main()
