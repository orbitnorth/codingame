#!/usr/bin/env python3
"""Extract stdin fixtures, seed/game_options, and stderr dumps from CodinGame logs."""

import argparse
import json
import re
from pathlib import Path


def extract_from_log(log_text: str, marker: str = "STDIN:") -> dict:
    seed_m = re.search(r"seed=([^\s]+)", log_text)
    options: dict[str, str] = {}
    in_opts = False
    for line in log_text.splitlines():
        if line.startswith("options:"):
            in_opts = True
            rest = line.split(":", 1)[1].strip()
            if "=" in rest:
                k, v = rest.split("=", 1)
                options[k.strip()] = v.strip()
            continue
        if in_opts:
            if line.startswith("    ") and "=" in line:
                k, v = line.strip().split("=", 1)
                options[k.strip()] = v.strip()
            else:
                in_opts = False

    stdin_lines: list[str] = []
    marker_re = re.compile(re.escape(marker) + r"\s?(.*)$")
    for line in log_text.splitlines():
        m = marker_re.search(line)
        if m:
            stdin_lines.append(m.group(1))

    return {
        "seed": seed_m.group(1) if seed_m else None,
        "options": options,
        "stdin_lines": stdin_lines,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract stdin fixtures & options from CodinGame logs")
    parser.add_argument("log_file", help="Path to saved CodinGame test/battle log")
    parser.add_argument("--marker", default="STDIN:", help="Prefix used in stderr for raw stdin lines")
    parser.add_argument("--out-fixture", help="Write extracted stdin lines to this file")
    parser.add_argument("--out-meta", help="Write extracted seed/options JSON to this file")
    args = parser.parse_args()

    text = Path(args.log_file).read_text(encoding="utf-8")
    parsed = extract_from_log(text, marker=args.marker)

    if args.out_fixture:
        out_p = Path(args.out_fixture)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(
            "\n".join(parsed["stdin_lines"]) + ("\n" if parsed["stdin_lines"] else ""),
            encoding="utf-8",
        )
        print(f"Wrote {len(parsed['stdin_lines'])} stdin lines -> {out_p}")

    meta = {"seed": parsed["seed"], "options": parsed["options"]}
    if args.out_meta:
        meta_p = Path(args.out_meta)
        meta_p.parent.mkdir(parents=True, exist_ok=True)
        meta_p.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print(f"Extracted stdin lines: {len(parsed['stdin_lines'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
