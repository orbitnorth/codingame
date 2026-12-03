#!/usr/bin/env python3
"""Phase-0 Contest Bootstrapper: fetches rules/stub/opponents/limits and scaffolds bots/<slug>/."""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cg import CodinGameClient  # noqa: E402


def extract_cpp_from_md(md_path: Path) -> str:
    text = md_path.read_text(encoding="utf-8")
    m = re.search(r"```(?:cpp|c\+\+)\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if not m:
        raise ValueError(f"No C++ code block found in {md_path}")
    return m.group(1).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a CodinGame challenge/puzzle workspace")
    parser.add_argument("kind", choices=["puzzle", "challenge"])
    parser.add_argument("id", help="Challenge public_id or puzzle pretty_id")
    parser.add_argument("--lang", choices=["python", "cpp"], default="python")
    parser.add_argument("--out-dir", help="Target directory (default: bots/<id>)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing bot file")
    args = parser.parse_args()

    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.id).strip("_")
    out_dir = Path(args.out_dir) if args.out_dir else (ROOT / "bots" / slug)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "fixtures").mkdir(exist_ok=True)
    (out_dir / "logs").mkdir(exist_ok=True)

    client = CodinGameClient()
    game = client.get_game(args.kind, args.id)
    stub = client.get_stub_generator(args.kind, args.id)
    limits = client.get_limits(args.kind, args.id)
    opponents = {}
    if game.get("category", "bot-programming") == "bot-programming" or args.kind == "challenge":
        try:
            opponents = client.get_opponents(args.kind, args.id)
        except Exception:
            opponents = {}

    raw_league = game.get("league")
    league = raw_league.get("name", "-") if isinstance(raw_league, dict) else (raw_league or "-")
    langs = ", ".join(
        l["id"] if isinstance(l, dict) else str(l) for l in game.get("languages", [])
    )

    spec_lines = [
        f"# {game.get('title', args.id)} (`{args.id}`)",
        "",
        f"- **Kind:** `{args.kind}`",
        f"- **League:** `{league}`",
        f"- **Players:** `{game.get('players_min', '?')}..{game.get('players_max', '?')}`",
        f"- **Languages:** {langs}",
        "",
        "## Stub Generator",
        "```text",
        stub.get("stub_generator", "").strip(),
        "```",
        "",
        "## Statement",
        game.get("statement", "").strip(),
        "",
        "## Limits",
        "```json",
        json.dumps(limits, indent=2),
        "```",
    ]
    if opponents:
        spec_lines += [
            "",
            "## Opponents",
            "```json",
            json.dumps(opponents, indent=2),
            "```",
        ]

    spec_path = out_dir / "SPEC.md"
    spec_path.write_text("\n".join(spec_lines) + "\n", encoding="utf-8")

    templates_dir = ROOT / "knowledge_base" / "templates"
    if args.lang == "python":
        bot_path = out_dir / "bot.py"
        if args.force or not bot_path.exists():
            bot_path.write_text(
                (templates_dir / "bot_template.py").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
    else:
        bot_path = out_dir / "bot.cpp"
        if args.force or not bot_path.exists():
            bot_path.write_text(
                extract_cpp_from_md(templates_dir / "cpp_bot_template.md"),
                encoding="utf-8",
            )

    print(f"Scaffolded {out_dir}")
    print(f"  SPEC: {spec_path}")
    print(f"  BOT:  {bot_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
