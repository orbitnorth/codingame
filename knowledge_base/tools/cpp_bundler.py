#!/usr/bin/env python3
"""Bundle a C++17 bot with local #include "..." headers into one CodinGame-ready file."""

import argparse
import re
from pathlib import Path

LOCAL_INC_RE = re.compile(r'^\s*#include\s+"([^"]+)"\s*$')
SYS_INC_RE = re.compile(r'^\s*#include\s+<([^>]+)>\s*$')
PRAGMA_ONCE_RE = re.compile(r'^\s*#pragma\s+once\s*$')


def bundle_file(
    path: Path,
    search_dirs: list[Path],
    visited: set[Path],
    sys_includes: list[str],
    sys_seen: set[str],
) -> list[str]:
    resolved = path.resolve()
    if resolved in visited:
        return []
    visited.add(resolved)

    out: list[str] = []
    for raw_line in resolved.read_text(encoding="utf-8").splitlines():
        if PRAGMA_ONCE_RE.match(raw_line):
            continue
        m_sys = SYS_INC_RE.match(raw_line)
        if m_sys:
            hdr = m_sys.group(1)
            if hdr not in sys_seen:
                sys_seen.add(hdr)
                sys_includes.append(f"#include <{hdr}>")
            continue
        m_loc = LOCAL_INC_RE.match(raw_line)
        if m_loc:
            rel = m_loc.group(1)
            found = None
            for base in [resolved.parent] + search_dirs:
                cand = (base / rel).resolve()
                if cand.exists():
                    found = cand
                    break
            if found is None:
                raise FileNotFoundError(f"Could not resolve #include \"{rel}\" from {resolved}")
            out.append(f"// --- begin {rel} ---")
            out.extend(bundle_file(found, search_dirs, visited, sys_includes, sys_seen))
            out.append(f"// --- end {rel} ---")
            continue
        out.append(raw_line)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Inline local C++ headers into a single CodinGame file")
    parser.add_argument("entry", help="Entry C++ source file (e.g. bots/round1/bot.cpp)")
    parser.add_argument("-o", "--output", required=True, help="Output bundled .cpp path")
    parser.add_argument("-I", "--include-dir", action="append", default=[], help="Extra include search dir")
    args = parser.parse_args()

    entry = Path(args.entry)
    search_dirs = [Path(d) for d in args.include_dir] + [
        Path(__file__).resolve().parents[1] / "templates"
    ]
    sys_includes: list[str] = []
    body = bundle_file(entry, search_dirs, set(), sys_includes, set())

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(sys_includes + [""] + body) + "\n"
    out_path.write_text(content, encoding="utf-8")
    print(f"Bundled {entry} -> {out_path} ({len(content.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
