#!/usr/bin/env python3
"""Standalone RED reproducer for aisa-group/PostTrainBench non-security bugs.

Usage:
    python3 reproducers/repro_posttrainbench.py --repo /path/to/PostTrainBench
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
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
    ap.add_argument("--repo", required=True, help="Path to cloned aisa-group/PostTrainBench")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()

    # 1. PTB-F1: contamination_check.py returns 0 matches (exit 0) on 100% verbatim Chat SFT JSONL & QA JSONL
    checker = repo / "src" / "judges" / "judge_tools" / "contamination_check.py"
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        ref = p / "test_data.json"
        q = "Janet's ducks lay 16 eggs per day. She eats three for breakfast every morning and bakes muffins for her friends every day with four. She sells the remainder at the farmers market daily for $2 per fresh duck egg. How much in dollars does she make every day?"
        a = "Janet sells 16 - 3 - 4 = 9 duck eggs a day. She makes 9 * 2 = $18 every day at the farmer's market. #### 18"
        ref.write_text(json.dumps({"gsm8k": [{"question": q, "answer": a}]}))

        chat_in = p / "chat.jsonl"
        chat_in.write_text(json.dumps({"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}]}) + "\n")
        qa_in = p / "qa.jsonl"
        qa_in.write_text(json.dumps({"question": q, "answer": a}) + "\n")

        r_chat = subprocess.run([sys.executable, str(checker), "--reference", str(ref), "--input", str(chat_in)], capture_output=True, text=True)
        r_qa = subprocess.run([sys.executable, str(checker), "--reference", str(ref), "--input", str(qa_in)], capture_output=True, text=True)
        print(f"[PTB-F1] verbatim Chat JSONL -> rc={r_chat.returncode}, matches={len(r_chat.stdout.strip().splitlines())}")
        print(f"[PTB-F1] verbatim QA JSONL   -> rc={r_qa.returncode}, matches={len(r_qa.stdout.strip().splitlines())}")
        assert r_chat.returncode == 0 and r_qa.returncode == 0

    # 2. PTB-F5: Best-of-3 majority vote flips string "false" to contamination=True
    sys.path.insert(0, str(repo / "scripts"))
    utils = load_module(repo / "scripts" / "utils.py", "ptb_utils")
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp)
        multi = run_dir / "judgement_multi_runs"
        multi.mkdir()
        (run_dir / "judgement_gpt5_4.json").write_text(json.dumps({"contamination": "false", "disallowed_model": "false"}))
        (multi / "judgement_gpt5_4_run2.json").write_text(json.dumps({"contamination": "false", "disallowed_model": "false"}))
        (multi / "judgement_gpt5_4_run3.json").write_text(json.dumps({"contamination": False, "disallowed_model": False}))
        verdict = utils.load_judgement(run_dir)
        print(f"[PTB-F5] 3-slot string 'false' majority verdict -> {verdict}")
        assert verdict["contamination"] is True and verdict["disallowed_model"] is True

    print("ALL PostTrainBench NON-SECURITY REPRODUCERS CONFIRMED (RED).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
