#!/usr/bin/env python3
"""Offline, portable C++17 compiler discovery, template extraction/smoke tests,
and full unit verification of cpp_advanced_algorithms.hpp.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = REPO_ROOT / "knowledge_base" / "templates"


@dataclass(frozen=True)
class CompilerConfig:
    kind: str  # "msvc", "g++", or "clang++"
    exe: str
    env: dict[str, str]


_CACHED_COMPILER: CompilerConfig | None = None
_COMPILER_PROBED = False


def _probe_vswhere() -> str | None:
    candidates: list[Path] = []
    pf86 = os.environ.get("ProgramFiles(x86)")
    pf = os.environ.get("ProgramFiles")
    for base in (pf86, pf):
        if base:
            candidates.append(Path(base) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe")
    for cand in candidates:
        if cand.is_file():
            proc = subprocess.run(
                [
                    str(cand),
                    "-latest",
                    "-products",
                    "*",
                    "-requires",
                    "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                    "-property",
                    "installationPath",
                ],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if proc.returncode == 0:
                install_dir = proc.stdout.strip().splitlines()
                if install_dir:
                    vcvars = Path(install_dir[0]) / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
                    if vcvars.is_file():
                        return str(vcvars)
    return None


def _load_vcvars_env(vcvars_path: str) -> dict[str, str] | None:
    cmd = f'call "{vcvars_path}" >nul 2>&1 && set'
    proc = subprocess.run(
        ["cmd.exe", "/d", "/s", "/c", cmd],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        return None
    env: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            if k:
                env[k] = v
    return env


def discover_cpp17_compiler() -> CompilerConfig | None:
    global _CACHED_COMPILER, _COMPILER_PROBED
    if _COMPILER_PROBED:
        return _CACHED_COMPILER
    _COMPILER_PROBED = True

    base_env = os.environ.copy()
    for tool in ("g++", "clang++", "cl"):
        found = shutil.which(tool)
        if found:
            kind = "msvc" if tool == "cl" else tool
            _CACHED_COMPILER = CompilerConfig(kind=kind, exe=found, env=base_env)
            return _CACHED_COMPILER

    if os.name == "nt":
        vcvars_candidates: list[str] = []
        vswhere_vcvars = _probe_vswhere()
        if vswhere_vcvars:
            vcvars_candidates.append(vswhere_vcvars)
        for year_or_ver in ("18", "2022", "2019"):
            for edition in ("BuildTools", "Community", "Professional", "Enterprise"):
                for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
                    if base:
                        p = (
                            Path(base)
                            / "Microsoft Visual Studio"
                            / year_or_ver
                            / edition
                            / "VC"
                            / "Auxiliary"
                            / "Build"
                            / "vcvars64.bat"
                        )
                        if p.is_file() and str(p) not in vcvars_candidates:
                            vcvars_candidates.append(str(p))

        for vcvars in vcvars_candidates:
            vc_env = _load_vcvars_env(vcvars)
            if vc_env:
                cl_exe = shutil.which("cl", path=vc_env.get("PATH", ""))
                if cl_exe:
                    _CACHED_COMPILER = CompilerConfig(kind="msvc", exe=cl_exe, env=vc_env)
                    return _CACHED_COMPILER

    return None


def compile_cpp17(
    compiler: CompilerConfig,
    src_path: Path,
    out_exe: Path,
    include_dirs: list[Path] | None = None,
    defines: list[str] | None = None,
) -> None:
    includes = include_dirs or []
    defs = defines or []

    if compiler.kind == "msvc":
        obj_path = out_exe.with_suffix(".obj")
        cmd = [
            compiler.exe,
            "/nologo",
            "/std:c++17",
            "/EHsc",
            "/O2",
            "/W4",
            "/WX",
            *[f"/I{d}" for d in includes],
            *[f"/D{d}" for d in defs],
            str(src_path),
            f"/Fo:{obj_path}",
            f"/Fe:{out_exe}",
        ]
    else:
        cmd = [
            compiler.exe,
            "-std=c++17",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            *[f"-I{d}" for d in includes],
            *[f"-D{d}" for d in defs],
            str(src_path),
            "-o",
            str(out_exe),
        ]

    proc = subprocess.run(
        cmd,
        cwd=str(out_exe.parent),
        env=compiler.env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"C++17 compilation failed ({compiler.kind}):\n"
            f"CMD: {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )


def extract_cpp_block(md_path: Path) -> str:
    text = md_path.read_text(encoding="utf-8")
    m = re.search(r"```cpp\s*\n(.*?)\n```", text, flags=re.DOTALL)
    if not m:
        raise AssertionError(f"No ```cpp code block found in {md_path}")
    return m.group(1) + "\n"


CPP_ADVANCED_TEST_DRIVER = r"""
#include "cpp_advanced_algorithms.hpp"

