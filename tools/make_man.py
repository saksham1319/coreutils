#!/usr/bin/env python3
"""Write one man page per tool from what the tool itself says for --help.

    python3 tools/make_man.py BUILD_DIR OUT_DIR
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def roff(text: str) -> str:
    """A line of plain text as roff reads it back unchanged."""
    line = text.replace("\\", "\\e").replace("-", "\\-")
    return "\\&" + line if line.startswith((".", "'")) else line


def page(name: str, help_text: str) -> str:
    """The man page for `name`: usage lines, the summary, then the rest verbatim."""
    lines = help_text.rstrip("\n").split("\n")
    usage = []
    while lines and lines[0].startswith(("Usage: ", "   or: ")):
        usage.append(lines.pop(0)[7:])
    summary = []
    while lines and lines[0] and not lines[0].startswith(" "):
        summary.append(lines.pop(0))
    title = summary[0].rstrip(".") if summary else "part of Prismio coreutils"
    out = [f'.TH "{name.upper()}" "1" "" "Prismio coreutils" "User Commands"',
           ".SH NAME", f"{roff(name)} \\- {roff(title)}",
           ".SH SYNOPSIS", ".nf", *map(roff, usage), ".fi"]
    if summary:
        out += [".SH DESCRIPTION", *map(roff, summary)]
    rest = "\n".join(lines).strip("\n")
    if rest:
        out += [".SH OPTIONS", ".nf", *map(roff, rest.split("\n")), ".fi"]
    return "\n".join(out) + "\n"


def write_pages(tools: list[Path], out_dir: Path) -> int:
    """Pages for the tools that answer --help with a usage message; how many."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for tool in tools:
        name = tool.stem if tool.suffix == ".exe" else tool.name
        result = subprocess.run([name, "--help"], executable=str(tool), capture_output=True,
                                text=True, timeout=10, stdin=subprocess.DEVNULL)
        if not result.stdout.startswith("Usage: "):
            continue
        (out_dir / f"{name}.1").write_text(page(name, result.stdout), encoding="utf-8")
        written += 1
    return written


if __name__ == "__main__":
    build, out = Path(sys.argv[1]), Path(sys.argv[2])
    executables = sorted(p for p in build.iterdir() if p.is_file() and not p.name.endswith(".inputs"))
    print(f"Wrote {write_pages(executables, out)} man pages to {out}")
