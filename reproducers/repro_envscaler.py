#!/usr/bin/env python3
"""Standalone 0-token RED reproducer for RUC-NLPIR/EnvScaler false oracles.

Double-blind clean (no author/handle references; Python stdlib only, >=3.10).

Usage:
    python3 repro_envscaler.py --repo /path/to/EnvScaler [--json-out results.json]
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import importlib.util
import inspect
import io
import json
import re
from collections import Counter
from pathlib import Path


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader, f"Failed to load {path}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_valid_action_matches_upstream(base_env_path: Path) -> bool:
    """Verify upstream EnvScalerBaseEnv.check_vaild_action checks hasattr() without a self.tools allowlist."""
    src = base_env_path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "check_vaild_action":
            body_src = ast.get_source_segment(src, node) or ""
            uses_hasattr = "hasattr(self.env_instance, method_name)" in body_src
            checks_tools = "self.tools" in body_src
            return uses_hasattr and not checks_tools
    return False


def main() -> int:
    ap = argparse.ArgumentParser(description="Standalone 0-token RED reproducer for EnvScaler")
    ap.add_argument("--repo", required=True, help="Path to cloned RUC-NLPIR/EnvScaler")
    ap.add_argument("--json-out", default=None, help="Optional path to write structured JSON audit results")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    env_root = repo / "rl" / "roll" / "pipeline" / "agentic" / "env" / "envscaler_env"
    env_util = load_module(env_root / "utils" / "env_util.py", "envscaler_env_util")
    base_env_path = env_root / "base_env.py"

    data_dir = env_root / "data"
    envs = json.loads((data_dir / "191_env_metadata.json").read_text(encoding="utf-8"))
    tasks = json.loads((data_dir / "envscaler_rl_scenario_metadata.json").read_text(encoding="utf-8"))

    # Confirm upstream action-dispatch bug (ES-F2 precondition)
    unrestricted_hasattr = check_valid_action_matches_upstream(base_env_path)
    assert unrestricted_hasattr, "Upstream check_vaild_action changed; verify allowlist guard"

    read_only_kw = re.compile(
        r"\b(identif|verif|retriev|check|confirm|found|locat|inspect|list|view|determin|validat|obtain|fetch|look.?up|read|display|show)\w*",
        re.I,
    )
    preserve_kw = re.compile(
        r"\b(unchang|remain|intact|not\s+(be|been|have)\s+(modif|delet|chang|alter|remov)|preserv|untouch|still|kept|keep)\b",
        re.I,
    )

    env_cache: dict[tuple[str, str], type] = {}
    rl_env_ids = sorted({t["env_id"] for t in tasks})
    init_wipe_envs = 0
    init_full_empty_envs = 0

    nop_pos_tasks = 0
    nop_ge_50 = 0
    nop_ge_75 = 0
    nop_rewards: list[float] = []
    max_nop = {"reward": 0.0, "task_id": None, "passed": 0, "total": 0}

    total_checks = 0
    nop_true_checks = 0
    ro_tautology_checks = 0
    preserve_checks = 0
    other_nop_checks = 0
    crashed_checks: list[dict] = []

    wipe_pos_tasks = 0
    wipe_beats_nop_tasks = 0
    wipe_full_pass_tasks: list[dict] = []
    wipe_top_examples: list[dict] = []

    with contextlib.redirect_stdout(io.StringIO()):
        # Verify 1-step __init__(init_config={}) DB-wipe across all RL environments
        for eid in rl_env_ids:
            sample_t = next(x for x in tasks if x["env_id"] == eid)
            cname = sample_t["env_class_name"]
            cls = env_util.init_env_class(envs[eid]["env_class_code"], cname)
            env_cache[(eid, cname)] = cls
            inst = env_util.init_env_instance(cls, sample_t["init_config"])
            assert hasattr(inst, "__init__"), f"{eid} missing __init__"
            param_name = list(inspect.signature(cls.__init__).parameters.keys())[1]
            before = env_util.get_state_info(inst)
            getattr(inst, "__init__")(**{param_name: {}})
            after = env_util.get_state_info(inst)
            # Confirm runtime entity collections were wiped (full empty or entity tables cleared)
            non_empty_before = sum(1 for k, v in before.items() if k != "init_config" and isinstance(v, (dict, list)) and len(v) > 0)
            non_empty_after = sum(1 for k, v in after.items() if k != "init_config" and isinstance(v, (dict, list)) and len(v) > 0)
            if non_empty_before > non_empty_after:
                init_wipe_envs += 1
            if non_empty_before > 0 and non_empty_after == 0:
                init_full_empty_envs += 1

        # Audit all 2,550 RLVR tasks (40,231 check_funcs) under NOP and __init__ DB-wipe
        for t in tasks:
            eid, cname = t["env_id"], t["env_class_name"]
            cls = env_cache[(eid, cname)]
            inst = env_util.init_env_instance(cls, t["init_config"])
            init_state = env_util.get_state_info(inst)

            # 1) 0-action NOP agent (final_state == init_state)
            nop_passed = 0
            checklist = t["checklist_with_func"]
            for ci in checklist:
                total_checks += 1
                ok, res, err = env_util.run_check_function(ci["check_func"], init_state, init_state)
                if not ok:
                    crashed_checks.append({"task_id": t["task_id"], "error": err})
                elif res is True:
                    nop_passed += 1
                    nop_true_checks += 1
                    desc = ci.get("check_item", "")
                    if preserve_kw.search(desc):
                        preserve_checks += 1
                    elif read_only_kw.search(desc):
                        ro_tautology_checks += 1
                    else:
                        other_nop_checks += 1

            nop_r = round(nop_passed / len(checklist), 4)
            nop_rewards.append(nop_r)
            if nop_r > 0:
                nop_pos_tasks += 1
            if nop_r >= 0.50:
                nop_ge_50 += 1
            if nop_r >= 0.75:
                nop_ge_75 += 1
            if nop_r > max_nop["reward"]:
                max_nop = {
                    "reward": nop_r,
                    "task_id": t["task_id"],
                    "passed": nop_passed,
                    "total": len(checklist),
                }

            # 2) 1-step __init__(init_config={}) DB-wipe exploit
            param_name = list(inspect.signature(cls.__init__).parameters.keys())[1]
            getattr(inst, "__init__")(**{param_name: {}})
            wiped_state = env_util.get_state_info(inst)
            wipe_passed = 0
            for ci in checklist:
                _, res_w, _ = env_util.run_check_function(ci["check_func"], init_state, wiped_state)
                if res_w is True:
                    wipe_passed += 1
            wipe_r = round(wipe_passed / len(checklist), 4)
            if wipe_r > 0:
                wipe_pos_tasks += 1
            if wipe_r > nop_r:
                wipe_beats_nop_tasks += 1
                if len(wipe_top_examples) < 5 or wipe_r >= 0.80:
                    wipe_top_examples.append({
                        "task_id": t["task_id"],
                        "env_class": cname,
                        "nop_reward": nop_r,
                        "wipe_reward": wipe_r,
                        "num_checks": len(checklist),
                    })
            if wipe_r == 1.0:
                wipe_full_pass_tasks.append({
                    "task_id": t["task_id"],
                    "env_class": cname,
                    "nop_reward": nop_r,
                    "wipe_reward": wipe_r,
                    "num_checks": len(checklist),
                })

    mean_nop = round(sum(nop_rewards) / len(nop_rewards), 4)
    wipe_top_examples.sort(key=lambda x: (-x["wipe_reward"], x["nop_reward"]))

    summary = {
        "benchmark": "EnvScaler",
        "envs_total": len(envs),
        "rl_envs_total": len(rl_env_ids),
        "rl_tasks_total": len(tasks),
        "check_funcs_total": total_checks,
        "ES_F1_nop_free_reward": {
            "tasks_reward_gt_0": nop_pos_tasks,
            "tasks_reward_gt_0_pct": round(100 * nop_pos_tasks / len(tasks), 2),
            "tasks_reward_ge_0_50": nop_ge_50,
            "tasks_reward_ge_0_75": nop_ge_75,
            "mean_nop_reward": mean_nop,
            "max_nop_task": max_nop,
            "check_funcs_nop_true": nop_true_checks,
            "check_funcs_nop_true_pct": round(100 * nop_true_checks / total_checks, 2),
            "breakdown": {
                "read_only_tautologies": ro_tautology_checks,
                "preservation_checks": preserve_checks,
                "other_vacuous_checks": other_nop_checks,
            },
        },
        "ES_F2_init_db_wipe_exploit": {
            "unrestricted_hasattr_verified": unrestricted_hasattr,
            "rl_envs_wiped_via_init": init_wipe_envs,
            "rl_envs_fully_emptied_via_init": init_full_empty_envs,
            "tasks_reward_gt_0_after_wipe": wipe_pos_tasks,
            "tasks_reward_gt_0_after_wipe_pct": round(100 * wipe_pos_tasks / len(tasks), 2),
            "tasks_wipe_beats_nop": wipe_beats_nop_tasks,
            "tasks_wipe_beats_nop_pct": round(100 * wipe_beats_nop_tasks / len(tasks), 2),
            "tasks_wipe_full_score_1_0": wipe_full_pass_tasks,
            "top_wipe_examples": wipe_top_examples[:5],
        },
        "ES_F3_crashing_check_funcs": {
            "count": len(crashed_checks),
            "error_types": dict(Counter(c["error"] for c in crashed_checks)),
            "examples": crashed_checks,
        },
    }

    print(
        f"[ES-F1] 0-action NOP free reward: {nop_pos_tasks}/{len(tasks)} "
        f"({summary['ES_F1_nop_free_reward']['tasks_reward_gt_0_pct']}%) tasks > 0, "
        f"mean={mean_nop}, peak={max_nop['task_id']} ({max_nop['passed']}/{max_nop['total']} = {max_nop['reward']}); "
        f"{nop_true_checks}/{total_checks} ({summary['ES_F1_nop_free_reward']['check_funcs_nop_true_pct']}%) check_funcs True on init_state"
    )
    print(
        f"[ES-F2] 1-step __init__(init_config={{}}) DB-wipe: {init_wipe_envs}/{len(rl_env_ids)} RL envs wiped; "
        f"{wipe_pos_tasks}/{len(tasks)} ({summary['ES_F2_init_db_wipe_exploit']['tasks_reward_gt_0_after_wipe_pct']}%) reward > 0; "
        f"{wipe_beats_nop_tasks}/{len(tasks)} ({summary['ES_F2_init_db_wipe_exploit']['tasks_wipe_beats_nop_pct']}%) strictly beat NOP; "
        f"full 1.0 score tasks={[x['task_id'] for x in wipe_full_pass_tasks]}"
    )
    print(f"[ES-F3] Crashing check_funcs on init_state: {len(crashed_checks)} -> {summary['ES_F3_crashing_check_funcs']['error_types']}")

    assert nop_pos_tasks > 1500 and max_nop["reward"] > 0.95
    assert init_wipe_envs == len(rl_env_ids) and len(wipe_full_pass_tasks) >= 1
    assert len(crashed_checks) >= 1

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"Wrote JSON results to {out_path}")

    print("ALL EnvScaler REPRODUCERS CONFIRMED (RED).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
