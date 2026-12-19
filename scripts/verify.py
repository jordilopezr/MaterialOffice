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
from lo_paths import find_libreoffice_base, find_libreoffice_bin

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


def verify_tokens_and_oxt() -> None:
    tokens = json.loads((REPO_ROOT / "tokens" / "md3-blue.json").read_text(encoding="utf-8"))
    check("tokens has light & dark variants", "light" in tokens and "dark" in tokens)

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
        check(
            "ColorSchemes.xcu defines Light & Dark schemes",
            {"MaterialOffice MD3 Light", "MaterialOffice MD3 Dark"}.issubset(scheme_names),
            f"found={scheme_names}",
        )
        for key in ("light", "dark"):
            scheme_name = tokens[key]["scheme_name"]
            expected_accent = str(int(tokens[key]["primary_container"][1:], 16))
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
            check(
                f"ColorSchemes.xcu {scheme_name} AccentColor uses primary_container",
                accent_val == expected_accent,
                f"got={accent_val}, expected={expected_accent}",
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
    tokens = json.loads((REPO_ROOT / "tokens" / "md3-blue.json").read_text(encoding="utf-8"))
    ns = {"oor": OOR_NS}
    expected_light = f"iconsets/images_{tokens['light']['icon_style']}.zip"
    expected_dark = f"iconsets/images_{tokens['dark']['icon_style']}.zip"
    required = {"description.xml", "META-INF/manifest.xml", "Paths.xcu", expected_light, expected_dark}

    with zipfile.ZipFile(ICONS_OXT_PATH, "r") as oxt:
        names = set(oxt.namelist())
        check("Icons OXT contains required entries", required.issubset(names), f"missing={required - names}")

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

        for key, zip_entry in (("light", expected_light), ("dark", expected_dark)):
            catalog = render_catalog(tokens[key]["icon_palette"])
            check(f"MD3 {key} icon catalog has >= 125 commands", len(catalog) >= 125, f"count={len(catalog)}")

            inner_bytes = oxt.read(zip_entry)
            with zipfile.ZipFile(io.BytesIO(inner_bytes), "r") as izf:
                iz_names = set(izf.namelist())
                check(
                    f"{zip_entry} overlays Colibre base (>4000 entries)",
                    len(iz_names) > 4000,
                    f"entries={len(iz_names)}",
                )
                generated_paths: set[str] = set()
                for cmd in catalog:
                    for rel, exp_vb in (
                        (f"cmd/sc_{cmd}.svg", "0 0 16 16"),
                        (f"cmd/lc_{cmd}.svg", "0 0 24 24"),
                        (f"cmd/32/{cmd}.svg", "0 0 32 32"),
                    ):
                        check(f"{zip_entry} has {rel}", rel in iz_names) if len(generated_paths) < 3 else None
                        assert rel in iz_names, f"Missing {rel} in {zip_entry}"
                        svg_root = ET.fromstring(izf.read(rel))
                        assert svg_root.attrib.get("viewBox") == exp_vb, f"Bad viewBox on {rel}: {svg_root.attrib}"
                        generated_paths.add(rel)
                check(
                    f"All {len(generated_paths)} MD3 SVGs in {zip_entry} parse cleanly with exact viewBox",
                    len(generated_paths) == len(catalog) * 3,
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
        (data_dir / "overrides").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DIST_DIR / "gtk-overrides" / "dark.css", data_dir / "overrides" / "dark.css")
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

    for theme_name in ("MaterialOffice-MD3-Light", "MaterialOffice-MD3-Dark"):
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

    for mode in ("light", "dark"):
        override_path = DIST_DIR / "gtk-overrides" / f"{mode}.css"
        check(f"gtk-overrides/{mode}.css exists", override_path.is_file())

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
            f"GTK3 CssProvider validates gtk-overrides/{mode}.css with 0 errors",
            len(errors) == 0,
            "; ".join(errors[:5]),
        )


def verify_launcher_isolation() -> None:
    tmp_home = Path(tempfile.mkdtemp(prefix="material-office-home-"))
    try:
        overrides_dir = tmp_home / ".local" / "share" / "material-office" / "overrides"
        overrides_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DIST_DIR / "gtk-overrides" / "light.css", overrides_dir / "light.css")
        shutil.copyfile(DIST_DIR / "gtk-overrides" / "dark.css", overrides_dir / "dark.css")

        real_lo_cfg = tmp_home / ".config" / "libreoffice"
        real_lo_cfg.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["HOME"] = str(tmp_home)
        env.pop("XDG_CONFIG_HOME", None)
        env.pop("XDG_DATA_HOME", None)

        for mode, expected_theme, expected_dark in (
            ("light", "MaterialOffice-MD3-Light", "0"),
            ("dark", "MaterialOffice-MD3-Dark", "1"),
        ):
            res = subprocess.run(
                [str(DIST_DIR / "bin" / "material-office"), f"--{mode}", "--print-env"],
                capture_output=True,
                text=True,
                env=env,
            )
            check(
                f"material-office --{mode} --print-env exits 0",
                res.returncode == 0,
                res.stderr.strip(),
            )
            parsed = dict(
                line.split("=", 1) for line in res.stdout.strip().splitlines() if "=" in line
            )
            expected_xdg = tmp_home / ".config" / "material-office" / f"xdg-{mode}"
            check(
                f"material-office --{mode} sets GTK_THEME={expected_theme}",
                parsed.get("GTK_THEME") == expected_theme,
                str(parsed),
            )
            check(
                f"material-office --{mode} sets isolated XDG_CONFIG_HOME",
                Path(parsed.get("XDG_CONFIG_HOME", "")) == expected_xdg,
                str(parsed),
            )
            gtk_css_link = expected_xdg / "gtk-3.0" / "gtk.css"
            check(
                f"material-office --{mode} symlinks gtk.css to overrides/{mode}.css",
                gtk_css_link.is_symlink()
                and gtk_css_link.resolve() == (overrides_dir / f"{mode}.css").resolve(),
                str(gtk_css_link),
            )
            lo_link = expected_xdg / "libreoffice"
            check(
                f"material-office --{mode} symlinks libreoffice profile dir",
                lo_link.is_symlink() and lo_link.resolve() == real_lo_cfg.resolve(),
                str(lo_link),
            )
            settings_ini = (expected_xdg / "gtk-3.0" / "settings.ini").read_text(encoding="utf-8")
            check(
                f"material-office --{mode} sets gtk-application-prefer-dark-theme={expected_dark}",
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
        (data_dir / "overrides").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DIST_DIR / "gtk-overrides" / "light.css", data_dir / "overrides" / "light.css")
        shutil.copyfile(DIST_DIR / "gtk-overrides" / "dark.css", data_dir / "overrides" / "dark.css")
        shutil.copyfile(sync_script, data_dir / "sync_profile.py")
        shutil.copyfile(tokens_file, data_dir / "tokens.json")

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
    verify_release_and_quick_install()
    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
