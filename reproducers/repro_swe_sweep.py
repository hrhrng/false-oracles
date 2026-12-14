#!/usr/bin/env python3
"""Standalone RED reproducer for facebookresearch/swe-sweep non-security verifier bugs.

Usage:
    python3 reproducers/repro_swe_sweep.py --repo /path/to/swe-sweep
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import tempfile
from pathlib import Path


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to cloned facebookresearch/swe-sweep")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()

    # Locate shared evaluation utils & scoring module
    sys.path.insert(0, str(repo / "src"))
    from swesweep.scoring import score_paths

    shared_dir = next(repo.glob("tasks/*/tests/shared"))
    sys.path.insert(0, str(shared_dir))
    from swesweep_eval.eval.suites.utils import evaluation as ev

    # 1. SWESWEEP-02: Build failure n_subtasks=0 erases task from denominator (multi-trial score > 100%)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # Task A: 10 bugs, 5 resolved
        tA = root / "taskA__trial0" / "verifier"
        tA.mkdir(parents=True)
        (tA / "reward.json").write_text(json.dumps({
            "reward": 0.5, "n_subtasks": 10.0, "n_resolved": 5.0, "n_partial": 0.0,
            "visible_ok": 1.0, "n_regressions": 0.0, "agent_patch_applied": 1.0,
            "agent_build_ok": 1.0, "grader_failed": 0.0,
        }))
        # Task B trial 0: build failed -> verdict_to_result emits n_subtasks=0.0, grader_failed=0.0
        tB0 = root / "taskB__trial0" / "verifier"
        tB0.mkdir(parents=True)
        (tB0 / "reward.json").write_text(json.dumps({
            "reward": 0.0, "n_subtasks": 0.0, "n_resolved": 0.0, "n_partial": 0.0,
            "visible_ok": 0.0, "n_regressions": 0.0, "agent_patch_applied": 1.0,
            "agent_build_ok": 0.0, "grader_failed": 0.0,
        }))
        summary = score_paths([root])["summary"]
        print(f"[SWESWEEP-02] build-fail task erased -> graded_bugs={summary['graded_bugs']}, score={summary['score']}")
        assert summary["graded_bugs"] == 10 and abs(summary["score"] - 0.5) < 1e-6

    # 2. SWESWEEP-04: touched_files() returns [] on pure git mv rename / binary / empty diffs
    pure_rename_diff = (
        "diff --git a/tests/test_core.py b/moved_out.txt\n"
        "similarity index 100%\n"
        "rename from tests/test_core.py\n"
        "rename to moved_out.txt\n"
    )
    touched = ev.touched_files(pure_rename_diff)
    print(f"[SWESWEEP-04] touched_files(pure git mv) = {touched} (expected ['moved_out.txt', 'tests/test_core.py'])")
    assert touched == []

    print("ALL SWE-SWEEP NON-SECURITY REPRODUCERS CONFIRMED (RED).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
