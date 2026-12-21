#!/usr/bin/env python3
"""Automated verification suite for MaterialOffice Material Design 3."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from icons_catalog import render_catalog
from i18n import SUPPORTED_LANGS, detect_lang
from lo_paths import (
    FLATPAK_APP_ID,
    FLATPAK_SANDBOX_LO_BASE,
    find_libreoffice_base,
    find_libreoffice_bin,
)
from palettes import PALETTE_ORDER, load_all_palettes


def _wcag_luminance(hex_color: str) -> float:
    hx = hex_color.lstrip("#")
    channels = []
    for idx in (0, 2, 4):
        c = int(hx[idx : idx + 2], 16) / 255.0
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def _contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = _wcag_luminance(fg_hex)
    l2 = _wcag_luminance(bg_hex)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)

DIST_DIR = REPO_ROOT / "dist"
OXT_PATH = DIST_DIR / "MaterialOffice-MD3.oxt"
ICONS_OXT_PATH = DIST_DIR / "MaterialOffice-MD3-Icons.oxt"
OOR_NS = "http://openoffice.org/2001/registry"


def check(label: str, condition: bool, detail: str = "") -> None:
    if not condition:
        msg = f"FAIL: {label}"
        if detail:
            msg += f" — {detail}"
        raise RuntimeError(msg)
    print(f"PASS: {label}")


def run_build() -> None:
    res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build.py")],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    check("build.py exits 0", res.returncode == 0, res.stderr.strip() or res.stdout.strip())
    check("dist/MaterialOffice-MD3.oxt exists", OXT_PATH.is_file())
    check("dist/MaterialOffice-MD3-Icons.oxt exists", ICONS_OXT_PATH.is_file())
    check("dist/bin/material-office exists", (DIST_DIR / "bin" / "material-office").is_file())
    check("dist/share/sync_profile.py exists", (DIST_DIR / "share" / "sync_profile.py").is_file())
    check("dist/share/setup_lo_share.py exists", (DIST_DIR / "share" / "setup_lo_share.py").is_file())
    check("dist/share/lo_paths.py exists", (DIST_DIR / "share" / "lo_paths.py").is_file())
    check("dist/share/tokens.json exists", (DIST_DIR / "share" / "tokens.json").is_file())
    check("dist/share/palettes.json exists", (DIST_DIR / "share" / "palettes.json").is_file())
    check("dist/share/i18n.py exists", (DIST_DIR / "share" / "i18n.py").is_file())


def verify_tokens_and_oxt() -> None:
    all_palettes = load_all_palettes()
    check(
        "all 5 MD3 palettes load cleanly",
        tuple(all_palettes.keys()) == PALETTE_ORDER and len(all_palettes) == 5,
        str(list(all_palettes.keys())),
    )

    ref_light_keys = set(all_palettes["blue"]["light"].keys())
    ref_dark_keys = set(all_palettes["blue"]["dark"].keys())
    for name, pdata in all_palettes.items():
        check(
            f"palette {name} light/dark key parity",
            set(pdata["light"].keys()) == ref_light_keys and set(pdata["dark"].keys()) == ref_dark_keys,
        )
        for mode in ("light", "dark"):
            v = pdata[mode]
            for fg_key, bg_key in (
                ("on_primary", "primary"),
                ("on_primary_container", "primary_container"),
                ("on_surface", "surface_container"),
                ("doc_text", "doc_bg"),
            ):
                ratio = _contrast_ratio(v[fg_key], v[bg_key])
                check(
                    f"palette {name}/{mode} WCAG contrast {fg_key}/{bg_key} >= 4.5 ({ratio:.2f}:1)",
                    ratio >= 4.5,
                    f"{v[fg_key]} on {v[bg_key]} = {ratio:.2f}:1",
                )

    tokens = all_palettes["blue"]

    required_entries = {
        "description.xml",
        "META-INF/manifest.xml",
        "registry/ColorSchemes.xcu",
        "registry/ToolbarMode.xcu",
        "registry/Common.xcu",
    }
    with zipfile.ZipFile(OXT_PATH, "r") as zf:
        names = set(zf.namelist())
        check(
            "OXT contains required entries",
            required_entries.issubset(names),
            f"missing={required_entries - names}",
        )
        for name in sorted(names):
            if name.endswith((".xml", ".xcu")):
                ET.fromstring(zf.read(name))
        check("All XML/XCU entries parse cleanly", True)

        colors_root = ET.fromstring(zf.read("registry/ColorSchemes.xcu"))
        check(
            "ColorSchemes.xcu targets org.openoffice.Office/UI",
            colors_root.attrib.get(f"{{{OOR_NS}}}package") == "org.openoffice.Office"
            and colors_root.attrib.get(f"{{{OOR_NS}}}name") == "UI",
            str(colors_root.attrib),
        )
        ns = {"oor": OOR_NS}
        colors_node = colors_root.find("node[@oor:name='ColorScheme']", ns)
        schemes_node = (
            colors_node.find("node[@oor:name='ColorSchemes']", ns)
            if colors_node is not None
            else None
        )
        scheme_names = (
            {child.attrib.get(f"{{{OOR_NS}}}name") for child in schemes_node}
            if schemes_node is not None
            else set()
        )
        expected_schemes = {
            pdata[mode]["scheme_name"]
            for pdata in all_palettes.values()
            for mode in ("light", "dark")
        }
        check(
            "ColorSchemes.xcu defines all 10 schemes (5 palettes x Light/Dark)",
            expected_schemes.issubset(scheme_names) and len(scheme_names) == 10,
            f"found={sorted(scheme_names)}",
        )
        for pdata in all_palettes.values():
            for key in ("light", "dark"):
                scheme_name = pdata[key]["scheme_name"]
                expected_accent = str(int(pdata[key]["primary_container"][1:], 16))
                expected_focus = str(int(pdata[key]["calc_focus"][1:], 16))
                scheme_node = schemes_node.find(f"node[@oor:name='{scheme_name}']", ns)
                accent_node = (
                    scheme_node.find("node[@oor:name='AccentColor']", ns)
                    if scheme_node is not None
                    else None
                )
                accent_val = (
                    accent_node.find("prop[@oor:name='Color']/value", ns).text
                    if accent_node is not None
                    else None
                )
                focus_node = (
                    scheme_node.find("node[@oor:name='CalcCellFocus']", ns)
                    if scheme_node is not None
                    else None
                )
                focus_val = (
                    focus_node.find("prop[@oor:name='Color']/value", ns).text
                    if focus_node is not None
                    else None
                )
                check(
                    f"ColorSchemes.xcu {scheme_name} AccentColor & CalcCellFocus match tokens",
                    accent_val == expected_accent and focus_val == expected_focus,
                    f"accent={accent_val}/{expected_accent}, focus={focus_val}/{expected_focus}",
                )

        toolbar_root = ET.fromstring(zf.read("registry/ToolbarMode.xcu"))
        check(
            "ToolbarMode.xcu targets org.openoffice.Office.UI/ToolbarMode",
            toolbar_root.attrib.get(f"{{{OOR_NS}}}package") == "org.openoffice.Office.UI"
            and toolbar_root.attrib.get(f"{{{OOR_NS}}}name") == "ToolbarMode",
            str(toolbar_root.attrib),
        )
        apps_node = toolbar_root.find("node[@oor:name='Applications']", ns)
        check("ToolbarMode.xcu has Applications node", apps_node is not None)
        app_ops = {
            child.attrib.get(f"{{{OOR_NS}}}name"): child.attrib.get(f"{{{OOR_NS}}}op")
            for child in apps_node
        }
        expected_apps = {"Writer", "Calc", "Impress", "Draw"}
        check(
            "ToolbarMode.xcu uses oor:op='fuse' for Writer/Calc/Impress/Draw",
            expected_apps.issubset(app_ops.keys())
            and all(app_ops[a] == "fuse" for a in expected_apps),
            str(app_ops),
        )

        common_root = ET.fromstring(zf.read("registry/Common.xcu"))
        check(
            "Common.xcu targets org.openoffice.Office/Common",
            common_root.attrib.get(f"{{{OOR_NS}}}package") == "org.openoffice.Office"
            and common_root.attrib.get(f"{{{OOR_NS}}}name") == "Common",
            str(common_root.attrib),
        )
        misc_node = common_root.find("node[@oor:name='Misc']", ns)
        check(
            "Common.xcu Misc uses oor:op='fuse'",
            misc_node is not None and misc_node.attrib.get(f"{{{OOR_NS}}}op") == "fuse",
        )
        nb_trans = (
            misc_node.find("prop[@oor:name='NotebookbarColorTransparency']/value", ns)
            if misc_node is not None
            else None
        )
        check(
            "Common.xcu sets NotebookbarColorTransparency=255",
            nb_trans is not None and nb_trans.text == "255",
            nb_trans.text if nb_trans is not None else "missing",
        )


def verify_icons_oxt() -> None:
    all_palettes = load_all_palettes()
    ns = {"oor": OOR_NS}
    expected_zips = [
        (pname, mode, pdata[mode], f"iconsets/images_{pdata[mode]['icon_style']}.zip")
        for pname, pdata in all_palettes.items()
        for mode in ("light", "dark")
    ]
    required = {"description.xml", "META-INF/manifest.xml", "Paths.xcu"} | {z[3] for z in expected_zips}

    with zipfile.ZipFile(ICONS_OXT_PATH, "r") as oxt:
        names = set(oxt.namelist())
        check(
            "Icons OXT contains all 10 iconsets (5 palettes x Light/Dark)",
            required.issubset(names),
            f"missing={required - names}",
        )

        paths_root = ET.fromstring(oxt.read("Paths.xcu"))
        check(
            "Paths.xcu targets org.openoffice.Office/Paths",
            paths_root.attrib.get(f"{{{OOR_NS}}}package") == "org.openoffice.Office"
            and paths_root.attrib.get(f"{{{OOR_NS}}}name") == "Paths",
            str(paths_root.attrib),
        )
        iconset_node = paths_root.find(
            "node[@oor:name='Paths']/node[@oor:name='Iconset']/node[@oor:name='InternalPaths']/node[@oor:name='%origin%/iconsets']",
            ns,
        )
        check(
            "Paths.xcu registers %origin%/iconsets with oor:op='fuse'",
            iconset_node is not None and iconset_node.attrib.get(f"{{{OOR_NS}}}op") == "fuse",
        )

        for pname, mode, variant, zip_entry in expected_zips:
            catalog = render_catalog(variant["icon_palette"])
            accent_hex = variant["icon_palette"]["accent"].encode("utf-8")
            check(f"MD3 {pname}/{mode} icon catalog has >= 125 commands", len(catalog) >= 125, f"count={len(catalog)}")

            inner_bytes = oxt.read(zip_entry)
            with zipfile.ZipFile(io.BytesIO(inner_bytes), "r") as izf:
                iz_names = set(izf.namelist())
                check(
                    f"{zip_entry} overlays Colibre base (>4000 entries)",
                    len(iz_names) > 4000,
                    f"entries={len(iz_names)}",
                )
                generated_paths: set[str] = set()
                accent_found = False
                for cmd in catalog:
                    for rel, exp_vb in (
                        (f"cmd/sc_{cmd}.svg", "0 0 16 16"),
                        (f"cmd/lc_{cmd}.svg", "0 0 24 24"),
                        (f"cmd/32/{cmd}.svg", "0 0 32 32"),
                    ):
                        assert rel in iz_names, f"Missing {rel} in {zip_entry}"
                        raw_svg = izf.read(rel)
                        if not accent_found and accent_hex in raw_svg:
                            accent_found = True
                        svg_root = ET.fromstring(raw_svg)
                        assert svg_root.attrib.get("viewBox") == exp_vb, f"Bad viewBox on {rel}: {svg_root.attrib}"
                        generated_paths.add(rel)
                check(
                    f"All {len(generated_paths)} MD3 SVGs in {zip_entry} parse cleanly with accent {variant['icon_palette']['accent']}",
                    len(generated_paths) == len(catalog) * 3 and accent_found,
                )

                links_text = izf.read("links.txt").decode("utf-8", errors="ignore")
                shadowed = []
                for line in links_text.splitlines():
                    parts = line.split()
                    if len(parts) >= 2 and parts[0] in generated_paths:
                        shadowed.append(parts[0])
                check(
                    f"{zip_entry} links.txt does not shadow any MD3 SVG",
                    len(shadowed) == 0,
                    f"shadowed={shadowed[:5]}",
                )
                check(
                    f"{zip_entry} links.txt retains startpara->alignleft alias",
                    "cmd/lc_startpara.svg cmd/lc_alignleft.svg" in links_text,
                )


def verify_notebookbar_ui() -> None:
    expected = {
        "swriter": {
            "mo_btnWriterHomeBorders": {".uno:BorderDialog"},
            "mo_gdWriterHomeEditing": {
                ".uno:SearchDialog",
                ".uno:SelectAll",
                ".uno:SpellingAndGrammarDialog",
                ".uno:InsertAnnotation",
            },
            "mo_gdWriterLayoutHF": {
                ".uno:PageDialog",
                ".uno:InsertPageHeader",
                ".uno:InsertPageFooter",
            },
        },
        "scalc": {
            "mo_gdCalcHomeEditing": {
                ".uno:AutoSum",
                ".uno:SortAscending",
                ".uno:SortDescending",
                ".uno:DataSort",
                ".uno:DataFilterAutoFilter",
                ".uno:SearchDialog",
                ".uno:ResetAttributes",
            },
            "mo_gdCalcHomeSheetTools": {
                ".uno:FreezePanes",
                ".uno:DataDataPilotRun",
                ".uno:InsertObjectChart",
                ".uno:InsertAnnotation",
            },
            "mo_gdCalcLayoutSheetOpts": {
                ".uno:ToggleSheetGrid",
                ".uno:ViewRowColumnHeaders",
                ".uno:PrintPreview",
            },
        },
        "simpress": {
            "mo_gdImpressHomeInsert": {
                ".uno:Text",
                ".uno:InsertGraphic",
                ".uno:InsertTable",
                ".uno:InsertObjectChart",
                ".uno:BasicShapes",
                ".uno:Line",
                ".uno:InsertAnnotation",
            },
            "mo_gdImpressHomePresent": {
                ".uno:Presentation",
                ".uno:PresentationCurrentSlide",
                ".uno:SlideChangeWindow",
                ".uno:CustomAnimation",
            },
            "mo_gdImpressLayoutDesign": {
                ".uno:SlideSetup",
                ".uno:SelectBackground",
                ".uno:GridVisible",
            },
            "mo_gdImpressLayoutViews": {
                ".uno:NormalMultiPaneGUI",
                ".uno:DiaMode",
                ".uno:NotesMode",
                ".uno:SlideMasterPage",
            },
        },
        "sdraw": {
            "mo_gdDrawHomeInsert": {
                ".uno:Text",
                ".uno:BasicShapes",
                ".uno:Line",
                ".uno:ConnectorToolbox",
                ".uno:InsertGraphic",
                ".uno:InsertTable",
                ".uno:ExportDirectToPDF",
            },
            "mo_gdDrawHomeArrange": {
                ".uno:FormatGroup",
                ".uno:FormatUngroup",
                ".uno:BringToFront",
                ".uno:SendToBack",
                ".uno:ObjectAlign",
            },
            "mo_gdDrawLayoutCanvas": {
                ".uno:PageSetup",
                ".uno:GridVisible",
                ".uno:HelplinesMove",
                ".uno:ZoomPage",
                ".uno:Zoom100Percent",
            },
        },
    }

    for mod, groups in expected.items():
        ui_path = DIST_DIR / "notebookbar" / mod / "notebookbar.ui"
        check(f"dist/notebookbar/{mod}/notebookbar.ui exists", ui_path.is_file())
        text = ui_path.read_text(encoding="utf-8")
        check(f"{mod} notebookbar.ui carries Managed header", "<!-- Managed by MaterialOffice -->" in text)
        root = ET.fromstring(text)
        check(f"{mod} notebookbar.ui parses cleanly as XML", True)

        # Ensure all MaterialOffice-added mo_* IDs are unique
        mo_ids: list[str] = []
        id_map: dict[str, ET.Element] = {}
        for el in root.iter("object"):
            oid = el.attrib.get("id", "")
            if oid.startswith("mo_"):
                mo_ids.append(oid)
            if oid:
                id_map[oid] = el
        dups = [i for i in set(mo_ids) if mo_ids.count(i) > 1]
        check(f"{mod} notebookbar.ui has 0 duplicate mo_* IDs", len(dups) == 0, f"dups={dups}")

        for obj_id, expected_actions in groups.items():
            target = id_map.get(obj_id)
            check(f"{mod} notebookbar.ui contains {obj_id}", target is not None)
            if target is None:
                continue
            found_actions = {
                p.text
                for p in target.iter("property")
                if p.attrib.get("name") == "action-name" and p.text
            }
            missing = expected_actions - found_actions
            check(
                f"{mod} {obj_id} contains Office actions",
                not missing,
                f"missing={missing}",
            )

    # Verify userspace BRAND_SHARE_SUBDIR symlink shadow & real LibreOffice headless launch
    tmp_dir = Path(tempfile.mkdtemp(prefix="material-office-share-"))
    try:
        home_dir = tmp_dir / "home"
        data_dir = home_dir / ".local" / "share" / "material-office"
        (data_dir / "overrides" / "blue").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DIST_DIR / "gtk-overrides" / "blue" / "dark.css", data_dir / "overrides" / "blue" / "dark.css")
        shutil.copyfile(DIST_DIR / "share" / "palettes.json", data_dir / "palettes.json")
        shutil.copyfile(DIST_DIR / "share" / "setup_lo_share.py", data_dir / "setup_lo_share.py")
        shutil.copyfile(DIST_DIR / "share" / "lo_paths.py", data_dir / "lo_paths.py")
        shutil.copyfile(DIST_DIR / "share" / "sync_profile.py", data_dir / "sync_profile.py")
        shutil.copyfile(DIST_DIR / "share" / "tokens.json", data_dir / "tokens.json")
        for mod in ("swriter", "scalc", "simpress", "sdraw"):
            dst_dir = data_dir / "notebookbar" / mod
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(DIST_DIR / "notebookbar" / mod / "notebookbar.ui", dst_dir / "notebookbar.ui")

        env = os.environ.copy()
        env["HOME"] = str(home_dir)
        env["MATERIALOFFICE_SKIP_PGREP"] = "1"
        env.pop("XDG_CONFIG_HOME", None)
        env.pop("XDG_DATA_HOME", None)

        res = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--calc", "--dark", "--no-sync", "--print-env"],
            capture_output=True, text=True, env=env,
        )
        parsed = dict(line.split("=", 1) for line in res.stdout.strip().splitlines() if "=" in line)
        rel = parsed.get("BRAND_SHARE_SUBDIR", "")
        check("material-office emits non-empty BRAND_SHARE_SUBDIR", res.returncode == 0 and bool(rel), str(parsed) + res.stderr)

        shadow_root = find_libreoffice_base() / rel
        resolved_calc_ui = shadow_root / "config" / "soffice.cfg" / "modules" / "scalc" / "ui" / "notebookbar.ui"
        resolved_writer_ui = shadow_root / "config" / "soffice.cfg" / "modules" / "swriter" / "ui" / "notebookbar.ui"
        resolved_impress_ui = shadow_root / "config" / "soffice.cfg" / "modules" / "simpress" / "ui" / "notebookbar.ui"
        resolved_draw_ui = shadow_root / "config" / "soffice.cfg" / "modules" / "sdraw" / "ui" / "notebookbar.ui"
        resolved_compact_ui = shadow_root / "config" / "soffice.cfg" / "modules" / "scalc" / "ui" / "notebookbar_compact.ui"
        resolved_transitions = shadow_root / "config" / "soffice.cfg" / "simpress" / "transitions.xml"
        check(
            "shadow scalc notebookbar.ui contains mo_gdCalcHomeEditing",
            resolved_calc_ui.is_file() and "mo_gdCalcHomeEditing" in resolved_calc_ui.read_text(encoding="utf-8"),
        )
        check(
            "shadow swriter notebookbar.ui contains mo_gdWriterHomeEditing",
            resolved_writer_ui.is_file() and "mo_gdWriterHomeEditing" in resolved_writer_ui.read_text(encoding="utf-8"),
        )
        check(
            "shadow simpress notebookbar.ui contains mo_gdImpressHomeInsert",
            resolved_impress_ui.is_file() and "mo_gdImpressHomeInsert" in resolved_impress_ui.read_text(encoding="utf-8"),
        )
        check(
            "shadow sdraw notebookbar.ui contains mo_gdDrawHomeInsert",
            resolved_draw_ui.is_file() and "mo_gdDrawHomeInsert" in resolved_draw_ui.read_text(encoding="utf-8"),
        )
        check("shadow sibling notebookbar_compact.ui resolves", resolved_compact_ui.is_file())
        check("shadow simpress/transitions.xml resolves", resolved_transitions.is_file())

        res_no = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--no-ribbon", "--no-sync", "--light", "--print-env"],
            capture_output=True, text=True, env=env,
        )
        parsed_no = dict(line.split("=", 1) for line in res_no.stdout.strip().splitlines() if "=" in line)
        check(
            "material-office --no-ribbon leaves BRAND_SHARE_SUBDIR empty",
            res_no.returncode == 0 and parsed_no.get("BRAND_SHARE_SUBDIR") == "",
            str(parsed_no),
        )

        # Real LibreOffice 26.8 headless smoke test with the shadow BRAND_SHARE_SUBDIR
        sample = tmp_dir / "smoke.txt"
        sample.write_text("material-office shadow test\n", encoding="utf-8")
        lo_env = os.environ.copy()
        lo_env["HOME"] = str(tmp_dir)
        lo_env["SAL_USE_VCLPLUGIN"] = "svp"
        lo_res = subprocess.run(
            [
                str(find_libreoffice_bin()),
                "--headless",
                f"-env:UserInstallation=file://{tmp_dir / 'lo-prof'}",
                f"-env:BRAND_SHARE_SUBDIR={rel}",
                "--convert-to", "odt",
                "--outdir", str(tmp_dir),
                str(sample),
            ],
            capture_output=True, text=True, env=lo_env, timeout=30,
        )
        check(
            "libreoffice --headless accepts shadow BRAND_SHARE_SUBDIR",
            lo_res.returncode == 0 and (tmp_dir / "smoke.odt").is_file(),
            lo_res.stderr.strip() or lo_res.stdout.strip(),
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def verify_gtk3_css() -> None:
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk

    all_palettes = load_all_palettes()
    for pname, pdata in all_palettes.items():
        for mode in ("light", "dark"):
            theme_name = pdata[mode]["gtk_theme_name"]
            css_path = DIST_DIR / "gtk-themes" / theme_name / "gtk-3.0" / "gtk.css"
            index_path = DIST_DIR / "gtk-themes" / theme_name / "index.theme"
            check(f"{theme_name} index.theme exists", index_path.is_file())
            check(f"{theme_name} gtk.css exists", css_path.is_file())

            errors: list[str] = []
            provider = Gtk.CssProvider.new()

            def on_parsing_error(_provider, section, err):
                start = section.get_start_position()
                errors.append(f"line {start.lines + 1}, col {start.line_chars + 1}: {err.message}")

            provider.connect("parsing-error", on_parsing_error)
            try:
                provider.load_from_path(str(css_path))
            except Exception as exc:
                errors.append(str(exc))

            check(
                f"GTK3 CssProvider validates {theme_name}/gtk.css with 0 errors",
                len(errors) == 0,
                "; ".join(errors[:5]),
            )

            override_path = DIST_DIR / "gtk-overrides" / pname / f"{mode}.css"
            check(f"gtk-overrides/{pname}/{mode}.css exists", override_path.is_file())

            errors = []
            provider = Gtk.CssProvider.new()

            def on_override_error(_provider, section, err):
                start = section.get_start_position()
                errors.append(f"line {start.lines + 1}, col {start.line_chars + 1}: {err.message}")

            provider.connect("parsing-error", on_override_error)
            try:
                provider.load_from_path(str(override_path))
            except Exception as exc:
                errors.append(str(exc))

            check(
                f"GTK3 CssProvider validates gtk-overrides/{pname}/{mode}.css with 0 errors",
                len(errors) == 0,
                "; ".join(errors[:5]),
            )


def verify_launcher_isolation() -> None:
    tmp_home = Path(tempfile.mkdtemp(prefix="material-office-home-"))
    try:
        overrides_dir = tmp_home / ".local" / "share" / "material-office" / "overrides"
        for pname in ("blue", "violet", "teal"):
            (overrides_dir / pname).mkdir(parents=True, exist_ok=True)
            for mode in ("light", "dark"):
                shutil.copyfile(
                    DIST_DIR / "gtk-overrides" / pname / f"{mode}.css",
                    overrides_dir / pname / f"{mode}.css",
                )

        real_lo_cfg = tmp_home / ".config" / "libreoffice"
        real_lo_cfg.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["HOME"] = str(tmp_home)
        env.pop("XDG_CONFIG_HOME", None)
        env.pop("XDG_DATA_HOME", None)

        for palette, mode, expected_theme, expected_dark in (
            ("blue", "light", "MaterialOffice-MD3-Light", "0"),
            ("blue", "dark", "MaterialOffice-MD3-Dark", "1"),
            ("violet", "dark", "MaterialOffice-MD3-Violet-Dark", "1"),
            ("teal", "light", "MaterialOffice-MD3-Teal-Light", "0"),
        ):
            args = [str(DIST_DIR / "bin" / "material-office"), f"--{mode}", "--print-env"]
            if palette != "blue":
                args.extend(["--palette", palette])
            res = subprocess.run(
                args,
                capture_output=True,
                text=True,
                env=env,
            )
            check(
                f"material-office --palette {palette} --{mode} --print-env exits 0",
                res.returncode == 0,
                res.stderr.strip(),
            )
            parsed = dict(
                line.split("=", 1) for line in res.stdout.strip().splitlines() if "=" in line
            )
            expected_xdg = tmp_home / ".config" / "material-office" / f"xdg-{palette}-{mode}"
            check(
                f"material-office --palette {palette} --{mode} sets PALETTE & GTK_THEME={expected_theme}",
                parsed.get("PALETTE") == palette and parsed.get("GTK_THEME") == expected_theme,
                str(parsed),
            )
            check(
                f"material-office --palette {palette} --{mode} sets isolated XDG_CONFIG_HOME",
                Path(parsed.get("XDG_CONFIG_HOME", "")) == expected_xdg,
                str(parsed),
            )
            gtk_css_link = expected_xdg / "gtk-3.0" / "gtk.css"
            check(
                f"material-office --palette {palette} --{mode} symlinks gtk.css to overrides/{palette}/{mode}.css",
                gtk_css_link.is_symlink()
                and gtk_css_link.resolve() == (overrides_dir / palette / f"{mode}.css").resolve(),
                str(gtk_css_link),
            )
            lo_link = expected_xdg / "libreoffice"
            check(
                f"material-office --palette {palette} --{mode} symlinks libreoffice profile dir",
                lo_link.is_symlink() and lo_link.resolve() == real_lo_cfg.resolve(),
                str(lo_link),
            )
            settings_ini = (expected_xdg / "gtk-3.0" / "settings.ini").read_text(encoding="utf-8")
            check(
                f"material-office --palette {palette} --{mode} sets gtk-application-prefer-dark-theme={expected_dark}",
                f"gtk-application-prefer-dark-theme={expected_dark}" in settings_ini,
                settings_ini,
            )
    finally:
        shutil.rmtree(tmp_home, ignore_errors=True)


def _read_reg_props(reg_path: Path) -> dict[tuple[str, str], str]:
    root = ET.parse(reg_path).getroot()
    path_attr = f"{{{OOR_NS}}}path"
    name_attr = f"{{{OOR_NS}}}name"
    props: dict[tuple[str, str], str] = {}
    for item in root:
        if item.tag != "item":
            continue
        p = item.get(path_attr, "")
        for child in item:
            if child.tag == "prop":
                val = child.find("value")
                props[(p, child.get(name_attr, ""))] = val.text if val is not None and val.text is not None else ""
    return props


def verify_profile_sync() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="material-office-sync-"))
    try:
        profile_dir = tmp_dir / "profile"
        user_dir = profile_dir / "user"
        user_dir.mkdir(parents=True, exist_ok=True)
        reg_path = user_dir / "registrymodifications.xcu"
        bak_path = user_dir / "registrymodifications.xcu.materialoffice.bak"
        sync_script = DIST_DIR / "share" / "sync_profile.py"
        tokens_file = DIST_DIR / "share" / "tokens.json"

        # 1. Fresh creation for dark & light
        fresh_dir = tmp_dir / "fresh"
        for mode, exp_scheme, exp_app, exp_icon in (
            ("dark", "MaterialOffice MD3 Dark", "2", "materialoffice_md3_dark_svg"),
            ("light", "MaterialOffice MD3 Light", "1", "materialoffice_md3_svg"),
        ):
            res = subprocess.run(
                [sys.executable, str(sync_script), "--mode", mode, "--profile-dir", str(fresh_dir), "--tokens", str(tokens_file)],
                capture_output=True, text=True,
            )
            check(f"sync_profile.py fresh --mode {mode} exits 0", res.returncode == 0, res.stderr.strip())
            props = _read_reg_props(fresh_dir / "user" / "registrymodifications.xcu")
            check(
                f"sync_profile.py fresh --mode {mode} sets exact values",
                props.get(("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme")) == exp_scheme
                and props.get(("/org.openoffice.Office.Common/Appearance", "LibreOfficeTheme")) == "1"
                and props.get(("/org.openoffice.Office.Common/Appearance", "ApplicationAppearance")) == exp_app
                and props.get(("/org.openoffice.Office.Common/Misc", "SymbolStyle")) == exp_icon,
                str(props),
            )

        # 2. Existing file with unrelated item & custom namespace + one-time backup preservation
        original_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<oor:items xmlns:oor="http://openoffice.org/2001/registry" '
            'xmlns:xs="http://www.w3.org/2001/XMLSchema" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
            'xmlns:custom="http://example.org/custom">\n'
            '<item oor:path="/org.openoffice.Office.Common/UserData">'
            '<prop oor:name="CustomKey" oor:op="fuse"><value>keep-me</value></prop>'
            '</item>\n'
            '<item oor:path="/org.openoffice.Office.UI/ColorScheme">'
            '<prop oor:name="CurrentColorScheme" oor:op="fuse"><value>OldScheme</value></prop>'
            '</item>\n'
            '</oor:items>\n'
        )
        reg_path.write_text(original_xml, encoding="utf-8")

        res1 = subprocess.run(
            [sys.executable, str(sync_script), "--mode", "dark", "--profile-dir", str(profile_dir), "--tokens", str(tokens_file)],
            capture_output=True, text=True,
        )
        check("sync_profile.py updates existing profile (dark)", res1.returncode == 0, res1.stderr.strip())
        check("sync_profile.py creates one-time backup", bak_path.is_file() and bak_path.read_text(encoding="utf-8") == original_xml)

        res2 = subprocess.run(
            [sys.executable, str(sync_script), "--mode", "light", "--profile-dir", str(profile_dir), "--tokens", str(tokens_file)],
            capture_output=True, text=True,
        )
        check("sync_profile.py updates existing profile (light)", res2.returncode == 0, res2.stderr.strip())
        check("sync_profile.py preserves original backup on second run", bak_path.read_text(encoding="utf-8") == original_xml)

        merged_props = _read_reg_props(reg_path)
        check(
            "sync_profile.py preserves unrelated user item",
            merged_props.get(("/org.openoffice.Office.Common/UserData", "CustomKey")) == "keep-me",
            str(merged_props),
        )
        check(
            "sync_profile.py updated CurrentColorScheme to Light",
            merged_props.get(("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme")) == "MaterialOffice MD3 Light",
            str(merged_props),
        )
        check(
            "sync_profile.py preserved custom XML namespace",
            "xmlns:custom=" in reg_path.read_text(encoding="utf-8"),
        )

        # 3. Verify real LibreOffice 26.8 reads the synced profile cleanly
        env = os.environ.copy()
        env["SAL_USE_VCLPLUGIN"] = "svp"
        env["HOME"] = str(tmp_dir)
        unopkg_res = subprocess.run(
            ["unopkg", "list", f"-env:UserInstallation=file://{profile_dir}"],
            capture_output=True, text=True, env=env,
        )
        check(
            "unopkg list accepts synced registrymodifications.xcu",
            unopkg_res.returncode == 0,
            unopkg_res.stderr.strip() or unopkg_res.stdout.strip(),
        )

        # 4. Verify launcher flag reordering (--calc --dark) & --no-sync
        home_dir = tmp_dir / "home"
        data_dir = home_dir / ".local" / "share" / "material-office"
        for pname in ("blue", "violet", "teal"):
            (data_dir / "overrides" / pname).mkdir(parents=True, exist_ok=True)
            for mode in ("light", "dark"):
                shutil.copyfile(
                    DIST_DIR / "gtk-overrides" / pname / f"{mode}.css",
                    data_dir / "overrides" / pname / f"{mode}.css",
                )
        shutil.copyfile(sync_script, data_dir / "sync_profile.py")
        shutil.copyfile(tokens_file, data_dir / "tokens.json")
        shutil.copyfile(DIST_DIR / "share" / "palettes.json", data_dir / "palettes.json")

        l_env = os.environ.copy()
        l_env["HOME"] = str(home_dir)
        l_env["MATERIALOFFICE_SKIP_PGREP"] = "1"
        l_env.pop("XDG_CONFIG_HOME", None)
        l_env.pop("XDG_DATA_HOME", None)

        r_dark = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--calc", "--dark", "--print-env"],
            capture_output=True, text=True, env=l_env,
        )
        parsed_dark = dict(line.split("=", 1) for line in r_dark.stdout.strip().splitlines() if "=" in line)
        check(
            "material-office --calc --dark parses flags in any order and syncs",
            r_dark.returncode == 0
            and parsed_dark.get("GTK_THEME") == "MaterialOffice-MD3-Dark"
            and parsed_dark.get("LO_ARGS") == "--calc"
            and parsed_dark.get("SYNC_EXECUTED") == "1",
            str(parsed_dark) + " " + r_dark.stderr,
        )
        home_reg = home_dir / ".config" / "libreoffice" / "4" / "user" / "registrymodifications.xcu"
        home_props = _read_reg_props(home_reg)
        check(
            "material-office --calc --dark wrote Dark scheme into profile",
            home_props.get(("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme")) == "MaterialOffice MD3 Dark"
            and home_props.get(("/org.openoffice.Office.Common/Appearance", "ApplicationAppearance")) == "2"
            and home_props.get(("/org.openoffice.Office.Common/Misc", "SymbolStyle")) == "materialoffice_md3_dark_svg",
            str(home_props),
        )

        r_nosync = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--light", "--no-sync", "--print-env"],
            capture_output=True, text=True, env=l_env,
        )
        parsed_ns = dict(line.split("=", 1) for line in r_nosync.stdout.strip().splitlines() if "=" in line)
        check(
            "material-office --light --no-sync skips sync",
            r_nosync.returncode == 0 and parsed_ns.get("SYNC_EXECUTED") == "0",
            str(parsed_ns),
        )
        home_props_after = _read_reg_props(home_reg)
        check(
            "material-office --light --no-sync left profile untouched",
            home_props_after.get(("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme")) == "MaterialOffice MD3 Dark",
            str(home_props_after),
        )

        # 5. Verify runtime palette switching writes exact scheme + palette-matched SymbolStyle
        for pal, mode, exp_scheme, exp_icon in (
            ("violet", "dark", "MaterialOffice MD3 Violet Dark", "materialoffice_md3_violet_dark_svg"),
            ("teal", "light", "MaterialOffice MD3 Teal Light", "materialoffice_md3_teal_svg"),
        ):
            r_pal = subprocess.run(
                [str(DIST_DIR / "bin" / "material-office"), "--palette", pal, f"--{mode}", "--print-env"],
                capture_output=True, text=True, env=l_env,
            )
            check(f"material-office --palette {pal} --{mode} sync exits 0", r_pal.returncode == 0, r_pal.stderr.strip())
            pal_props = _read_reg_props(home_reg)
            check(
                f"material-office --palette {pal} --{mode} wrote {exp_scheme} & {exp_icon}",
                pal_props.get(("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme")) == exp_scheme
                and pal_props.get(("/org.openoffice.Office.Common/Misc", "SymbolStyle")) == exp_icon,
                str(pal_props),
            )

        # 5b. Verify 2-way Appearance sync (changing scheme inside LibreOffice updates launcher palette/mode)
        cfg_mo = home_dir / ".config" / "material-office"
        cfg_mo.mkdir(parents=True, exist_ok=True)
        (cfg_mo / "palette").write_text("teal\n", encoding="utf-8")
        (cfg_mo / "mode").write_text("dark\n", encoding="utf-8")
        subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--palette", "teal", "--dark", "--print-env"],
            capture_output=True, text=True, env=l_env,
        )
        # Simulate user switching Appearance inside LibreOffice to Violet Dark
        reg_text = home_reg.read_text(encoding="utf-8").replace(
            "MaterialOffice MD3 Teal Dark", "MaterialOffice MD3 Violet Dark"
        )
        home_reg.write_text(reg_text, encoding="utf-8")
        r_2way = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--print-env"],
            capture_output=True, text=True, env=l_env,
        )
        parsed_2w = dict(line.split("=", 1) for line in r_2way.stdout.strip().splitlines() if "=" in line)
        props_2w = _read_reg_props(home_reg)
        check(
            "2-way sync adopts Violet Dark chosen inside LibreOffice",
            r_2way.returncode == 0
            and parsed_2w.get("PALETTE") == "violet"
            and parsed_2w.get("GTK_THEME") == "MaterialOffice-MD3-Violet-Dark"
            and props_2w.get(("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme")) == "MaterialOffice MD3 Violet Dark"
            and props_2w.get(("/org.openoffice.Office.Common/Misc", "SymbolStyle")) == "materialoffice_md3_violet_dark_svg"
            and (cfg_mo / "palette").read_text(encoding="utf-8").strip() == "violet",
            f"env={parsed_2w} props={props_2w}",
        )
        # Simulate user switching inside LibreOffice to Green Light
        home_reg.write_text(
            home_reg.read_text(encoding="utf-8").replace(
                "MaterialOffice MD3 Violet Dark", "MaterialOffice MD3 Green Light"
            ),
            encoding="utf-8",
        )
        r_2way_gl = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--print-env"],
            capture_output=True, text=True, env=l_env,
        )
        parsed_gl = dict(line.split("=", 1) for line in r_2way_gl.stdout.strip().splitlines() if "=" in line)
        props_gl = _read_reg_props(home_reg)
        check(
            "2-way sync adopts Green Light chosen inside LibreOffice",
            r_2way_gl.returncode == 0
            and parsed_gl.get("PALETTE") == "green"
            and parsed_gl.get("GTK_THEME") == "MaterialOffice-MD3-Green-Light"
            and props_gl.get(("/org.openoffice.Office.Common/Appearance", "ApplicationAppearance")) == "1"
            and props_gl.get(("/org.openoffice.Office.Common/Misc", "SymbolStyle")) == "materialoffice_md3_green_svg",
            f"env={parsed_gl} props={props_gl}",
        )
        # Explicit CLI flags still override 2-way detected scheme
        r_override = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--palette", "blue", "--dark", "--print-env"],
            capture_output=True, text=True, env=l_env,
        )
        parsed_ov = dict(line.split("=", 1) for line in r_override.stdout.strip().splitlines() if "=" in line)
        check(
            "explicit --palette blue --dark overrides 2-way detected scheme",
            r_override.returncode == 0
            and parsed_ov.get("PALETTE") == "blue"
            and parsed_ov.get("GTK_THEME") == "MaterialOffice-MD3-Dark",
            str(parsed_ov),
        )
        # Restore Teal Light for the following --check-needed checks
        subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--palette", "teal", "--light", "--print-env"],
            capture_output=True, text=True, env=l_env,
        )

        # 6. Verify --check-needed and active-instance warning on palette/mode mismatch
        chk_same = subprocess.run(
            [
                sys.executable, str(sync_script),
                "--mode", "light", "--palette", "teal",
                "--profile-dir", str(home_dir / ".config" / "libreoffice" / "4"),
                "--palettes", str(data_dir / "palettes.json"),
                "--check-needed",
            ],
            capture_output=True, text=True,
        )
        check("sync_profile.py --check-needed returns 0 when synced", chk_same.returncode == 0, chk_same.stderr.strip())

        chk_diff = subprocess.run(
            [
                sys.executable, str(sync_script),
                "--mode", "dark", "--palette", "green",
                "--profile-dir", str(home_dir / ".config" / "libreoffice" / "4"),
                "--palettes", str(data_dir / "palettes.json"),
                "--check-needed",
            ],
            capture_output=True, text=True,
        )
        check("sync_profile.py --check-needed returns 2 when stale", chk_diff.returncode == 2, f"rc={chk_diff.returncode}")

        warn_env = l_env.copy()
        warn_env["MATERIALOFFICE_FORCE_LO_RUNNING"] = "1"
        warn_env["MATERIALOFFICE_SYNC_WAIT_RETRIES"] = "0"
        warn_env["LC_ALL"] = "es_ES.UTF-8"
        r_warn = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--palette", "green", "--dark", "--print-env"],
            capture_output=True, text=True, env=warn_env,
        )
        parsed_warn = dict(line.split("=", 1) for line in r_warn.stdout.strip().splitlines() if "=" in line)
        check(
            "material-office warns when LibreOffice is running and palette differs",
            r_warn.returncode == 0
            and parsed_warn.get("SYNC_EXECUTED") == "0"
            and "Aviso:" in r_warn.stderr,
            f"stdout={r_warn.stdout} stderr={r_warn.stderr}",
        )

        r_nowarn = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--palette", "teal", "--light", "--print-env"],
            capture_output=True, text=True, env=warn_env,
        )
        check(
            "material-office stays silent when LibreOffice is running and palette matches",
            r_nowarn.returncode == 0 and "Aviso:" not in r_nowarn.stderr and "Warning:" not in r_nowarn.stderr,
            f"stderr={r_nowarn.stderr}",
        )

        # 7. Verify LibreOffice in-app Restart Now (exit code 81) reloads GTK3 theme, XDG_CONFIG_HOME & icons
        restart_out = tmp_dir / "restart_result.json"
        mock_soffice = tmp_dir / "mock_soffice.bin"
        mock_soffice.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys, xml.etree.ElementTree as ET\n"
            "from pathlib import Path\n"
            "reg = Path(os.environ['HOME']) / '.config' / 'libreoffice' / '4' / 'user' / 'registrymodifications.xcu'\n"
            "count = int(os.environ.get('MATERIALOFFICE_RESTART_COUNT', '0'))\n"
            "if count == 0:\n"
            "    assert os.environ.get('GTK_THEME') == 'MaterialOffice-MD3-Teal-Dark', os.environ.get('GTK_THEME')\n"
            "    reg.write_text(reg.read_text(encoding='utf-8').replace('MaterialOffice MD3 Teal Dark', 'MaterialOffice MD3 Violet Dark'), encoding='utf-8')\n"
            "    sys.exit(81)\n"
            "root = ET.parse(reg).getroot()\n"
            "ns = '{http://openoffice.org/2001/registry}'\n"
            "sym = ''\n"
            "scheme = ''\n"
            "for item in root:\n"
            "    p = item.get(ns + 'path', '')\n"
            "    for sub in item:\n"
            "        if sub.get(ns + 'name') == 'SymbolStyle':\n"
            "            sym = sub.find('value').text\n"
            "        if sub.get(ns + 'name') == 'CurrentColorScheme':\n"
            "            scheme = sub.find('value').text\n"
            "Path(os.environ['RESTART_RESULT_PATH']).write_text(json.dumps({\n"
            "    'count': count,\n"
            "    'gtk_theme': os.environ.get('GTK_THEME', ''),\n"
            "    'xdg_config_home': os.environ.get('XDG_CONFIG_HOME', ''),\n"
            "    'symbol_style': sym,\n"
            "    'scheme': scheme,\n"
            "    'args': sys.argv[1:],\n"
            "}), encoding='utf-8')\n"
            "sys.exit(0)\n",
            encoding="utf-8",
        )
        os.chmod(mock_soffice, 0o755)
        r_env = l_env.copy()
        r_env["MATERIALOFFICE_SOFFICE_BIN"] = str(mock_soffice)
        r_env["RESTART_RESULT_PATH"] = str(restart_out)
        r_env.pop("MATERIALOFFICE_RESTART_COUNT", None)
        restart_res = subprocess.run(
            [str(DIST_DIR / "bin" / "material-office"), "--palette", "teal", "--dark", "--no-ribbon", "--calc"],
            capture_output=True, text=True, env=r_env,
        )
        check(
            "material-office intercepts exit 81 (Restart Now) and exits 0 after relaunch",
            restart_res.returncode == 0 and restart_out.is_file(),
            f"rc={restart_res.returncode} stderr={restart_res.stderr}",
        )
        rdata = json.loads(restart_out.read_text(encoding="utf-8"))
        check(
            "Restart Now reloads Violet Dark GTK_THEME, xdg-violet-dark & violet SVG icons",
            rdata["count"] == 1
            and rdata["gtk_theme"] == "MaterialOffice-MD3-Violet-Dark"
            and rdata["xdg_config_home"].endswith("/xdg-violet-dark")
            and rdata["symbol_style"] == "materialoffice_md3_violet_dark_svg"
            and rdata["scheme"] == "MaterialOffice MD3 Violet Dark"
            and rdata["args"] == ["--calc"],
            str(rdata),
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def verify_shell_scripts() -> None:
    for rel in ("scripts/material-office-launch", "scripts/quick-install.sh", "install.sh", "uninstall.sh"):
        script = REPO_ROOT / rel
        res = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
        check(f"bash -n {rel}", res.returncode == 0, res.stderr.strip())

    help_res = subprocess.run(
        ["bash", str(REPO_ROOT / "scripts" / "material-office-launch"), "--help-material-office"],
        capture_output=True,
        text=True,
    )
    check("material-office-launch --help-material-office exits 0", help_res.returncode == 0, help_res.stderr)

    for cmd, label in (
        (["bash", str(REPO_ROOT / "scripts" / "material-office-launch"), "--list-palettes"], "material-office-launch --list-palettes exits 0"),
        (["bash", str(REPO_ROOT / "install.sh"), "--list-palettes"], "install.sh --list-palettes exits 0"),
        (["bash", str(REPO_ROOT / "install.sh"), "--palette", "green", "--dry-run"], "install.sh --palette green --dry-run exits 0"),
    ):
        res = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
        check(label, res.returncode == 0, res.stderr.strip() or res.stdout.strip())

    for rel in ("install.sh", "uninstall.sh"):
        res = subprocess.run(
            ["bash", str(REPO_ROOT / rel), "--dry-run"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
        check(f"{rel} --dry-run exits 0", res.returncode == 0, res.stderr.strip())


def verify_unopkg_lifecycle() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="material-office-verify-"))
    try:
        profile_dir = tmp_dir / "profile"
        home_dir = tmp_dir / "home"
        home_dir.mkdir(parents=True, exist_ok=True)
        user_inst = f"-env:UserInstallation=file://{profile_dir}"
        env = os.environ.copy()
        env["SAL_USE_VCLPLUGIN"] = "svp"
        env["HOME"] = str(home_dir)

        for oxt_file, ext_id in (
            (OXT_PATH, "org.materialoffice.md3"),
            (ICONS_OXT_PATH, "org.materialoffice.md3.icons"),
        ):
            add_res = subprocess.run(
                ["unopkg", "add", user_inst, "--force", "--suppress-license", str(oxt_file)],
                capture_output=True,
                text=True,
                env=env,
            )
            check(
                f"unopkg add {oxt_file.name} in temp profile",
                add_res.returncode == 0,
                add_res.stderr.strip() or add_res.stdout.strip(),
            )

        list_res = subprocess.run(
            ["unopkg", "list", user_inst],
            capture_output=True,
            text=True,
            env=env,
        )
        check(
            "unopkg list contains org.materialoffice.md3 and org.materialoffice.md3.icons",
            list_res.returncode == 0
            and "org.materialoffice.md3" in list_res.stdout
            and "org.materialoffice.md3.icons" in list_res.stdout,
            list_res.stdout.strip() + " " + list_res.stderr.strip(),
        )

        for ext_id in ("org.materialoffice.md3.icons", "org.materialoffice.md3"):
            rm_res = subprocess.run(
                ["unopkg", "remove", user_inst, ext_id],
                capture_output=True,
                text=True,
                env=env,
            )
            check(
                f"unopkg remove {ext_id} in temp profile",
                rm_res.returncode == 0,
                rm_res.stderr.strip() or rm_res.stdout.strip(),
            )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)




def verify_i18n() -> None:
    labels_data = json.loads((REPO_ROOT / "i18n" / "labels.json").read_text(encoding="utf-8"))
    check(
        "i18n/labels.json defines all 6 supported languages",
        all(lang in labels_data for lang in SUPPORTED_LANGS),
        str(list(labels_data.keys())),
    )
    en_keys = set(labels_data["en"].keys())
    check("i18n/labels.json has 12 Ribbon group keys", len(en_keys) == 12, str(len(en_keys)))
    for lang in SUPPORTED_LANGS:
        vals = labels_data[lang]
        check(
            f"i18n/labels.json {lang} key parity and non-empty values",
            set(vals.keys()) == en_keys and all(isinstance(v, str) and v.strip() for v in vals.values()),
        )

    # Priority check for detect_lang()
    tmp_dir = Path(tempfile.mkdtemp(prefix="material-office-i18n-"))
    try:
        user_dir = tmp_dir / "user"
        user_dir.mkdir(parents=True, exist_ok=True)
        (user_dir / "registrymodifications.xcu").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<oor:items xmlns:oor="http://openoffice.org/2001/registry">\n'
            '  <item oor:path="/org.openoffice.Setup/L10N">'
            '<prop oor:name="ooLocale" oor:op="fuse"><value>de-DE</value></prop></item>\n'
            '</oor:items>\n',
            encoding="utf-8",
        )
        check(
            "detect_lang explicit requested wins",
            detect_lang("fr", profile_dirs=[tmp_dir], env={"MATERIALOFFICE_LANG": "es", "LC_ALL": "it_IT.UTF-8"}) == "fr",
        )
        check(
            "detect_lang MATERIALOFFICE_LANG beats ooLocale",
            detect_lang("auto", profile_dirs=[tmp_dir], env={"MATERIALOFFICE_LANG": "es_CL.UTF-8", "LC_ALL": "it_IT.UTF-8"}) == "es",
        )
        check(
            "detect_lang ooLocale beats LC_ALL",
            detect_lang("auto", profile_dirs=[tmp_dir], env={"LC_ALL": "it_IT.UTF-8"}) == "de",
        )
        check(
            "detect_lang LC_ALL used when no ooLocale",
            detect_lang("auto", profile_dirs=[], env={"LC_ALL": "pt_BR.UTF-8"}) == "pt",
        )
        check(
            "detect_lang falls back to en",
            detect_lang("auto", profile_dirs=[], env={"LANG": "C"}) == "en",
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    # Zero mo_* GtkToolButton elements may emit hardcoded tooltip-text
    for mod in ("swriter", "scalc", "simpress", "sdraw"):
        root = ET.parse(DIST_DIR / "notebookbar" / mod / "notebookbar.ui").getroot()
        bad_tooltips = []
        for el in root.iter("object"):
            oid = el.attrib.get("id", "")
            if oid.startswith("mo_") and el.attrib.get("class") == "GtkToolButton":
                for prop in el.findall("property"):
                    if prop.attrib.get("name") == "tooltip-text":
                        bad_tooltips.append(oid)
        check(
            f"{mod} mo_* buttons omit hardcoded tooltip-text (native LO translation)",
            len(bad_tooltips) == 0,
            f"found={bad_tooltips}",
        )

    # Verify build.py --lang es & --lang fr produce localized Ribbon group labels
    es_build = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build.py"), "--lang", "es"],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    check("build.py --lang es exits 0", es_build.returncode == 0, es_build.stderr.strip())
    for mod, expected_label in (
        ("swriter", "Edición"),
        ("scalc", "Herramientas de hoja"),
        ("simpress", "Presentar"),
        ("sdraw", "Organizar"),
    ):
        ui_text = (DIST_DIR / "notebookbar" / mod / "notebookbar.ui").read_text(encoding="utf-8")
        check(f"{mod} --lang es contains '{expected_label}'", expected_label in ui_text)

    fr_build = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build.py"), "--lang", "fr"],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    check("build.py --lang fr exits 0", fr_build.returncode == 0, fr_build.stderr.strip())
    check(
        "simpress --lang fr contains 'Présenter'",
        "Présenter" in (DIST_DIR / "notebookbar" / "simpress" / "notebookbar.ui").read_text(encoding="utf-8"),
    )

    # Restore default blue + en build
    restore_res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build.py"), "--palette", "blue", "--lang", "en"],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    check("build.py --palette blue --lang en restore exits 0", restore_res.returncode == 0, restore_res.stderr.strip())

    # Bilingual EN / ES CLI help checks
    for rel, flag in (
        ("install.sh", "--help"),
        ("uninstall.sh", "--help"),
        ("scripts/material-office-launch", "--help-material-office"),
        ("scripts/quick-install.sh", "--help"),
    ):
        en_env = os.environ.copy()
        en_env.pop("MATERIALOFFICE_LANG", None)
        en_env["LC_ALL"] = "en_US.UTF-8"
        en_res = subprocess.run(["bash", str(REPO_ROOT / rel), flag], capture_output=True, text=True, env=en_env)
        check(f"{rel} {flag} EN output", en_res.returncode == 0 and "Usage:" in en_res.stdout, en_res.stdout[:120])

        es_env = os.environ.copy()
        es_env.pop("MATERIALOFFICE_LANG", None)
        es_env["LC_ALL"] = "es_ES.UTF-8"
        es_res = subprocess.run(["bash", str(REPO_ROOT / rel), flag], capture_output=True, text=True, env=es_env)
        check(f"{rel} {flag} ES output", es_res.returncode == 0 and "Uso:" in es_res.stdout, es_res.stdout[:120])


def verify_flatpak_mock() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="material-office-flatpak-"))
    try:
        native_base = find_libreoffice_base(runtime="native")
        mock_fp = tmp_dir / "mock-flatpak"
        mock_fp.mkdir(parents=True, exist_ok=True)
        (mock_fp / "share").symlink_to(native_base / "share")

        home_dir = tmp_dir / "home"
        data_dir = home_dir / ".local" / "share" / "material-office"
        for pname in ("blue", "teal"):
            (data_dir / "overrides" / pname).mkdir(parents=True, exist_ok=True)
            for mode in ("light", "dark"):
                shutil.copyfile(
                    DIST_DIR / "gtk-overrides" / pname / f"{mode}.css",
                    data_dir / "overrides" / pname / f"{mode}.css",
                )
        for fname in ("setup_lo_share.py", "lo_paths.py", "sync_profile.py", "i18n.py", "tokens.json", "palettes.json"):
            shutil.copyfile(DIST_DIR / "share" / fname, data_dir / fname)
        for mod in ("swriter", "scalc", "simpress", "sdraw"):
            mod_dir = data_dir / "notebookbar" / mod
            mod_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(DIST_DIR / "notebookbar" / mod / "notebookbar.ui", mod_dir / "notebookbar.ui")

        env = os.environ.copy()
        env["HOME"] = str(home_dir)
        env["MATERIALOFFICE_FLATPAK_BASE"] = str(mock_fp)
        env["MATERIALOFFICE_SKIP_PGREP"] = "1"
        env.pop("XDG_CONFIG_HOME", None)
        env.pop("XDG_DATA_HOME", None)

        # Verify lo_paths resolves mock Flatpak base
        old_fp_env = os.environ.get("MATERIALOFFICE_FLATPAK_BASE")
        os.environ["MATERIALOFFICE_FLATPAK_BASE"] = str(mock_fp)
        try:
            check(
                "lo_paths.find_libreoffice_base(runtime='flatpak') detects mock",
                find_libreoffice_base(runtime="flatpak").resolve() == mock_fp.resolve(),
            )
        finally:
            if old_fp_env is None:
                os.environ.pop("MATERIALOFFICE_FLATPAK_BASE", None)
            else:
                os.environ["MATERIALOFFICE_FLATPAK_BASE"] = old_fp_env

        # Verify setup_lo_share.py --runtime flatpak points symlinks to /app/libreoffice
        fp_shadow = data_dir / "lo-share-flatpak"
        sh_res = subprocess.run(
            [
                sys.executable,
                str(data_dir / "setup_lo_share.py"),
                "--runtime", "flatpak",
                "--notebookbar-dir", str(data_dir / "notebookbar"),
                "--dest", str(fp_shadow),
                "--print-relpath",
            ],
            capture_output=True, text=True, env=env,
        )
        fp_rel = sh_res.stdout.strip()
        check(
            "setup_lo_share.py --runtime flatpak exits 0 with non-empty relpath",
            sh_res.returncode == 0 and bool(fp_rel),
            sh_res.stderr.strip() or sh_res.stdout.strip(),
        )
        compact_link = fp_shadow / "config" / "soffice.cfg" / "modules" / "scalc" / "ui" / "notebookbar_compact.ui"
        check(
            "Flatpak shadow sibling symlink targets /app/libreoffice/share/...",
            compact_link.is_symlink() and str(os.readlink(compact_link)).startswith(f"{FLATPAK_SANDBOX_LO_BASE}/share/"),
            str(os.readlink(compact_link)) if compact_link.is_symlink() else "not a symlink",
        )
        patched_link = fp_shadow / "config" / "soffice.cfg" / "modules" / "scalc" / "ui" / "notebookbar.ui"
        check(
            "Flatpak shadow patched notebookbar.ui targets local override",
            patched_link.is_symlink() and patched_link.resolve() == (data_dir / "notebookbar" / "scalc" / "notebookbar.ui").resolve(),
        )

        # Verify launcher --runtime flatpak --palette teal --dark --print-env
        l_res = subprocess.run(
            [
                str(DIST_DIR / "bin" / "material-office"),
                "--runtime", "flatpak",
                "--palette", "teal",
                "--dark",
                "--print-env",
            ],
            capture_output=True, text=True, env=env,
        )
        parsed = dict(line.split("=", 1) for line in l_res.stdout.strip().splitlines() if "=" in line)
        check(
            "material-office --runtime flatpak --palette teal --dark sets RUNTIME/GTK_THEME/relpath",
            l_res.returncode == 0
            and parsed.get("RUNTIME") == "flatpak"
            and parsed.get("GTK_THEME") == "MaterialOffice-MD3-Teal-Dark"
            and bool(parsed.get("BRAND_SHARE_SUBDIR")),
            str(parsed) + " " + l_res.stderr,
        )
        fp_gtk_dir = home_dir / ".var" / "app" / FLATPAK_APP_ID / "config" / "gtk-3.0"
        check(
            "Flatpak launcher symlinks gtk.css inside app config",
            (fp_gtk_dir / "gtk.css").is_symlink()
            and (fp_gtk_dir / "gtk.css").resolve() == (data_dir / "overrides" / "teal" / "dark.css").resolve(),
        )
        fp_settings = (fp_gtk_dir / "settings.ini").read_text(encoding="utf-8")
        check(
            "Flatpak launcher writes managed settings.ini",
            "# Managed by MaterialOffice" in fp_settings and "gtk-theme-name=MaterialOffice-MD3-Teal-Dark" in fp_settings,
            fp_settings,
        )
        fp_reg = home_dir / ".var" / "app" / FLATPAK_APP_ID / "config" / "libreoffice" / "4" / "user" / "registrymodifications.xcu"
        fp_props = _read_reg_props(fp_reg)
        check(
            "Flatpak launcher syncs Teal Dark into Flatpak profile",
            fp_props.get(("/org.openoffice.Office.UI/ColorScheme", "CurrentColorScheme")) == "MaterialOffice MD3 Teal Dark",
            str(fp_props),
        )

        # Verify install.sh --runtime flatpak --dry-run exits 0
        inst_res = subprocess.run(
            ["bash", str(REPO_ROOT / "install.sh"), "--runtime", "flatpak", "--dry-run"],
            cwd=REPO_ROOT, capture_output=True, text=True, env=env,
        )
        check("install.sh --runtime flatpak --dry-run exits 0", inst_res.returncode == 0, inst_res.stderr.strip())
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def verify_release_and_quick_install() -> None:
    tokens = json.loads((REPO_ROOT / "tokens" / "md3-blue.json").read_text(encoding="utf-8"))
    version = tokens["meta"]["version"]
    release_dir = DIST_DIR / "release"
    if release_dir.exists():
        shutil.rmtree(release_dir)

    pkg_res = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "package_release.py"), "--skip-build", "--out-dir", str(release_dir)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    check("package_release.py --skip-build exits 0", pkg_res.returncode == 0, pkg_res.stderr.strip() or pkg_res.stdout.strip())

    tar_path = release_dir / f"MaterialOffice-v{version}.tar.gz"
    oxt_path = release_dir / f"MaterialOffice-MD3-v{version}.oxt"
    sums_path = release_dir / "SHA256SUMS.txt"
    check(f"{tar_path.name} exists", tar_path.is_file())
    check(f"{oxt_path.name} exists", oxt_path.is_file())
    check("SHA256SUMS.txt exists", sums_path.is_file())

    sha_res = subprocess.run(
        ["sha256sum", "-c", "SHA256SUMS.txt"],
        cwd=release_dir,
        capture_output=True,
        text=True,
    )
    check("sha256sum -c SHA256SUMS.txt passes", sha_res.returncode == 0, sha_res.stderr.strip() or sha_res.stdout.strip())

    qi_res = subprocess.run(
        [
            "bash",
            str(REPO_ROOT / "scripts" / "quick-install.sh"),
            "--local-tarball",
            str(tar_path),
            "--local-checksums",
            str(sums_path),
            "--dry-run",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    check(
        "quick-install.sh offline checksum + extract + --dry-run exits 0",
        qi_res.returncode == 0 and "OK" in qi_res.stdout,
        qi_res.stderr.strip() or qi_res.stdout[-400:],
    )

    import tarfile
    with tarfile.open(tar_path, "r:gz") as tf:
        members = set(tf.getnames())
    prefix = f"MaterialOffice-v{version}"
    for required in ("i18n/labels.json", "scripts/i18n.py", "README.md", "README.es.md"):
        check(f"{tar_path.name} includes {required}", f"{prefix}/{required}" in members)


def main() -> None:
    run_build()
    verify_tokens_and_oxt()
    verify_icons_oxt()
    verify_notebookbar_ui()
    verify_gtk3_css()
    verify_launcher_isolation()
    verify_profile_sync()
    verify_shell_scripts()
    verify_unopkg_lifecycle()
    verify_i18n()
    verify_flatpak_mock()
    verify_release_and_quick_install()
    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
