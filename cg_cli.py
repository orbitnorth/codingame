#!/usr/bin/env python3
"""CLI for browsing, testing, submitting, and managing CodinGame games."""

import argparse
import json
import sys
from pathlib import Path

from cg import CodinGameClient, CodinGameError


def cmd_browse(client: CodinGameClient, args: argparse.Namespace) -> None:
    if args.challenges:
        challenges = client.list_challenges()
        for c in challenges[: args.limit]:
            print(f"{c['status']:8s} | {c['public_id']:40s} | {c['title']}")
        return

    res = client.list_puzzles(
        category=args.category,
        search=args.search,
        played=True if args.played else None,
        limit=args.limit,
        offset=args.offset,
    )
    print(f"Showing {len(res['puzzles'])} of {res['total']} playable puzzles:")
    for p in res["puzzles"]:
        played_mark = "*" if p.get("played") else " "
        print(
            f"[{played_mark}] {p['category']:15s} | {p['pretty_id']:40s} | "
            f"rating={p.get('rating', '-')!s:4s} | {p['title']}"
        )


def cmd_register(client: CodinGameClient, args: argparse.Namespace) -> None:
    form_values = json.loads(args.form_json) if args.form_json else None
    resp = client.register_challenge(
        args.id, form_values=form_values, squad_id=args.squad_id
    )
    print(json.dumps(resp, indent=2))


def cmd_info(client: CodinGameClient, args: argparse.Namespace) -> None:
    if args.stats:
        if args.kind != "puzzle":
            raise ValueError("--stats is only supported for puzzles.")
        print(json.dumps(client.get_puzzle_stats(args.id), indent=2))
        return

    if args.stub:
        stub = client.get_stub_generator(args.kind, args.id)
        print(stub.get("stub_generator", ""))
        return

    if args.opponents:
        print(json.dumps(client.get_opponents(args.kind, args.id), indent=2))
        return

    if args.limits:
        print(json.dumps(client.get_limits(args.kind, args.id), indent=2))
        return

    data = client.get_game(args.kind, args.id)
    raw_league = data.get("league")
    league = raw_league.get("name", "-") if isinstance(raw_league, dict) else (raw_league or "-")
    langs = ", ".join(lang["id"] if isinstance(lang, dict) else str(lang) for lang in data.get("languages", []))
    print(f"Title:     {data.get('title')}")
    print(f"League:    {league}")
    print(f"Languages: {langs}")
    if "testcases" in data:
        print("Testcases:")
        for tc in data["testcases"]:
            print(f"  [{tc['index']}] {tc.get('title', '')}")
    print("\n--- STATEMENT ---\n")
    print(data.get("statement", ""))


def cmd_code(client: CodinGameClient, args: argparse.Namespace) -> None:
    resp = client.get_ide_code(args.kind, args.id, language=args.language)
    print(json.dumps(resp, indent=2))


def cmd_test(client: CodinGameClient, args: argparse.Namespace) -> None:
    resp = client.run_test_game(
        args.kind,
        args.id,
        language=args.language,
        code_path=Path(args.file),
        opponents=args.opponents,
        testcase=args.testcase,
        replay_game_id=args.replay,
        show_in_ide=args.show_in_ide,
        overwrite_ide_code=args.overwrite_ide_code,
        overwrite_ide_game_parameters=args.overwrite_ide_params,
        log_format=args.format,
    )
    print(f"Status: {resp.get('status')}")
    if "success" in resp:
        print(f"Success: {resp['success']}")
    if "hint" in resp:
        print(f"Hint: {resp['hint']}")
    limits = resp.get("limits", {}).get("test_games")
    if limits:
        print(f"Test games remaining: {limits['remaining']}/{limits['limit']}")

    log = resp.get("log")
    if isinstance(log, str):
        if args.log_out:
            Path(args.log_out).write_text(log, encoding="utf-8")
            print(f"Full log saved to {args.log_out}")
        lines = log.splitlines()
        print("\n--- LOG TAIL ---")
        for line in lines[-25:]:
            print(line)
    else:
        print(json.dumps(resp, indent=2))


def cmd_submit(client: CodinGameClient, args: argparse.Namespace) -> None:
    resp = client.submit(
        args.kind,
        args.id,
        language=args.language,
        code_path=Path(args.file),
    )
    print(json.dumps(resp, indent=2))


def cmd_submissions(client: CodinGameClient, args: argparse.Namespace) -> None:
    if args.submission_id is not None:
        print(
            json.dumps(
                client.get_submission(args.kind, args.id, args.submission_id), indent=2
            )
        )
        return
    for s in client.list_submissions(args.kind, args.id):
        cur = "*" if s.get("current") else " "
        print(f"[{cur}] {s['submission_id']} | {s['language']:10s} | {s.get('submitted_at', '')}")


