#!/usr/bin/env python3
"""Incremental CodinGame battle miner & lost-game telemetry analyzer."""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cg import CodinGameClient  # noqa: E402


def load_jsonl(path: Path) -> dict[int, dict]:
    records: dict[int, dict] = {}
    if not path.exists():
        return records
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        records[int(obj["game_id"])] = obj
    return records


def save_jsonl(path: Path, records: dict[int, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = [records[k] for k in sorted(records.keys(), reverse=True)]
    path.write_text(
        "\n".join(json.dumps(r) for r in ordered) + ("\n" if ordered else ""),
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync ranked battles and analyze losses")
    parser.add_argument("kind", choices=["puzzle", "challenge"])
    parser.add_argument("id")
    parser.add_argument("--submission", type=int, help="Submission ID (defaults to current)")
    parser.add_argument("--out-dir", help="Directory for battles JSONL and loss logs")
    parser.add_argument("--max-loss-logs", type=int, default=5, help="Max lost battle logs to fetch")
    parser.add_argument("--max-pages", type=int, default=10, help="Max pagination pages to fetch")
    args = parser.parse_args()

    client = CodinGameClient()
    sub_id = args.submission
    if sub_id is None:
        prog = client.get_progress(args.kind, args.id)
        sub_id = prog.get("submission_id")
    if sub_id is None:
        print("No submission_id found.", file=sys.stderr)
        return 1

    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", args.id).strip("_")
    out_dir = Path(args.out_dir) if args.out_dir else (ROOT / "bots" / slug / "logs")
    jsonl_path = out_dir / f"battles_{sub_id}.jsonl"
    records = load_jsonl(jsonl_path)

    unfinished = [gid for gid, r in records.items() if not r.get("done")]
    if unfinished:
        from_id = min(unfinished)
    elif records:
        from_id = max(records.keys())
    else:
        from_id = None

    before = None
    fetched = 0
    for _ in range(args.max_pages):
        res = client.get_battles(args.kind, args.id, submission=sub_id, from_id=from_id, before=before)
        batch = res.get("battles", [])
        if not batch:
            break
        for b in batch:
            records[int(b["game_id"])] = b
            fetched += 1
        before = res.get("next_before")
        if before is None:
            break

    save_jsonl(jsonl_path, records)

    done_games = [r for r in records.values() if r.get("done")]
    wins = sum(1 for r in done_games if r.get("my_position") == 0)
    losses = [r for r in done_games if r.get("my_position", 0) > 0]
    losses.sort(key=lambda r: int(r["game_id"]), reverse=True)

    print(f"Submission {sub_id}: {len(records)} total battles ({fetched} fetched), {len(done_games)} done")
    if done_games:
        print(f"  Wins (pos=0): {wins}/{len(done_games)} ({100.0 * wins / len(done_games):.1f}%)")
    print(f"  Saved JSONL: {jsonl_path}")

    tag_counts: Counter[str] = Counter()
    for r in losses[: args.max_loss_logs]:
        gid = int(r["game_id"])
        log_path = out_dir / f"loss_{gid}.log"
        if not log_path.exists():
            gdata = client.get_game_log(gid)
            log_text = gdata.get("log", "")
            log_path.write_text(log_text, encoding="utf-8")
        else:
            log_text = log_path.read_text(encoding="utf-8")

        seed_m = re.search(r"seed=([^\s]+)", log_text)
        seed = seed_m.group(1) if seed_m else "?"
        timeouts = len(re.findall(r"not provided .* in time|timeout", log_text, re.IGNORECASE))
        for m in re.finditer(r"\bMESSAGE\s+([^\r\n]+)", log_text):
            for tok in m.group(1).split():
                tag_counts[tok] += 1
        print(f"  Loss game={gid} pos={r.get('my_position')} seed={seed} timeouts={timeouts} -> {log_path}")

    if tag_counts:
        print("  MESSAGE tags in sampled losses:", dict(tag_counts.most_common(15)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
