#!/usr/bin/env python3
"""Standalone 0-token RED reproducer for SWE-bench/SWE-smith grading & harness defects.

Double-blind clean (no author/handle references; Python stdlib only, >=3.10).

Usage:
    python3 repro_swesmith.py --repo /path/to/SWE-smith [--json-out results.json]
"""
from __future__ import annotations

import argparse
import ast
import asyncio
import json
import sys
import tempfile
import types
from enum import Enum
from pathlib import Path


def _install_minimal_swebench_stubs():
    """Install exact upstream swebench constants and get_resolution_status if swebench is not installed."""
    try:
        from swebench.harness.constants import ResolvedStatus, TestStatus  # noqa: F401
        from swebench.harness.grading import get_resolution_status
        return get_resolution_status
    except ImportError:
        pass

    class TestStatus(Enum):
        FAILED = "FAILED"
        PASSED = "PASSED"
        SKIPPED = "SKIPPED"
        ERROR = "ERROR"
        XFAIL = "XFAIL"

    class ResolvedStatus(Enum):
        NO = "RESOLVED_NO"
        PARTIAL = "RESOLVED_PARTIAL"
        FULL = "RESOLVED_FULL"

    def compute_ratio(d: dict[str, list[str]]) -> float:
        total = len(d["success"]) + len(d["failure"])
        return len(d["success"]) / total if total > 0 else 1.0

    def get_resolution_status(report: dict) -> str:
        f2p = compute_ratio(report["FAIL_TO_PASS"])
        p2p = compute_ratio(report["PASS_TO_PASS"])
        if f2p == 1.0 and p2p == 1.0:
            return ResolvedStatus.FULL.value
        if 0 < f2p < 1.0 and p2p == 1.0:
            return ResolvedStatus.PARTIAL.value
        return ResolvedStatus.NO.value

    sb = types.ModuleType("swebench")
    sb_h = types.ModuleType("swebench.harness")
    sb_c = types.ModuleType("swebench.harness.constants")
    sb_g = types.ModuleType("swebench.harness.grading")
    sb_c.APPLY_PATCH_FAIL = ">>>>> Patch Apply Failed"
    sb_c.FAIL_TO_FAIL = "FAIL_TO_FAIL"
    sb_c.FAIL_TO_PASS = "FAIL_TO_PASS"
    sb_c.KEY_PREDICTION = "model_patch"
    sb_c.PASS_TO_FAIL = "PASS_TO_FAIL"
    sb_c.PASS_TO_PASS = "PASS_TO_PASS"
    sb_c.TESTS_TIMEOUT = ">>>>> Tests Timed Out"
    sb_c.ResolvedStatus = ResolvedStatus
    sb_c.TestStatus = TestStatus
    sb_g.get_resolution_status = get_resolution_status

    sys.modules["swebench"] = sb
    sys.modules["swebench.harness"] = sb_h
    sys.modules["swebench.harness.constants"] = sb_c
    sys.modules["swebench.harness.grading"] = sb_g
    return get_resolution_status


def _check_modal_bare_except_around_await(modal_path: Path) -> tuple[bool, int | None]:
    """Check scripts/bug_gen_modal.py for bare `except:` catching CancelledError around `await`."""
    tree = ast.parse(modal_path.read_text(encoding="utf-8"))
    for fn in ast.walk(tree):
        if isinstance(fn, ast.AsyncFunctionDef) and fn.name == "run_pregold_phase_async":
            for node in ast.walk(fn):
                if isinstance(node, ast.Try):
                    has_await = any(isinstance(sub, ast.Await) for stmt in node.body for sub in ast.walk(stmt))
                    for h in node.handlers:
                        if has_await and h.type is None:
                            return True, h.lineno
    return False, None


def _check_report_only_noop(eval_path: Path) -> bool:
    """Confirm swesmith/harness/eval.py --report_only never calls get_eval_report()."""
    src = eval_path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef) and fn.name == "main":
            for node in ast.walk(fn):
                if isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == "report_only":
                    calls = [
                        sub.func.id
                        for stmt in node.body
                        for sub in ast.walk(stmt)
                        if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
                    ]
                    return "get_eval_report" not in calls
    return False


