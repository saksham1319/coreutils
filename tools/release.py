#!/usr/bin/env python3
"""Build a distributable coreutils release archive and its SHA-256 manifest.

Usage:
    prismio release
    prismio release --skip-build
    prismio release --with-man
    prismio release --out dist/release

Produces `dist/release/coreutils-<version>-<os>-<arch>.tar.gz` (`.zip` on Windows)
and a matching `.sha256` file, bundling compiled binaries under `bin/` and
generated `.1` man pages under `share/man/man1/`.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUILD_DIR = REPO / ".prismio" / "build" / "release"
MANIFEST = REPO / "build.ums"
MAN_TEMPLATES = REPO / "man"
BUNDLED_HELP2MAN = REPO / "tools" / "help2man"
WINDOWS = os.name == "nt"


def host_platform() -> str:
    """Match Prismio's release naming: macos-arm64, linux-x64, windows-x64."""
    system = {"Darwin": "macos", "Linux": "linux", "Windows": "windows"}.get(
        platform.system(), platform.system().lower()
    )
    machine = platform.machine().lower()
    arch = {"x86_64": "x64", "amd64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(
        machine, machine
    )
    return f"{system}-{arch}"


def read_project_info(manifest: Path) -> tuple[str, str]:
    text = manifest.read_text(encoding="utf-8")
    m_name = re.search(r'^\s*name\s*=\s*"([^"]+)"', text, re.MULTILINE)
    m_ver = re.search(r'^\s*version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    name = m_name.group(1) if m_name else "coreutils"
    version = m_ver.group(1) if m_ver else "0.1.0"
    return name, version


def find_executables(build_dir: Path) -> list[Path]:
    if not build_dir.is_dir():
        sys.exit(f"error: release build directory not found: {build_dir}")
    bins: list[Path] = []
    for entry in sorted(build_dir.iterdir()):
        if not entry.is_file():
            continue
        if WINDOWS:
            if entry.suffix.lower() == ".exe":
                bins.append(entry)
        else:
            if os.access(entry, os.X_OK):
                bins.append(entry)
    if not bins:
        sys.exit(f"error: no executables found in {build_dir}")
    return bins


def resolve_help2man() -> list[str]:
    system_h2m = shutil.which("help2man")
    if system_h2m:
        return [system_h2m]
    perl = shutil.which("perl")
    if perl and BUNDLED_HELP2MAN.is_file():
        return [perl, str(BUNDLED_HELP2MAN)]
    sys.exit("error: help2man (or perl + tools/help2man) is required to generate man pages")


def generate_man_pages(bins: list[Path], out_dir: Path) -> int:
    help2man_cmd = resolve_help2man()
    out_dir.mkdir(parents=True, exist_ok=True)
    generated = 0
    for binary in bins:
        template_name = "test.x" if binary.name == "[" else f"{binary.name}.x"
        template = MAN_TEMPLATES / template_name
        cmd = [*help2man_cmd, "--no-info"]
        if template.is_file():
            cmd.extend(["--include", str(template)])
        cmd.extend(["--output", str(out_dir / f"{binary.name}.1"), str(binary)])
        try:
            result = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=5,
            )
        except subprocess.TimeoutExpired:
            print(f"warning: help2man timed out for {binary.name}", file=sys.stderr)
            continue
        if result.returncode == 0:
            generated += 1
        else:
            print(f"warning: help2man failed for {binary.name}: {result.stderr.strip()}", file=sys.stderr)
    return generated


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Package a coreutils release archive")
    parser.add_argument("--out", default="dist/release", help="Output directory")
    parser.add_argument("--skip-build", action="store_true", help="Reuse existing .prismio/build/release")
    args = parser.parse_args()

    if not args.skip_build:
        print("Building release targets...")
        result = subprocess.run(["prismio", "build", "--release"], cwd=REPO)
        if result.returncode != 0:
            return result.returncode

    name, version = read_project_info(MANIFEST)
    plat = host_platform()
    stem = f"{name}-{version}-{plat}"
    out_dir = (REPO / args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    bins = find_executables(BUILD_DIR)
    print(f"Staging {len(bins)} executables for {stem}...")

    with tempfile.TemporaryDirectory(prefix="coreutils-release-") as tmp:
        stage = Path(tmp) / stem
        bin_dir = stage / "bin"
        bin_dir.mkdir(parents=True)

        for binary in bins:
            shutil.copy2(binary, bin_dir / binary.name)

        for meta in ("LICENSE", "AUTHORS", "README.md"):
            src = REPO / meta
            if src.is_file():
                shutil.copy2(src, stage / meta)

        man_dir = stage / "share" / "man" / "man1"
        count = generate_man_pages(bins, man_dir)
        print(f"Generated {count} man pages")

        if WINDOWS:
            archive = out_dir / f"{stem}.zip"
            with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for path in sorted(stage.rglob("*")):
                    if path.is_file():
                        zf.write(path, path.relative_to(stage.parent))
        else:
            archive = out_dir / f"{stem}.tar.gz"
            with tarfile.open(archive, "w:gz") as tf:
                tf.add(stage, arcname=stem)

    checksum = sha256_file(archive)
    sha_file = out_dir / f"{archive.name}.sha256"
    sha_file.write_text(f"{checksum}  {archive.name}\n", encoding="utf-8")

    print(f"Wrote {archive}")
    print(f"Wrote {sha_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