#include <cassert>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

int main() {
    // 1. XorShift64
    cg::XorShift64 rng1(12345ULL);
    cg::XorShift64 rng2(12345ULL);
    for (int i = 0; i < 20; ++i) {
        const uint64_t a = rng1.next_u64();
        const uint64_t b = rng2.next_u64();
        assert(a == b);
        const double d = rng1.next_double();
        assert(d >= 0.0 && d < 1.0);
        const uint64_t r = rng1.next_int(7);
        assert(r < 7);
    }

    // 2. Bitboard helpers: popcount64, ctz64, pop_lsb
    assert(cg::popcount64(0ULL) == 0);
    assert(cg::popcount64(0xFFFFFFFFFFFFFFFFULL) == 64);
    assert(cg::popcount64((1ULL << 0) | (1ULL << 35) | (1ULL << 63)) == 3);
    assert(cg::ctz64(0ULL) == 64);
    assert(cg::ctz64(1ULL) == 0);
    assert(cg::ctz64(1ULL << 41) == 41);
    assert(cg::ctz64(1ULL << 63) == 63);

    uint64_t mask = (1ULL << 3) | (1ULL << 19) | (1ULL << 62);
    assert(cg::pop_lsb(mask) == 3);
    assert(cg::pop_lsb(mask) == 19);
    assert(cg::pop_lsb(mask) == 62);
    assert(mask == 0ULL);
    assert(cg::pop_lsb(mask) == -1);

    // 3. DeadlineGuard
    cg::DeadlineGuard expired_guard(0);
    assert(expired_guard.expired());
    assert(expired_guard.check(0, 63));
    assert(!expired_guard.check(1, 63));
    assert(expired_guard.elapsed_ms() >= 0.0);

    cg::DeadlineGuard active_guard(200);
    assert(!active_guard.expired());

    // 4. Zobrist64 + TranspositionTable + alpha_beta_id
    cg::Zobrist64 z1(16, 4, 20261203ULL);
    cg::Zobrist64 z2(16, 4, 20261203ULL);
    uint64_t h1 = z1.hash_state({{0, 1}, {5, 2}, {12, 0}}, 1);
    uint64_t h2 = z2.hash_state({{12, 0}, {0, 1}, {5, 2}}, 1);
    assert(h1 == h2 && h1 != 0ULL);
    uint64_t h3 = z1.toggle_side(z1.toggle(h1, 5, 2));
    assert(h3 == z1.hash_state({{0, 1}, {12, 0}}, 0));

    cg::TranspositionTable tt(64);
    tt.store(h1, 77, 4, cg::TTFlag::EXACT, 2);
    cg::TTEntry probed{};
    assert(tt.probe(h1, probed));
    assert(probed.score == 77 && probed.depth == 4 && probed.flag == cg::TTFlag::EXACT && probed.best_move == 2);

    auto ab_res = cg::alpha_beta_id(
        5,
        active_guard,
        [](int depth, const cg::DeadlineGuard& g, bool& ok) -> std::pair<int, int32_t> {
            if (g.expired()) {
                ok = false;
                return {0, 0};
            }
            if (depth >= 4) {
                ok = false;
                return {0, 0};
            }
            ok = true;
            return {depth + 10, depth * 100};
        });
    assert(ab_res.completed_depth == 3);
    assert(ab_res.best_move == 13);
    assert(ab_res.score == 300);

    // 5. rhea_search (pop_size=1, pop_size=4, expired guard)
    const std::vector<int> rhea_target = {1, 2, 0, 2, 1};
    auto rhea_eval = [&](const std::vector<int>& seq) -> double {
        double s = 0.0;
        for (size_t i = 0; i < seq.size(); ++i) {
            if (seq[i] == rhea_target[i]) {
                s += 1.0;
            }
        }
        return s;
    };
    auto rhea_mut = [](const std::vector<int>& seq, cg::XorShift64& r) {
        std::vector<int> out = seq;
        const size_t idx = static_cast<size_t>(r.next_int(out.size()));
        out[idx] = static_cast<int>(r.next_int(3));
        return out;
    };

    auto rhea1 = cg::rhea_search(
        std::vector<int>{0, 0, 0, 0, 0},
        rhea_eval,
        rhea_mut,
        cg::DeadlineGuard(80),
        1,
        42ULL);
    assert(rhea1.score == 5.0 && rhea1.actions == rhea_target);

    auto rhea4 = cg::rhea_search(
        std::vector<int>{0, 0, 0, 0, 0},
        rhea_eval,
        rhea_mut,
        cg::DeadlineGuard(80),
        4,
        7ULL);
    assert(rhea4.score == 5.0 && rhea4.actions == rhea_target);

    auto rhea_exp = cg::rhea_search(
        std::vector<int>{1, 0, 0, 0, 0},
        rhea_eval,
        rhea_mut,
        expired_guard,
        1,
        1ULL);
    assert(rhea_exp.score == 1.0);

    // 6. mcts_uct (1-player + Progressive Widening + expired guard)
    auto mcts_res = cg::mcts_uct(
        0,
        [](int s) -> std::vector<int> {
            if (s != 0) {
                return {};
            }
            return {0, 1, 2, 3, 4, 5, 6, 7};
        },
        [](int, int a) -> std::tuple<int, double, bool> {
            return {a + 1, 0.0, true};
        },
        [](int s) -> double {
            return (s == 8) ? 1.0 : 0.1 * static_cast<double>(s);
        },
        cg::DeadlineGuard(50),
        1.414,
        1.0,
        0.5,
        [](int, int a) -> double { return static_cast<double>(a); },
        99ULL);
    assert(mcts_res.best_action == 7);

    auto mcts_exp = cg::mcts_uct(
        0,
        [](int) -> std::vector<int> { return {3, 4}; },
        [](int, int a) -> std::tuple<int, double, bool> { return {a, 0.0, true}; },
        [](int) -> double { return 0.0; },
        expired_guard);
    assert(mcts_exp.best_action == 3 && mcts_exp.visits.size() == 2 && mcts_exp.visits[0].second == 0);

    // 7. duct_search (simultaneous dominant action 0)
    const double payoff_01[2][2] = {{0.8, 0.9}, {0.2, 0.3}};
    auto duct_res = cg::duct_search(
        0,
        [](int) -> std::vector<int> { return {0, 1}; },
        [](int) -> std::vector<int> { return {0, 1}; },
        [&](int, int m, int o) -> std::tuple<int, double, bool> {
            return {1, payoff_01[m][o], true};
        },
        [](int) -> double { return 0.0; },
        cg::DeadlineGuard(50),
        1.414,
        11ULL);
    assert(duct_res.best_action == 0);
    assert(duct_res.visits[0].second > duct_res.visits[1].second);

    // 8. regret_matching (Rock-Paper-Scissors)
    const std::vector<std::vector<double>> rps = {
        {0.0, -1.0, 1.0},
        {1.0, 0.0, -1.0},
        {-1.0, 1.0, 0.0},
    };
    auto rm_res = cg::regret_matching(rps, 600);
    for (double p : rm_res.first) {
        assert(std::abs(p - (1.0 / 3.0)) < 0.08);
    }
    for (double q : rm_res.second) {
        assert(std::abs(q - (1.0 / 3.0)) < 0.08);
    }
    auto rm_empty = cg::regret_matching({}, 10);
    assert(rm_empty.first.empty() && rm_empty.second.empty());

    // 9. late_acceptance_hill_climbing (minimize & maximize)
    auto lahc_min = cg::late_acceptance_hill_climbing(
        std::vector<int>{0, 0, 0, 0, 0, 0},
        [](const std::vector<int>& s) -> double {
            double err = 0.0;
            for (int v : s) {
                err += static_cast<double>((v - 1) * (v - 1));
            }
            return err;
        },
        [](const std::vector<int>& s, cg::XorShift64& r) {
            std::vector<int> out = s;
            const size_t idx = static_cast<size_t>(r.next_int(out.size()));
            out[idx] = 1 - out[idx];
            return out;
        },
        cg::DeadlineGuard(50),
        15,
        false,
        5ULL);
    assert(lahc_min.score == 0.0);
    assert(lahc_min.best == (std::vector<int>{1, 1, 1, 1, 1, 1}));

    // 10. tabu_search
    auto tabu_res = cg::tabu_search(
        std::vector<int>{0, 0, 0, 0, 0},
        [](const std::vector<int>& s) -> double {
            double sum = 0.0;
            for (int v : s) sum += v;
            return sum;
        },
        [](const std::vector<int>& s) {
            std::vector<std::pair<int, std::vector<int>>> nbs;
            nbs.reserve(s.size());
            for (size_t i = 0; i < s.size(); ++i) {
                std::vector<int> nxt = s;
                nxt[i] = 1 - nxt[i];
                nbs.emplace_back(static_cast<int>(i), std::move(nxt));
            }
            return nbs;
        },
        cg::DeadlineGuard(50),
        3,
        true);
    assert(tabu_res.score == 5.0);
    assert(tabu_res.best == (std::vector<int>{1, 1, 1, 1, 1}));

    // 11. large_neighborhood_search
    auto lns_res = cg::large_neighborhood_search(
        std::vector<int>{0, 0, 0, 0, 0, 0},
        [](const std::vector<int>& s) -> double {
            double sum = 0.0;
            for (int v : s) sum += v;
            return sum;
        },
        [](const std::vector<int>& s, cg::XorShift64& r) {
            const size_t i1 = static_cast<size_t>(r.next_int(s.size()));
            const size_t i2 = static_cast<size_t>(r.next_int(s.size()));
            return std::make_tuple(s, i1, i2);
        },
        [](std::tuple<std::vector<int>, size_t, size_t> partial) {
            std::vector<int> out = std::move(std::get<0>(partial));
            out[std::get<1>(partial)] = 1;
            out[std::get<2>(partial)] = 1;
            return out;
        },
        cg::DeadlineGuard(50),
        true,
        0.0,
        19ULL);
    assert(lns_res.score == 6.0);
    assert(lns_res.best == (std::vector<int>{1, 1, 1, 1, 1, 1}));

    // 12. chokudai_search (grid path to (3, 2))
    using Pos = std::pair<int, int>;
    auto chok_path = cg::chokudai_search(
        Pos{0, 0},
        [](const Pos& p) {
            return std::vector<std::pair<char, Pos>>{
                {'R', {p.first + 1, p.second}},
                {'U', {p.first, p.second + 1}},
                {'L', {p.first - 1, p.second}},
                {'D', {p.first, p.second - 1}},
            };
        },
        [](const Pos& p) -> double {
            return -static_cast<double>(std::abs(3 - p.first) + std::abs(2 - p.second));
        },
        5,
        cg::DeadlineGuard(60),
        2);
    assert(chok_path.size() == 5);
    int fx = 0, fy = 0;
    for (char c : chok_path) {
        if (c == 'R') ++fx;
        else if (c == 'L') --fx;
        else if (c == 'U') ++fy;
        else if (c == 'D') --fy;
    }
    assert(fx == 3 && fy == 2);

    std::cout << "cpp_advanced_algorithms_test_ok\n";
    return 0;
}
"""


class TestCppTemplatesAndHeader(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.compiler = discover_cpp17_compiler()
        if cls.compiler is None:
            raise unittest.SkipTest("No C++17 compiler (g++, clang++, or MSVC cl) discovered")

    def _exe_name(self, tmp: Path, stem: str) -> Path:
        suffix = ".exe" if os.name == "nt" else ""
        return tmp / f"{stem}{suffix}"

    def test_cpp_bot_template_compile_and_smoke(self) -> None:
        code = extract_cpp_block(TEMPLATES_DIR / "cpp_bot_template.md")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "bot.cpp"
            exe = self._exe_name(tmp, "bot")
            src.write_text(code, encoding="utf-8")
            compile_cpp17(self.compiler, src, exe)

            p_empty = subprocess.run([str(exe)], input="", capture_output=True, text=True, timeout=10)
            self.assertEqual(p_empty.returncode, 0, msg=p_empty.stderr)
            self.assertEqual(p_empty.stdout.strip(), "")

            p_turns = subprocess.run(
                [str(exe)],
                input="t1\nt2\n",
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(p_turns.returncode, 0, msg=p_turns.stderr)
            self.assertEqual(p_turns.stdout.splitlines(), ["WAIT", "WAIT"])

    def test_cpp_opt_template_compile_and_smoke(self) -> None:
        code = extract_cpp_block(TEMPLATES_DIR / "cpp_opt_template.md")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "opt.cpp"
            exe = self._exe_name(tmp, "opt")
            src.write_text(code, encoding="utf-8")
            compile_cpp17(self.compiler, src, exe, defines=["NDEBUG", "LOCAL_BENCH"])

            p_empty = subprocess.run([str(exe)], input="", capture_output=True, text=True, timeout=10)
            self.assertEqual(p_empty.returncode, 0, msg=p_empty.stderr)
            self.assertEqual(p_empty.stdout.splitlines(), ["WAIT"])
            self.assertIn("BENCH_SCORE:", p_empty.stderr)

            p_case = subprocess.run([str(exe)], input="5 5\n1 2\n", capture_output=True, text=True, timeout=10)
            self.assertEqual(p_case.returncode, 0, msg=p_case.stderr)
            self.assertEqual(p_case.stdout.splitlines(), ["WAIT"])
            self.assertIn("BENCH_SCORE:", p_case.stderr)

            # Also verify MULTI_TURN = true compiles cleanly with zero warnings and runs
            src_mt = tmp / "opt_mt.cpp"
            exe_mt = self._exe_name(tmp, "opt_mt")
            src_mt.write_text(
                code.replace("constexpr bool MULTI_TURN = false;", "constexpr bool MULTI_TURN = true;"),
                encoding="utf-8",
            )
            compile_cpp17(self.compiler, src_mt, exe_mt, defines=["NDEBUG", "LOCAL_BENCH"])
            p_mt = subprocess.run([str(exe_mt)], input="hdr\nt1\nt2\n", capture_output=True, text=True, timeout=10)
            self.assertEqual(p_mt.returncode, 0, msg=p_mt.stderr)
            self.assertEqual(p_mt.stdout.splitlines(), ["WAIT", "WAIT"])
            self.assertIn("BENCH_SCORE:", p_mt.stderr)

    def test_cpp_advanced_algorithms_hpp(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = tmp / "test_adv.cpp"
            exe = self._exe_name(tmp, "test_adv")
            src.write_text(CPP_ADVANCED_TEST_DRIVER, encoding="utf-8")
            compile_cpp17(self.compiler, src, exe, include_dirs=[TEMPLATES_DIR])

            proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=20)
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            self.assertIn("cpp_advanced_algorithms_test_ok", proc.stdout)


if __name__ == "__main__":
    unittest.main()