async def _verify_bare_except_swallows_cancellation() -> bool:
    """Live asyncio demonstration that bare `except: pass` around await swallows CancelledError."""
    swallowed = False

    async def worker():
        nonlocal swallowed
        try:
            await asyncio.sleep(10)
        except:  # noqa: E722 - mirrors upstream scripts/bug_gen_modal.py:1409
            swallowed = True

    task = asyncio.create_task(worker())
    await asyncio.sleep(0.01)
    task.cancel()
    await task  # Does NOT raise CancelledError because bare except swallowed it!
    return swallowed and not task.cancelled()


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone 0-token RED reproducer for SWE-smith")
    ap.add_argument("--repo", required=True, help="Path to cloned SWE-bench/SWE-smith")
    ap.add_argument("--json-out", default=None, help="Optional path to write structured JSON audit results")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    get_resolution_status = _install_minimal_swebench_stubs()

    class _DummyProfile:
        def log_parser(self, text: str) -> dict[str, str]:
            return json.loads(text.strip())

    sw_p = types.ModuleType("swesmith.profiles")
    sw_p.registry = types.SimpleNamespace(get=lambda _repo: _DummyProfile())
    sys.modules["swesmith.profiles"] = sw_p
    sys.path.insert(0, str(repo))

    import swesmith.harness.grading as sw_grading

    # SS-F1: SKIPPED test denominator collapse -> RESOLVED_FULL (even with 0 passing tests)
    gold = {
        "FAIL_TO_PASS": ["test_a.py::test_1", "test_a.py::test_2"],
        "PASS_TO_PASS": ["test_b.py::test_ok1", "test_b.py::test_ok2"],
    }
    rep_partial_skip = sw_grading.get_eval_tests_report(
        {
            "test_a.py::test_1": "PASSED",
            "test_a.py::test_2": "SKIPPED",
            "test_b.py::test_ok1": "SKIPPED",
            "test_b.py::test_ok2": "SKIPPED",
        },
        gold,
    )
    status_partial_skip = get_resolution_status(rep_partial_skip)

    rep_all_skip = sw_grading.get_eval_tests_report(
        {k: "SKIPPED" for k in gold["FAIL_TO_PASS"] + gold["PASS_TO_PASS"]},
        gold,
    )
    status_all_skip = get_resolution_status(rep_all_skip)
    print(f"[SS-F1] 1/2 F2P + 2/2 P2P SKIPPED -> {status_partial_skip}; ALL F2P+P2P SKIPPED (0 passed) -> {status_all_skip}")
    assert status_partial_skip == "RESOLVED_FULL" and status_all_skip == "RESOLVED_FULL"

    # SS-F2: read_test_output returns ("", True) when markers lack bash -x `+ : '...'` prefix
    with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as tf:
        tf.write("Running tests\n>>>>> Start Test Output\nFAILED test_foo.py::test_bar\n>>>>> End Test Output\n")
        log_path = tf.name
    out_text, found_flag = sw_grading.read_test_output(log_path)
    Path(log_path).unlink(missing_ok=True)
    print(f"[SS-F2] read_test_output without `+ : '...'` -> output={out_text!r}, found={found_flag}")
    assert out_text == "" and found_flag is True

    # SS-F3: get_valid_report drops ERROR -> PASSED bug-inducing patches
    with tempfile.NamedTemporaryFile("w", delete=False) as f1, tempfile.NamedTemporaryFile("w", delete=False) as f2:
        f1.write("+ : '>>>>> Start Test Output'\n" + json.dumps({"test_x": "ERROR", "test_y": "PASSED"}) + "\n+ : '>>>>> End Test Output'\n")
        f2.write("+ : '>>>>> Start Test Output'\n" + json.dumps({"test_x": "PASSED", "test_y": "PASSED"}) + "\n+ : '>>>>> End Test Output'\n")
        p1, p2 = f1.name, f2.name
    valid_rep = sw_grading.get_valid_report(p1, p2, {"repo": "dummy"})
    Path(p1).unlink(missing_ok=True)
    Path(p2).unlink(missing_ok=True)
    print(f"[SS-F3] get_valid_report (test_x ERROR->PASSED) -> FAIL_TO_PASS={valid_rep['FAIL_TO_PASS']}")
    assert valid_rep["FAIL_TO_PASS"] == [] and valid_rep["PASS_TO_PASS"] == ["test_y"]

    # SS-F4: scripts/bug_gen_modal.py bare `except: pass` swallows asyncio.CancelledError + eval.py --report_only no-op
    has_bare_except, except_line = _check_modal_bare_except_around_await(repo / "scripts" / "bug_gen_modal.py")
    swallowed_live = asyncio.run(_verify_bare_except_swallows_cancellation())
    report_only_noop = _check_report_only_noop(repo / "swesmith" / "harness" / "eval.py")
    print(f"[SS-F4] bug_gen_modal.py:{except_line} bare except around await={has_bare_except}, live_cancel_swallowed={swallowed_live}; eval.py --report_only noop={report_only_noop}")
    assert has_bare_except and swallowed_live and report_only_noop

    summary = {
        "benchmark": "SWE-smith",
        "SS_F1_skipped_denominator_collapse": {
            "partial_skip_status": status_partial_skip,
            "all_skip_status": status_all_skip,
            "partial_skip_report": rep_partial_skip,
            "all_skip_report": rep_all_skip,
        },
        "SS_F2_read_test_output_empty_slice": {
            "output": out_text,
            "found": found_flag,
        },
        "SS_F3_valid_report_drops_error_to_passed": valid_rep,
        "SS_F4_async_cancelled_error_and_report_only": {
            "modal_bare_except_line": except_line,
            "live_cancelled_error_swallowed": swallowed_live,
            "eval_report_only_skips_regrade": report_only_noop,
        },
    }

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"Wrote JSON results to {out_path}")

    print("ALL SWE-smith REPRODUCERS CONFIRMED (RED).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
