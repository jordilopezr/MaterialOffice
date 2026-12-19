#!/usr/bin/env python3
"""Package MaterialOffice release artifacts into dist/release/.

Outputs:
  - MaterialOffice-v<version>.tar.gz       Clean source tarball (no dist/, .git/, __pycache__/)
  - MaterialOffice-MD3-v<version>.oxt      Standalone multiplatform color scheme extension
  - SHA256SUMS.txt                         SHA-256 digests for all release assets
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOKENS_PATH = REPO_ROOT / "tokens" / "md3-blue.json"
DIST_DIR = REPO_ROOT / "dist"

INCLUDE_ITEMS = (
    "README.md",
    "README.es.md",
    "LICENSE",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "install.sh",
    "uninstall.sh",
    "tokens",
    "i18n",
    "src",
    "scripts",
    "docs",
)

EXECUTABLE_RELPATHS = {
    "install.sh",
    "uninstall.sh",
    "scripts/material-office-launch",
    "scripts/quick-install.sh",
    "scripts/package_release.py",
    "scripts/build.py",
    "scripts/verify.py",
    "scripts/sync_profile.py",
    "scripts/setup_lo_share.py",
}

EXCLUDE_NAMES = {"__pycache__", ".DS_Store", ".git", "dist"}
EXCLUDE_SUFFIXES = (".pyc", ".pyo")
FIXED_MTIME = 1767225600  # 2026-01-01T00:00:00Z for reproducible tarballs


def _should_skip(path: Path) -> bool:
    if path.name in EXCLUDE_NAMES:
        return True
    if path.suffix in EXCLUDE_SUFFIXES:
        return True
    return False


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _add_file_to_tar(tf: tarfile.TarFile, src: Path, arcname: str, rel_posix: str) -> None:
    data = src.read_bytes()
    info = tarfile.TarInfo(name=arcname)
    info.size = len(data)
    info.mtime = FIXED_MTIME
    info.uid = 0
    info.gid = 0
    info.uname = ""
    info.gname = ""
    is_exec = rel_posix in EXECUTABLE_RELPATHS or os.access(src, os.X_OK)
    info.mode = 0o755 if is_exec else 0o644
    tf.addfile(info, io.BytesIO(data))


def _add_path_recursive(tf: tarfile.TarFile, path: Path, top_prefix: str) -> None:
    if _should_skip(path):
        return
    rel_posix = path.relative_to(REPO_ROOT).as_posix()
    arcname = f"{top_prefix}/{rel_posix}"
    if path.is_dir():
        info = tarfile.TarInfo(name=arcname)
        info.type = tarfile.DIRTYPE
        info.mode = 0o755
        info.mtime = FIXED_MTIME
        info.uid = 0
        info.gid = 0
        tf.addfile(info)
        for child in sorted(path.iterdir(), key=lambda p: p.name):
            _add_path_recursive(tf, child, top_prefix)
    elif path.is_file():
        _add_file_to_tar(tf, path, arcname, rel_posix)


def package_release(out_dir: Path, skip_build: bool = False) -> tuple[Path, Path, Path]:
    tokens = json.loads(TOKENS_PATH.read_text(encoding="utf-8"))
    version = tokens["meta"]["version"]

    if not skip_build:
        res = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "build.py")],
            cwd=REPO_ROOT,
        )
        if res.returncode != 0:
            raise RuntimeError(f"build.py failed with exit code {res.returncode}")

    oxt_src = DIST_DIR / "MaterialOffice-MD3.oxt"
    if not oxt_src.is_file():
        raise FileNotFoundError(f"Missing built extension: {oxt_src} (run without --skip-build)")

    out_dir.mkdir(parents=True, exist_ok=True)
    top_prefix = f"MaterialOffice-v{version}"
    tar_path = out_dir / f"{top_prefix}.tar.gz"
    oxt_out = out_dir / f"MaterialOffice-MD3-v{version}.oxt"
    sums_path = out_dir / "SHA256SUMS.txt"

    with tarfile.open(tar_path, "w:gz", format=tarfile.GNU_FORMAT) as tf:
        root_info = tarfile.TarInfo(name=top_prefix)
        root_info.type = tarfile.DIRTYPE
        root_info.mode = 0o755
        root_info.mtime = FIXED_MTIME
        root_info.uid = 0
        root_info.gid = 0
        tf.addfile(root_info)

        for item in INCLUDE_ITEMS:
            target = REPO_ROOT / item
            if not target.exists():
                raise FileNotFoundError(f"Required release file/dir missing: {target}")
            _add_path_recursive(tf, target, top_prefix)

    shutil.copyfile(oxt_src, oxt_out)

    assets = (tar_path, oxt_out)
    sum_lines = [f"{_sha256_file(asset)}  {asset.name}" for asset in assets]
    sums_path.write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    print(f"Packaged release v{version} in {out_dir}:")
    for asset in assets:
        size_kb = asset.stat().st_size / 1024
        digest = _sha256_file(asset)
        print(f"  - {asset.name:36s} ({size_kb:6.1f} KB)  sha256:{digest[:16]}...")
    print(f"  - {sums_path.name}")
    return tar_path, oxt_out, sums_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Package MaterialOffice release artifacts.")
    parser.add_argument("--skip-build", action="store_true", help="Reuse existing dist/ artifacts")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DIST_DIR / "release",
        help="Output directory for release assets (default: dist/release)",
    )
    args = parser.parse_args()
    package_release(args.out_dir, skip_build=args.skip_build)


if __name__ == "__main__":
    main()
