#!/usr/bin/env python3
"""Standalone RED->GREEN reproducer for collinear-ai/yc-bench#57.

Usage:
    python3 reproducers/repro_yc_bench.py --repo /path/to/yc-bench

Reproduces the core non-security simulation & harness bugs filed in
https://github.com/collinear-ai/yc-bench/issues/57 against commit 6da03015:
  1. business_hours_between() counts 15h/weekday (+66.7% phantom progress) and 6h overnight
     (src/yc_bench/core/business_time.py:106)
  2. iter_monthly_payroll_boundaries() skips 1st-of-month payroll on weekday boundaries
     (src/yc_bench/core/business_time.py:171)
  3. RunState.summary() mutates shared episode_results dicts in-place, wiping transcripts
     from multi-episode rollout JSON before writing to disk
     (src/yc_bench/agent/run_state.py:178-180 & runner/main.py:442-455)
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to cloned collinear-ai/yc-bench")
    args = ap.parse_args()

    src = Path(args.repo).resolve() / "src"
    if not src.exists():
        print(f"ERROR: {src} not found", file=sys.stderr)
        return 2
    sys.path.insert(0, str(src))

    from yc_bench.core.business_time import (
        DEFAULT_CALENDAR,
        add_business_hours,
        business_hours_between,
        iter_monthly_payroll_boundaries,
    )
    from yc_bench.agent.run_state import RunState

    # --- Bug 1: 15h/weekday phantom progress & 6h overnight ---
    t0 = datetime(2025, 1, 6, 9, 0)  # Monday 09:00
    t1 = add_business_hours(t0, Decimal("10"), DEFAULT_CALENDAR)  # Tuesday 10:00
    hrs_10 = business_hours_between(t0, t1, DEFAULT_CALENDAR)
    overnight = business_hours_between(
        datetime(2025, 1, 6, 18, 0), datetime(2025, 1, 7, 9, 0), DEFAULT_CALENDAR
    )
    print(f"[YC-F1] business_hours_between(Mon 09:00 -> Tue 10:00) = {hrs_10} (expected 10)")
    print(f"[YC-F1] business_hours_between(Mon 18:00 -> Tue 09:00) = {overnight} (expected 0)")
    assert hrs_10 == Decimal("16"), f"Unexpected hrs_10={hrs_10}"
    assert overnight == Decimal("6"), f"Unexpected overnight={overnight}"

    # --- Bug 2: Skipped 1st-of-month payroll on weekday boundaries ---
    payrolls_1yr = iter_monthly_payroll_boundaries(
        datetime(2025, 1, 1, 9, 0), datetime(2026, 1, 1, 9, 0), DEFAULT_CALENDAR
    )
    apr_step1 = iter_monthly_payroll_boundaries(
        datetime(2025, 3, 17, 9, 0), datetime(2025, 4, 1, 9, 0), DEFAULT_CALENDAR
    )
    apr_step2 = iter_monthly_payroll_boundaries(
        datetime(2025, 4, 1, 9, 0), datetime(2025, 4, 15, 9, 0), DEFAULT_CALENDAR
    )
    print(f"[YC-F2] 1-year payroll count (2025-01-01 -> 2026-01-01) = {len(payrolls_1yr)} (expected 12)")
    print(f"[YC-F2] April 1st split-step payrolls = {len(apr_step1) + len(apr_step2)} (expected 1)")
    assert len(payrolls_1yr) == 11
    assert len(apr_step1) == 0 and len(apr_step2) == 0

    # --- Bug 5: RunState.summary() wipes transcripts from rollout in-place ---
    rs = RunState(session_id="repro", seed=1, model="test", horizon_years=1)
    rs.start()
    rs.record_turn("turn1_in", "turn1_out")
    rs.finish_episode()
    rs.reset_for_new_episode()
    rs.start()
    rs.record_turn("turn2_in", "turn2_out")
    rs.finish_episode()
    rollout = rs.full_rollout()
    before = [bool("transcript" in ep) for ep in rollout["episodes"]]
    _summary = rs.summary()  # exact call order of runner/main.py:442-444
    after = [bool("transcript" in ep) for ep in rollout["episodes"]]
    print(f"[YC-F5] rollout episode transcripts before summary()={before}, after summary()={after}")
    assert before == [True, True] and after == [False, False]

    print("ALL YC-Bench #57 REPRODUCERS CONFIRMED (RED).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