def cmd_progress(client: CodinGameClient, args: argparse.Namespace) -> None:
    print(json.dumps(client.get_progress(args.kind, args.id), indent=2))


def cmd_battles(client: CodinGameClient, args: argparse.Namespace) -> None:
    before = args.before
    pages = 50 if args.all else 1
    all_battles = []
    for _ in range(pages):
        res = client.get_battles(
            args.kind,
            args.id,
            submission=args.submission,
            before=before,
            from_id=args.from_id,
        )
        batch = res.get("battles", [])
        if not batch:
            break
        all_battles.extend(batch)
        before = res.get("next_before")
        if before is None or not args.all:
            break

    if args.jsonl:
        for b in all_battles:
            print(json.dumps(b))
        return

    for b in all_battles:
        print(
            f"game={b['game_id']} | done={b.get('done')} | "
            f"my_pos={b.get('my_position')} | {b.get('ended_at', '')}"
        )


def cmd_game(client: CodinGameClient, args: argparse.Namespace) -> None:
    res = client.get_game_log(args.game_id, log_format=args.format)
    if args.format == "text" and isinstance(res.get("log"), str):
        print(res["log"])
    else:
        print(json.dumps(res, indent=2))


def cmd_leaderboard(client: CodinGameClient, args: argparse.Namespace) -> None:
    res = client.get_leaderboard(args.kind, args.id, around_me=args.around_me)
    print(json.dumps(res, indent=2))


def cmd_me(client: CodinGameClient, args: argparse.Namespace) -> None:
    if args.nickname:
        print(json.dumps(client.set_nickname(args.nickname), indent=2))
        return
    if args.quests:
        print(json.dumps(client.get_quests(), indent=2))
        return
    print(json.dumps(client.get_me(), indent=2))


def cmd_squads(client: CodinGameClient, args: argparse.Namespace) -> None:
    if args.create:
        print(json.dumps(client.create_squad(args.id, args.create), indent=2))
        return
    if args.join is not None:
        print(json.dumps(client.join_squad(args.id, args.join), indent=2))
        return
    print(json.dumps(client.list_squads(args.id, search=args.search), indent=2))


