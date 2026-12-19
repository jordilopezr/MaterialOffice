#!/usr/bin/env python3
"""Create a lightweight userspace symlink shadow of LibreOffice's share directory
with MaterialOffice's patched Notebookbar .ui files overlaid.

LibreOffice 25.2+ loads Notebookbar .ui files from:
    $BRAND_BASE_DIR/$BRAND_SHARE_SUBDIR/config/soffice.cfg/
Passing -env:BRAND_SHARE_SUBDIR=<relpath> lets us load our MS Office-style
Notebookbar overrides cleanly in userspace without root or disk duplication.
Supports both native installs and Flatpak (where symlinks target /app/libreoffice).
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from lo_paths import FLATPAK_SANDBOX_LO_BASE, find_libreoffice_base


def _clear_and_mkdir(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def _mirror_dir(src_dir: Path, dst_dir: Path, link_base_dir: Path, exclude: set[str]) -> None:
    _clear_and_mkdir(dst_dir)
    for entry in sorted(src_dir.iterdir(), key=lambda p: p.name):
        if entry.name in exclude:
            continue
        link_path = dst_dir / entry.name
        link_path.symlink_to(link_base_dir / entry.name)


def setup_shadow(
    notebookbar_dir: Path,
    dest: Path,
    lo_base: Path,
    target_lo_base: Path | None = None,
) -> str:
    lo_share = lo_base / "share"
    lo_config = lo_share / "config"
    lo_cfg = lo_config / "soffice.cfg"
    lo_modules = lo_cfg / "modules"

    if not lo_modules.is_dir():
        raise FileNotFoundError(f"Expected LibreOffice modules dir at {lo_modules}")

    link_root = target_lo_base if target_lo_base is not None else lo_base
    link_share = link_root / "share"
    link_config = link_share / "config"
    link_cfg = link_config / "soffice.cfg"
    link_modules = link_cfg / "modules"

    overrides: dict[str, Path] = {}
    if notebookbar_dir.is_dir():
        for mod_dir in sorted(notebookbar_dir.iterdir(), key=lambda p: p.name):
            candidate = mod_dir / "notebookbar.ui"
            if mod_dir.is_dir() and candidate.is_file() and (lo_modules / mod_dir.name / "ui").is_dir():
                overrides[mod_dir.name] = candidate.resolve()

    _mirror_dir(lo_share, dest, link_share, {"config"})
    _mirror_dir(lo_config, dest / "config", link_config, {"soffice.cfg"})
    _mirror_dir(lo_cfg, dest / "config" / "soffice.cfg", link_cfg, {"modules"})
    _mirror_dir(lo_modules, dest / "config" / "soffice.cfg" / "modules", link_modules, set(overrides.keys()))

    for mod, ui_override in overrides.items():
        mod_src = lo_modules / mod
        mod_link = link_modules / mod
        mod_dst = dest / "config" / "soffice.cfg" / "modules" / mod
        _mirror_dir(mod_src, mod_dst, mod_link, {"ui"})
        _mirror_dir(mod_src / "ui", mod_dst / "ui", mod_link / "ui", {"notebookbar.ui"})
        (mod_dst / "ui" / "notebookbar.ui").symlink_to(ui_override)

    base_for_rel = str(link_root) if target_lo_base is not None else str(lo_base.resolve())
    return os.path.relpath(str(dest.resolve()), base_for_rel)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build userspace BRAND_SHARE_SUBDIR shadow for MaterialOffice.")
    parser.add_argument("--notebookbar-dir", type=Path, required=True)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--runtime", choices=("auto", "native", "flatpak"), default="auto")
    parser.add_argument("--lo-base", type=Path, default=None)
    parser.add_argument("--target-lo-base", type=Path, default=None)
    parser.add_argument("--print-relpath", action="store_true")
    args = parser.parse_args()

    lo_base = args.lo_base if args.lo_base is not None else find_libreoffice_base(runtime=args.runtime)
    target_lo_base = args.target_lo_base
    if args.runtime == "flatpak" and target_lo_base is None:
        target_lo_base = FLATPAK_SANDBOX_LO_BASE

    relpath = setup_shadow(args.notebookbar_dir, args.dest, lo_base, target_lo_base=target_lo_base)
    if args.print_relpath:
        print(relpath)


if __name__ == "__main__":
    main()
