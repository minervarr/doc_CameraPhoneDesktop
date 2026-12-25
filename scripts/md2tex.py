#!/usr/bin/env python3
"""Convert the repository's Markdown docs to raw LaTeX for AI reading.

This is a one-shot/utility converter, not a LaTeX renderer. It produces
`<name>.tex` next to each source `.md`:
  - headings become \\section*/\\subsection*/...
  - everything else is kept verbatim inside \\begin{verbatim}, so paths,
    tables, code fences, underscores and pipes need no escaping and the raw
    file stays readable.
  - Markdown code-fence markers are removed; the code itself is kept.

The `.md` files are left in place. The user's retention rule forbids deleting
or moving them without confirmation.

Usage:
  python3 scripts/md2tex.py
  python3 scripts/md2tex.py --check
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "build", "dist", "prototype", "libs"}

PREAMBLE = r"""% Raw LaTeX documentation for AI reading.
% Generated from the Markdown source by scripts/md2tex.py.
% Not intended for rendering; body text is deliberately verbatim.
\documentclass[11pt]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\begin{document}
"""


def escape_heading(text: str) -> str:
    out = []
    for ch in text:
        if ch == "\\":
            out.append(r"\textbackslash{}")
        elif ch == "{":
            out.append(r"\{")
        elif ch == "}":
            out.append(r"\}")
        elif ch == "_":
            out.append(r"\_")
        elif ch == "&":
            out.append(r"\&")
        elif ch == "%":
            out.append(r"\%")
        elif ch == "#":
            out.append(r"\#")
        elif ch == "$":
            out.append(r"\$")
        elif ch == "~":
            out.append(r"\textasciitilde{}")
        elif ch == "^":
            out.append(r"\textasciicircum{}")
        else:
            out.append(ch)
    return "".join(out)


def convert(md: Path, rel: str) -> str:
    lines = md.read_text(encoding="utf-8").splitlines()
    out = [PREAMBLE, f"% source: {rel}\n"]
    in_body = False
    in_fence = False

    def add_body(line: str) -> None:
        # The docs are raw LaTeX for AI reading; keep Markdown-style links but
        # point them at the .tex siblings, not the legacy .md files.
        line = line.replace(".md)", ".tex)").replace(".md#", ".tex#")
        line = re.sub(r"\[([^\]]*?)\.md\]", r"[\1.tex]", line)
        out.append(line + "\n")

    def open_body() -> None:
        nonlocal in_body
        if not in_body:
            out.append("\\begin{verbatim}\n")
            in_body = True

    def close_body() -> None:
        nonlocal in_body
        if in_body:
            out.append("\\end{verbatim}\n")
            in_body = False

    for line in lines:
        stripped = line.strip()

        if stripped.startswith("```"):
            # Fence marker: keep the code, drop the marker.
            in_fence = not in_fence
            continue

        if in_fence:
            open_body()
            add_body(line)
            continue

        heading = None
        for mark, cmd in (
            ("#### ", "paragraph"),
            ("### ", "subsubsection"),
            ("## ", "subsection"),
            ("# ", "section"),
        ):
            if line.startswith(mark):
                heading = (cmd, line[len(mark):].strip())
                break

        if heading:
            close_body()
            cmd, text = heading
            out.append(f"\\{cmd}*{{{escape_heading(text)}}}\n")
        else:
            open_body()
            add_body(line)

    close_body()
    out.append("\\end{document}\n")
    return "".join(out)


def iter_markdown(root: Path):
    for path in sorted(root.rglob("*.md")):
        rel_parts = set(path.relative_to(root).parts)
        if rel_parts & SKIP_DIRS:
            continue
        yield path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", help="repository root")
    ap.add_argument("--check", action="store_true",
                    help="fail if a .tex file is missing or stale")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    failures = 0
    for md in iter_markdown(root):
        tex = md.with_suffix(".tex")
        rel = md.relative_to(root).as_posix()
        content = convert(md, rel)
        if args.check:
            if not tex.exists():
                print(f"missing: {tex.relative_to(root)}", file=sys.stderr)
                failures += 1
            elif tex.read_text(encoding="utf-8") != content:
                print(f"stale:   {tex.relative_to(root)}", file=sys.stderr)
                failures += 1
        else:
            tex.write_text(content, encoding="utf-8")
            print(f"wrote {tex.relative_to(root)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