def cmd_teams(client: CodinGameClient, args: argparse.Namespace) -> None:
    if args.search_schools:
        print(json.dumps(client.search_schools(args.search_schools), indent=2))
        return
    if args.company is not None or args.school_id is not None:
        kwargs = {}
        if args.company is not None:
            kwargs["company"] = None if args.company == "null" else args.company
        if args.school_id is not None:
            kwargs["school_id"] = None if args.school_id == 0 else args.school_id
        print(json.dumps(client.update_teams(args.id, **kwargs), indent=2))
        return
    print(json.dumps(client.get_teams(args.id), indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CodinGame API v1 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_browse = sub.add_parser("browse", help="List playable puzzles or challenges")
    p_browse.add_argument("--challenges", action="store_true", help="List challenges instead of puzzles")
    p_browse.add_argument("--category", choices=["bot-programming", "optimization", "code-golf"])
    p_browse.add_argument("--search", help="Filter puzzles by title")
    p_browse.add_argument("--played", action="store_true", help="Only puzzles you already played")
    p_browse.add_argument("--limit", type=int, default=30)
    p_browse.add_argument("--offset", type=int, default=0)
    p_browse.set_defaults(func=cmd_browse)

    p_reg = sub.add_parser("register", help="Register for a challenge")
    p_reg.add_argument("id", help="Challenge public_id")
    p_reg.add_argument("--form-json", help="JSON object of registration form_values")
    p_reg.add_argument("--squad-id", type=int, help="Squad ID for squad contests")
    p_reg.set_defaults(func=cmd_register)

    p_info = sub.add_parser("info", help="Show rules, stub generator, opponents, limits, or stats")
    p_info.add_argument("kind", choices=["puzzle", "challenge"])
    p_info.add_argument("id", help="Puzzle pretty_id or challenge public_id")
    p_info.add_argument("--stub", action="store_true", help="Print stub generator")
    p_info.add_argument("--stats", action="store_true", help="Print puzzle stats")
    p_info.add_argument("--opponents", action="store_true", help="Print available opponents")
    p_info.add_argument("--limits", action="store_true", help="Print rate limits")
    p_info.set_defaults(func=cmd_info)

    p_code = sub.add_parser("code", help="Fetch current code saved in the CodinGame IDE")
    p_code.add_argument("kind", choices=["puzzle", "challenge"])
    p_code.add_argument("id")
    p_code.add_argument("--language")
    p_code.set_defaults(func=cmd_code)

    p_test = sub.add_parser("test", help="Run a test game or testcase")
    p_test.add_argument("kind", choices=["puzzle", "challenge"])
    p_test.add_argument("id")
    p_test.add_argument("file", help="Path to bot/solution source file")
    p_test.add_argument("--language", default="Python3")
    p_test.add_argument("--opponents", nargs="+", default=["boss"])
    p_test.add_argument("--testcase", type=int, help="Testcase index (optimization / code golf)")
    p_test.add_argument("--replay", type=int, help="Replay an existing game_id")
    p_test.add_argument("--show-in-ide", action="store_true")
    p_test.add_argument("--overwrite-ide-code", action="store_true")
    p_test.add_argument("--overwrite-ide-params", action="store_true")
    p_test.add_argument("--format", choices=["text", "json"], default="text")
    p_test.add_argument("--log-out", help="Save full text log to file")
    p_test.set_defaults(func=cmd_test)

    p_sub = sub.add_parser("submit", help="Submit code to the arena/validators")
    p_sub.add_argument("kind", choices=["puzzle", "challenge"])
    p_sub.add_argument("id")
    p_sub.add_argument("file")
    p_sub.add_argument("--language", default="Python3")
    p_sub.set_defaults(func=cmd_submit)

    p_subs = sub.add_parser("submissions", help="List or inspect past submissions")
    p_subs.add_argument("kind", choices=["puzzle", "challenge"])
    p_subs.add_argument("id")
    p_subs.add_argument("--submission-id", type=int)
    p_subs.set_defaults(func=cmd_submissions)

    p_prog = sub.add_parser("progress", help="Check ranking/submission progress")
    p_prog.add_argument("kind", choices=["puzzle", "challenge"])
    p_prog.add_argument("id")
    p_prog.set_defaults(func=cmd_progress)

    p_bat = sub.add_parser("battles", help="List recent ranking battles")
    p_bat.add_argument("kind", choices=["puzzle", "challenge"])
    p_bat.add_argument("id")
    p_bat.add_argument("--submission", type=int)
    p_bat.add_argument("--from-id", type=int, help="Fetch battles from this game_id upward")
    p_bat.add_argument("--before", type=int, help="Pagination cursor")
    p_bat.add_argument("--all", action="store_true", help="Paginate through all available pages")
    p_bat.add_argument("--jsonl", action="store_true", help="Output raw JSON lines")
    p_bat.set_defaults(func=cmd_battles)

    p_game = sub.add_parser("game", help="Fetch the log of a battle by game_id")
    p_game.add_argument("game_id", type=int)
    p_game.add_argument("--format", choices=["text", "json"], default="text")
    p_game.set_defaults(func=cmd_game)

    p_lb = sub.add_parser("leaderboard", help="Show leaderboard")
    p_lb.add_argument("kind", choices=["puzzle", "challenge"])
    p_lb.add_argument("id")
    p_lb.add_argument("--around-me", action="store_true", default=True)
    p_lb.set_defaults(func=cmd_leaderboard)

    p_me = sub.add_parser("me", help="View profile, change nickname, or list quests")
    p_me.add_argument("--nickname", help="Update your CodinGame nickname")
    p_me.add_argument("--quests", action="store_true", help="List unlocked quests")
    p_me.set_defaults(func=cmd_me)

    p_sq = sub.add_parser("squads", help="List, create, or join challenge squads")
    p_sq.add_argument("id", help="Challenge public_id")
    p_sq.add_argument("--search")
    p_sq.add_argument("--create", help="Create a squad with this name")
    p_sq.add_argument("--join", type=int, help="Join squad by squad_id")
    p_sq.set_defaults(func=cmd_squads)

    p_tm = sub.add_parser("teams", help="View or update challenge school/company teams")
    p_tm.add_argument("id", help="Challenge public_id")
    p_tm.add_argument("--company", help="Set company name (or 'null' to clear)")
    p_tm.add_argument("--school-id", type=int, help="Set school ID (or 0 to clear)")
    p_tm.add_argument("--search-schools", help="Search schools by name")
    p_tm.set_defaults(func=cmd_teams)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    client = CodinGameClient()
    try:
        args.func(client, args)
        return 0
    except CodinGameError as err:
        print(f"API Error: {err}", file=sys.stderr)
        return 1
    except Exception as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
