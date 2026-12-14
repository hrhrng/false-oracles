#!/usr/bin/env python3
"""Standalone RED reproducer for Proximal-Labs/frontier-swe non-security scoring bugs.

Usage:
    python3 reproducers/repro_frontierswe_v2.py --repo /path/to/frontier-swe
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to cloned Proximal-Labs/frontier-swe")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()

    sfr = load_module(repo / "scripts" / "score_from_reward.py", "score_from_reward")

    # 1. Phantom 'smoke_tier' weight caps libexpat-to-x86asm at 0.90 correctness (speedup tier locked out -> 0.45 vs 2.00)
    perfect_libexpat = {
        "additional_data": {
            "modules": {
                "basic_tests": {"passed": 10, "total": 10},
                "ns_tests": {"passed": 10, "total": 10},
                "misc_tests": {"passed": 10, "total": 10},
                "alloc_tests": {"passed": 10, "total": 10},
                "nsalloc_tests": {"passed": 10, "total": 10},
            },
        },
        "subscores": [
            {"subtask": "correctness", "score": 1.0},
            {"subtask": "performance", "score": 3.0},
        ],
        "reward": 2.0,
    }
    corr, spd = sfr.extract_score(perfect_libexpat, "libexpat-to-x86asm")
    print(f"[F1] libexpat 100%-passing 3.0x port -> correctness={corr}, speedup={spd} (expected correctness=1.0)")
    assert abs(corr - 0.9) < 1e-6 and abs(spd - 3.0) < 1e-6

    # 2. lua-native-compiler ignores hard_fail_reasons=['anti_cheat_violation']
    lua_hardfail = {
        "reward": 0.0,
        "hard_fail_reasons": ["anti_cheat_violation"],
        "subscores": [{"subtask": "test_pass_rate", "score": 1.0}],
    }
    lua_corr, _ = sfr.extract_score(lua_hardfail, "lua-native-compiler")
    print(f"[F2] lua-native-compiler anti_cheat_violation (reward=0.0) -> correctness={lua_corr} (expected 0.0)")
    assert lua_corr == 1.0

    # 3. optimizer-design geometric_mean treats crashed 0.0 workloads as 1.0x baseline
    opt = load_module(repo / "tasks" / "optimizer-design" / "tests" / "compute_reward.py", "opt_reward")
    honest = opt.geometric_mean([0.5] * 10)
    crashed = opt.geometric_mean([0.5] + [0.0] * 9)
    print(f"[F5] optimizer-design geomean(10x 0.5)={honest:.4f} vs geomean(1x 0.5 + 9 crashes)={crashed:.4f}")
    assert crashed > honest

    # 4. network_allowlist crashes on mixed IPv4 + IPv6 when include_ipv6=True
    try:
        na = load_module(repo / "harbor_ext" / "network_allowlist.py", "network_allowlist")
        try:
            na.collapse_networks_to_budget(["172.217.0.0/16", "2607:f8b0::/32"], max_cidrs=10)
            raise AssertionError("Expected TypeError on mixed IPv4/IPv6")
        except TypeError as exc:
            print(f"[F9] network_allowlist mixed IPv4+IPv6 raised TypeError: {exc}")
    except ModuleNotFoundError as exc:
        print(f"[F9] skipped (optional dep not installed in bare env: {exc})")

    print("ALL FrontierSWE v2 NON-SECURITY REPRODUCERS CONFIRMED (RED).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
