#!/usr/bin/env python3
"""Offline, deterministic acceptance and unit tests for Python 3 templates,
algorithm snippets, and opt_bench.py.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = REPO_ROOT / "knowledge_base" / "templates"
TOOLS_DIR = REPO_ROOT / "knowledge_base" / "tools"

if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

import advanced_algorithms as adv  # noqa: E402
import opt_template  # noqa: E402


class _FakeExpiredDeadline:
    def expired(self) -> bool:
        return True


class TestSnippetSelfTests(unittest.TestCase):
    def test_algorithms_snippets_self_tests(self) -> None:
        script = TEMPLATES_DIR / "algorithms_snippets.py"
        proc = subprocess.run(
            [sys.executable, "-B", str(script)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        self.assertIn("all self-tests passed", proc.stdout)

    def test_advanced_algorithms_self_tests(self) -> None:
        script = TEMPLATES_DIR / "advanced_algorithms.py"
        proc = subprocess.run(
            [sys.executable, "-B", str(script)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        self.assertIn("all self-tests passed", proc.stdout)


class TestAdvancedAlgorithmsUnit(unittest.TestCase):
    def test_rhea_search_variants_and_expired_deadline(self) -> None:
        target = [2, 1, 0, 2]

        def eval_fn(seq: list[int]) -> float:
            return float(sum(1 for a, b in zip(seq, target) if a == b))

        def mut_with_rng(seq: list[int], rng: random.Random) -> list[int]:
            out = seq[:]
            out[rng.randrange(len(out))] = rng.randrange(3)
            return out

        def mut_no_rng(seq: list[int]) -> list[int]:
            out = seq[:]
            for i in range(len(out)):
                if out[i] != target[i]:
                    out[i] = target[i]
                    break
            return out

        seq1, sc1 = adv.rhea_search(
            [0, 0, 0, 0],
            eval_fn,
            mut_with_rng,
            deadline=time.perf_counter() + 0.08,
            pop_size=1,
            seed=42,
        )
        self.assertEqual(sc1, 4.0)
        self.assertEqual(seq1, target)

        seq2, sc2 = adv.rhea_search(
            [0, 0, 0, 0],
            eval_fn,
            mut_no_rng,
            deadline=time.perf_counter() + 0.05,
            pop_size=4,
            shift_prev=[9, 2, 1, 0],
            seed=7,
        )
        self.assertEqual(sc2, 4.0)
        self.assertEqual(seq2, target)

        # Expired deadline: still evaluates shift_prev warm start and returns immediately.
        seq_exp, sc_exp = adv.rhea_search(
            [0, 0, 0, 0],
            eval_fn,
            mut_with_rng,
            deadline=_FakeExpiredDeadline(),
            pop_size=4,
            shift_prev=[9, 2, 1, 0],
            seed=1,
        )
        self.assertEqual(seq_exp, [2, 1, 0, 0])
        self.assertEqual(sc_exp, 3.0)

    def test_mcts_uct_modes_and_edge_cases(self) -> None:
        # Empty root actions edge case
        act_empty, vis_empty = adv.mcts_uct(
            0,
            lambda _s: [],
            lambda s, _a: (s, 0.0, True),
            lambda _s: 0.0,
            deadline=time.perf_counter() + 0.02,
        )
        self.assertIsNone(act_empty)
        self.assertEqual(vis_empty, {})

        # Expired deadline returns first legal action with 0 visits
        act_exp, vis_exp = adv.mcts_uct(
            0,
            lambda _s: ["A", "B"],
            lambda s, _a: (s + 1, 0.0, True),
            lambda _s: 0.5,
            deadline=_FakeExpiredDeadline(),
        )
        self.assertEqual(act_exp, "A")
        self.assertEqual(vis_exp, {"A": 0, "B": 0})

        # 2-player minimax tree: root(0) -> [0, 1]; opp(1) minimizes
        def actions(st: tuple[int, int]) -> list[int]:
            return [] if st[0] >= 2 else [0, 1]

        def step(st: tuple[int, int], a: int) -> tuple[tuple[int, int], float, bool]:
            nxt = (st[0] + 1, st[1] * 2 + a)
            return nxt, 0.0, nxt[0] >= 2

        def rollout(st: tuple[int, int], rng: random.Random) -> float:
            d, code = st
            while d < 2:
                code = code * 2 + rng.randrange(2)
                d += 1
            # code 0,1 under act 0 -> [0.1, 0.2] (min=0.1);
            # code 2,3 under act 1 -> [0.9, 0.7] (min=0.7)
            return [0.1, 0.2, 0.9, 0.7][code]

        best, vis = adv.mcts_uct(
            (0, 0),
            actions,
            step,
            rollout,
            deadline=time.perf_counter() + 0.05,
            turn_fn=lambda st: st[0] & 1,
            seed=10,
        )
        self.assertEqual(best, 1)
        self.assertGreater(vis[1], vis[0])

        # Progressive widening with strong prior on action 7
        pw_best, _ = adv.mcts_uct(
            0,
            lambda s: list(range(8)) if s == 0 else [],
            lambda _s, a: (a + 1, 0.0, True),
            lambda s: 1.0 if s == 8 else 0.0,
            deadline=time.perf_counter() + 0.03,
            pw_c=1.0,
            pw_alpha=0.5,
            prior_fn=lambda _s, a: float(a),
            seed=3,
        )
        self.assertEqual(pw_best, 7)

    def test_regret_matching(self) -> None:
        # Edge cases: empty matrix and iterations <= 0
        self.assertEqual(adv.regret_matching([]), ([], []))
        self.assertEqual(adv.regret_matching([[]]), ([], []))
        p0, q0 = adv.regret_matching([[1.0, 2.0], [3.0, 4.0]], iterations=0)
        self.assertEqual(p0, [0.5, 0.5])
        self.assertEqual(q0, [0.5, 0.5])

        # Strictly dominated row 1 -> row 0 should receive ~1.0 probability
        dom = [[5.0, 4.0], [1.0, 0.0]]
        p_dom, q_dom = adv.regret_matching(dom, iterations=300)
        self.assertGreater(p_dom[0], 0.95)
        self.assertGreater(q_dom[1], 0.90)

        # RPS -> uniform (1/3, 1/3, 1/3)
        rps = [[0.0, -1.0, 1.0], [1.0, 0.0, -1.0], [-1.0, 1.0, 0.0]]
        p_rps, q_rps = adv.regret_matching(rps, iterations=600)
        for val in p_rps + q_rps:
            self.assertAlmostEqual(val, 1.0 / 3.0, delta=0.08)

    def test_duct_search(self) -> None:
        # Empty my_actions / empty opp_actions / expired deadline
        self.assertEqual(
            adv.duct_search(
                0,
                lambda _s: [],
                lambda _s: [0],
                lambda _s, _m, _o: (1, 0.5, True),
                lambda _s: 0.5,
                deadline=time.perf_counter() + 0.02,
            ),
            (None, {}),
        )
        self.assertEqual(
            adv.duct_search(
                0,
                lambda _s: ["X", "Y"],
                lambda _s: [],
                lambda _s, _m, _o: (1, 0.5, True),
                lambda _s: 0.5,
                deadline=time.perf_counter() + 0.02,
            ),
            ("X", {"X": 0, "Y": 0}),
        )
        self.assertEqual(
            adv.duct_search(
                0,
                lambda _s: ["X", "Y"],
                lambda _s: [0, 1],
                lambda _s, _m, _o: (1, 0.5, True),
                lambda _s: 0.5,
                deadline=_FakeExpiredDeadline(),
            ),
            ("X", {"X": 0, "Y": 0}),
        )

        # Dominant action 1 over 0 regardless of opponent action
        best, vis = adv.duct_search(
            0,
            lambda _s: [0, 1],
            lambda _s: [0, 1],
            lambda _s, m, o: (1, [[0.1, 0.2], [0.8, 0.9]][m][o], True),
            lambda _s: 0.0,
            deadline=time.perf_counter() + 0.04,
            seed=21,
        )
        self.assertEqual(best, 1)
        self.assertGreater(vis[1], vis[0])

    def test_late_acceptance_hill_climbing(self) -> None:
        # Expired deadline returns initial solution untouched
        sol_exp, sc_exp = adv.late_acceptance_hill_climbing(
            [1, 2],
            lambda s: float(sum(s)),
            lambda s: s,
            deadline=_FakeExpiredDeadline(),
        )
        self.assertEqual((sol_exp, sc_exp), ([1, 2], 3.0))

        # Maximize and minimize (with 1-arg mutate and history_len=1 edge case)
        sol_max, sc_max = adv.late_acceptance_hill_climbing(
            [0, 0, 0, 0],
            lambda s: float(sum(s)),
            lambda s, rng: [1 - v if i == rng.randrange(len(s)) else v for i, v in enumerate(s)],
            deadline=time.perf_counter() + 0.04,
            history_len=10,
            maximize=True,
            seed=5,
        )
        self.assertEqual((sol_max, sc_max), ([1, 1, 1, 1], 4.0))

        sol_min, sc_min = adv.late_acceptance_hill_climbing(
            [1, 1, 1],
            lambda s: float(sum(s)),
            lambda s: [0 if v == 1 and i == s.index(1) else v for i, v in enumerate(s)] if 1 in s else s,
            deadline=time.perf_counter() + 0.02,
            history_len=1,
            maximize=False,
        )
        self.assertEqual((sol_min, sc_min), ([0, 0, 0], 0.0))

    def test_tabu_search(self) -> None:
        # Empty neighbors & expired deadline
        self.assertEqual(
            adv.tabu_search(
                [1, 0],
                lambda s: float(sum(s)),
                lambda _s: [],
                deadline=time.perf_counter() + 0.02,
            ),
            ([1, 0], 1.0),
        )
        self.assertEqual(
            adv.tabu_search(
                [1, 0],
                lambda s: float(sum(s)),
                lambda s: [(0, [1, 1])],
                deadline=_FakeExpiredDeadline(),
            ),
            ([1, 0], 1.0),
        )

        # Minimization + aspiration criterion
        def neighbors(sol: list[int]) -> list[tuple[int, list[int]]]:
            res = []
            for i in range(len(sol)):
                nxt = sol[:]
                nxt[i] = 1 - nxt[i]
                res.append((i, nxt))
            return res

        best, sc = adv.tabu_search(
            [1, 1, 1, 1],
            lambda s: float(sum(s)),
            neighbors,
            deadline=time.perf_counter() + 0.03,
            tenure=3,
            maximize=False,
        )
        self.assertEqual((best, sc), ([0, 0, 0, 0], 0.0))

    def test_large_neighborhood_search(self) -> None:
        # Expired deadline
        self.assertEqual(
            adv.large_neighborhood_search(
                [0, 0],
                lambda s: float(sum(s)),
                lambda s: s,
                lambda s: [1, 1],
                deadline=_FakeExpiredDeadline(),
            ),
            ([0, 0], 0.0),
        )

        # Minimization with 1-arg and 2-arg functions + accept_worse_prob
        best, sc = adv.large_neighborhood_search(
            [5, 5, 5, 5],
            lambda s: float(sum(s)),
            lambda s, rng: (s[:], rng.randrange(len(s))),
            lambda partial: [0 if i == partial[1] else v for i, v in enumerate(partial[0])],
            deadline=time.perf_counter() + 0.04,
            maximize=False,
            accept_worse_prob=0.05,
            seed=9,
        )
        self.assertEqual((best, sc), ([0, 0, 0, 0], 0.0))

    def test_chokudai_search(self) -> None:
        # Invalid bounds & expired deadline
        self.assertEqual(
            adv.chokudai_search(0, lambda s: [(0, s + 1)], lambda s: float(s), 0, time.perf_counter() + 0.02),
            [],
        )
        self.assertEqual(
            adv.chokudai_search(0, lambda s: [(0, s + 1)], lambda s: float(s), 3, time.perf_counter() + 0.02, beam_width=0),
            [],
        )
        self.assertEqual(
            adv.chokudai_search(0, lambda s: [(0, s + 1)], lambda s: float(s), 3, _FakeExpiredDeadline()),
            [],
        )

        # Graph reaching target at depth 3 (max_depth=4 tests partial-depth best fallback if dead-end)
        tree = {
            0: [("A", 1), ("B", 2)],
            1: [("C", 3)],
            2: [("D", 4)],
            3: [],
            4: [],
        }
        scores = {0: 0.0, 1: 1.0, 2: 2.0, 3: 10.0, 4: 5.0}
        path = adv.chokudai_search(
            0,
            lambda st: tree[st],
            lambda st: scores[st],
            max_depth=4,
            deadline=time.perf_counter() + 0.03,
            beam_width=1,
            state_key=lambda st: st,
        )
        self.assertEqual(path, ["A", "C"])

    def test_spsa_optimize(self) -> None:
        # Edge cases: empty params & iterations <= 0
        self.assertEqual(adv.spsa_optimize([], lambda p: 1.0, 10), ([], 1.0))
        p_zero, sc_zero = adv.spsa_optimize([10.0], lambda p: -(p[0] ** 2), 0, bounds=[(-2.0, 2.0)])
        self.assertEqual((p_zero, sc_zero), ([2.0], -4.0))

        # Clamped maximization
        best_p, best_s = adv.spsa_optimize(
            [0.0, 0.0],
            lambda p: -((p[0] - 1.5) ** 2 + (p[1] + 2.5) ** 2),
            iterations=250,
            bounds=[(-2.0, 2.0), (-2.0, 2.0)],
            a=0.5,
            c=0.15,
            seed=17,
        )
        # Note p[1] optimum -2.5 is clamped to -2.0
        self.assertAlmostEqual(best_p[0], 1.5, delta=0.2)
        self.assertAlmostEqual(best_p[1], -2.0, delta=0.2)
        self.assertGreater(best_s, -0.3)


class TestTemplateSubprocessSmoke(unittest.TestCase):
    def test_bot_template_multi_turn_and_empty_stdin(self) -> None:
        bot_path = TEMPLATES_DIR / "bot_template.py"

        proc_empty = subprocess.run(
            [sys.executable, "-B", str(bot_path)],
            input="",
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc_empty.returncode, 0, msg=proc_empty.stderr)
        self.assertEqual(proc_empty.stdout.strip(), "")

        proc_turns = subprocess.run(
            [sys.executable, "-B", str(bot_path)],
            input="turn1\nturn2\nturn3\n",
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc_turns.returncode, 0, msg=proc_turns.stderr)
        self.assertEqual(proc_turns.stdout.splitlines(), ["WAIT", "WAIT", "WAIT"])

    def test_opt_template_one_shot_and_bench_score(self) -> None:
        opt_path = TEMPLATES_DIR / "opt_template.py"

        proc_empty = subprocess.run(
            [sys.executable, "-B", str(opt_path)],
            input="",
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc_empty.returncode, 0, msg=proc_empty.stderr)
        self.assertEqual(proc_empty.stdout.splitlines(), ["WAIT"])

        env = os.environ.copy()
        env["CG_LOCAL_BENCH"] = "1"
        proc_bench = subprocess.run(
            [sys.executable, "-B", str(opt_path)],
            input="5 5\n1 2 3\n",
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
        )
        self.assertEqual(proc_bench.returncode, 0, msg=proc_bench.stderr)
        self.assertEqual(proc_bench.stdout.splitlines(), ["WAIT"])
        self.assertIn("BENCH_SCORE:", proc_bench.stderr)

    def test_opt_template_multi_turn_mode(self) -> None:
        # Exercise multi_turn mode cleanly via module import
        runner_code = (
            "import sys; sys.path.insert(0, %r); "
            "import opt_template; opt_template.MODE = 'multi_turn'; "
            "opt_template.main()"
        ) % str(TEMPLATES_DIR)

        proc_empty = subprocess.run(
            [sys.executable, "-B", "-c", runner_code],
            input="",
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc_empty.returncode, 0, msg=proc_empty.stderr)
        self.assertEqual(proc_empty.stdout.strip(), "")

        env = os.environ.copy()
        env["CG_LOCAL_BENCH"] = "1"
        proc_turns = subprocess.run(
            [sys.executable, "-B", "-c", runner_code],
            input="1\n2\n",
            capture_output=True,
            text=True,
            env=env,
            timeout=10,
        )
        self.assertEqual(proc_turns.returncode, 0, msg=proc_turns.stderr)
        self.assertEqual(proc_turns.stdout.splitlines(), ["WAIT", "WAIT"])
        self.assertIn("BENCH_SCORE:", proc_turns.stderr)


class TestOptBenchIntegration(unittest.TestCase):
    def _run_opt_bench(self, extra_args: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        bench_script = TOOLS_DIR / "opt_bench.py"
        return subprocess.run(
            [sys.executable, "-B", str(bench_script), *extra_args],
            capture_output=True,
            text=True,
            env=env,
            timeout=20,
        )

    def test_passing_save_json_and_baseline_diffs_max_and_min(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            cases_dir = tmp / "cases"
            cases_dir.mkdir()
            (cases_dir / "case_a.txt").write_text("10\n", encoding="utf-8")
            (cases_dir / "case_b.txt").write_text("20\n", encoding="utf-8")
            (cases_dir / "case_c.txt").write_text("30\n", encoding="utf-8")

            solver_v1 = tmp / "solver_v1.py"
            solver_v1.write_text(
                "import sys\n"
                "val = int(sys.stdin.read().strip())\n"
                "print('MOVE', val)\n"
                "print(f'BENCH_SCORE: {val}', file=sys.stderr)\n",
                encoding="utf-8",
            )

            solver_v2 = tmp / "solver_v2.py"
            solver_v2.write_text(
                "import sys\n"
                "val = int(sys.stdin.read().strip())\n"
                "if val == 10:\n"
                "    sc = 15\n"
                "elif val == 20:\n"
                "    sc = 20\n"
                "else:\n"
                "    sc = 25\n"
                "print('MOVE', val)\n"
                "print(f'BENCH_SCORE: {sc}', file=sys.stderr)\n",
                encoding="utf-8",
            )

            base_json = tmp / "base_max.json"
            p1 = self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(solver_v1),
                    "--cases", str(cases_dir),
                    "--objective", "maximize",
                    "--save-json", str(base_json),
                    "--verbose",
                ]
            )
            self.assertEqual(p1.returncode, 0, msg=p1.stdout + p1.stderr)
            self.assertTrue(base_json.is_file())
            data1 = json.loads(base_json.read_text(encoding="utf-8"))
            self.assertEqual(data1["objective"], "maximize")
            self.assertEqual(data1["passed_cases"], 3)
            self.assertEqual(data1["total_cases"], 3)
            self.assertAlmostEqual(data1["completion_rate"], 1.0)
            self.assertAlmostEqual(data1["total_score"], 60.0)

            diff_max_json = tmp / "diff_max.json"
            p2 = self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(solver_v2),
                    "--cases", str(cases_dir),
                    "--objective", "maximize",
                    "--baseline-json", str(base_json),
                    "--save-json", str(diff_max_json),
                ]
            )
            self.assertEqual(p2.returncode, 0, msg=p2.stdout + p2.stderr)
            data2 = json.loads(diff_max_json.read_text(encoding="utf-8"))
            self.assertEqual(data2["cases"]["case_a.txt"]["diff"], "IMPROVED")
            self.assertEqual(data2["cases"]["case_b.txt"]["diff"], "TIE")
            self.assertEqual(data2["cases"]["case_c.txt"]["diff"], "REGRESSED")

            # Objective mismatch against baseline -> exit 2
            p_mismatch = self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(solver_v2),
                    "--cases", str(cases_dir),
                    "--objective", "minimize",
                    "--baseline-json", str(base_json),
                ]
            )
            self.assertEqual(p_mismatch.returncode, 2)

            # Minimize baseline & reversed diff labels
            base_min_json = tmp / "base_min.json"
            p_min1 = self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(solver_v1),
                    "--cases", str(cases_dir),
                    "--objective", "minimize",
                    "--save-json", str(base_min_json),
                ]
            )
            self.assertEqual(p_min1.returncode, 0)

            diff_min_json = tmp / "diff_min.json"
            p_min2 = self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(solver_v2),
                    "--cases", str(cases_dir),
                    "--objective", "minimize",
                    "--baseline-json", str(base_min_json),
                    "--save-json", str(diff_min_json),
                ]
            )
            self.assertEqual(p_min2.returncode, 0)
            data_min2 = json.loads(diff_min_json.read_text(encoding="utf-8"))
            self.assertEqual(data_min2["cases"]["case_a.txt"]["diff"], "REGRESSED")
            self.assertEqual(data_min2["cases"]["case_b.txt"]["diff"], "TIE")
            self.assertEqual(data_min2["cases"]["case_c.txt"]["diff"], "IMPROVED")

    def test_failures_timeouts_missing_score_and_empty_cases(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            empty_dir = tmp / "empty_cases"
            empty_dir.mkdir()

            dummy_solver = tmp / "dummy.py"
            dummy_solver.write_text("print('123 456')\n", encoding="utf-8")

            # Empty cases directory / unmatched glob -> exit 2
            p_empty = self._run_opt_bench(
                ["--cmd", sys.executable, "-B", str(dummy_solver), "--cases", str(empty_dir)]
            )
            self.assertEqual(p_empty.returncode, 2)

            p_glob = self._run_opt_bench(
                ["--cmd", sys.executable, "-B", str(dummy_solver), "--cases", str(tmp / "*.nonexistent")]
            )
            self.assertEqual(p_glob.returncode, 2)

            case_file = tmp / "c1.txt"
            case_file.write_text("1\n", encoding="utf-8")

            # MISSING_SCORE fail-closed (stdout has numbers, stderr has no score line) -> exit 1
            p_missing = self._run_opt_bench(
                ["--cmd", sys.executable, "-B", str(dummy_solver), "--cases", str(case_file)]
            )
            self.assertEqual(p_missing.returncode, 1)
            self.assertIn("MISSING_SCORE", p_missing.stdout)

            # Opt-in --fallback-last-number -> exit 0 with score 456
            fallback_json = tmp / "fallback.json"
            p_fallback = self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(dummy_solver),
                    "--cases", str(case_file),
                    "--fallback-last-number",
                    "--save-json", str(fallback_json),
                ]
            )
            self.assertEqual(p_fallback.returncode, 0, msg=p_fallback.stdout + p_fallback.stderr)
            self.assertEqual(json.loads(fallback_json.read_text(encoding="utf-8"))["total_score"], 456.0)

            # Non-zero exit code -> CRASH & exit 1
            crash_solver = tmp / "crash.py"
            crash_solver.write_text("import sys\nsys.exit(3)\n", encoding="utf-8")
            p_crash = self._run_opt_bench(
                ["--cmd", sys.executable, "-B", str(crash_solver), "--cases", str(case_file)]
            )
            self.assertEqual(p_crash.returncode, 1)
            self.assertIn("CRASH", p_crash.stdout)

            # Timeout -> TIMEOUT & exit 1
            slow_solver = tmp / "slow.py"
            slow_solver.write_text("import time\ntime.sleep(0.6)\nprint('OK')\n", encoding="utf-8")
            p_to = self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(slow_solver),
                    "--cases", str(case_file),
                    "--timeout-ms", "80",
                ]
            )
            self.assertEqual(p_to.returncode, 1)
            self.assertIn("TIMEOUT", p_to.stdout)

            # BROKEN classification when baseline passed and current crashes
            base_ok = tmp / "base_ok.json"
            self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(dummy_solver),
                    "--cases", str(case_file),
                    "--fallback-last-number",
                    "--save-json", str(base_ok),
                ]
            )
            broken_json = tmp / "broken.json"
            p_broken = self._run_opt_bench(
                [
                    "--cmd", sys.executable, "-B", str(crash_solver),
                    "--cases", str(case_file),
                    "--baseline-json", str(base_ok),
                    "--save-json", str(broken_json),
                ]
            )
            self.assertEqual(p_broken.returncode, 1)
            self.assertEqual(json.loads(broken_json.read_text(encoding="utf-8"))["cases"]["c1.txt"]["diff"], "BROKEN")


if __name__ == "__main__":
    unittest.main()
