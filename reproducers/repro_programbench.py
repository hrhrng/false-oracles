#!/usr/bin/env python3
"""Standalone RED reproducer for facebookresearch/ProgramBench non-security bugs.

Usage:
    python3 reproducers/repro_programbench.py --repo /path/to/ProgramBench
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to cloned facebookresearch/ProgramBench")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    sys.path.insert(0, str(repo / "src"))

    # 1. PB-F5: Inspect eval.py:428 mkstemp()[1] unclosed FD leak pattern & confirm 1:1 FD growth
    eval_src = (repo / "src" / "programbench" / "eval" / "eval.py").read_text()
    assert "tempfile.mkstemp(" in eval_src and ")[1])" in eval_src
    before_fds = len(os.listdir("/dev/fd"))
    paths = []
    for _ in range(25):
        p = Path(tempfile.mkstemp(suffix=".xml")[1])
        paths.append(p)
        p.unlink(missing_ok=True)
    after_fds = len(os.listdir("/dev/fd"))
    print(f"[PB-F5] mkstemp()[1] FD leak over 25 calls: {before_fds} -> {after_fds} (+{after_fds - before_fds} leaked)")
    assert after_fds - before_fds >= 25

    # 2. PB-F2: Missing-test denominator collapse in test_results_map() / score_instance()
    from programbench.eval.eval import EvaluationResult, TestResult
    from programbench.submission import score_instance, test_results_map
    from programbench.utils.load_data import (
        get_active_branches,
        get_expected_tests,
        load_all_instances,
    )

    instances = load_all_instances()
    target = next(i for i in instances if i["instance_id"] == "abishekvashok__cmatrix.5c082c6")
    active = set(get_active_branches(target))
    expected = sorted(t for t in get_expected_tests(target) if t.split("/", 1)[0] in active)
    first_branch, first_test = expected[0].split("/", 1)
    partial_eval = EvaluationResult(
        test_branches=[first_branch],
        test_results=[TestResult(name=first_test, branch=first_branch, status="passed", extra={})],
        error_code="compile_failed",
    )
    with tempfile.TemporaryDirectory() as tmp:
        eval_json = Path(tmp) / f"{target['instance_id']}.eval.json"
        eval_json.write_text(partial_eval.model_dump_json())
        tmap = test_results_map(eval_json, target)
        score = score_instance(eval_json, target)
    print(f"[PB-F2] 1/{len(expected)} test + error_code='compile_failed' -> len(tmap)={len(tmap)}, score={score}")
    assert len(expected) > 100 and len(tmap) == 1 and score == 1.0

    print("ALL ProgramBench NON-SECURITY REPRODUCERS CONFIRMED (RED).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
