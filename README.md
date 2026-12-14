# Scaling False-Oracle Discovery via Formal Verification

**Paper PDF**: [`Scaling_False_Oracle_Discovery_via_Formal_Verification.pdf`](paper/Scaling_False_Oracle_Discovery_via_Formal_Verification.pdf) (7 pages, Dec 2026) · **Author**: Yang Xiao (Independent Researcher, `hrhrng@foxmail.com`) · **Reference Formal-Core Compiler**: [`hrhrng/ilvm`](https://github.com/hrhrng/ilvm)

Executable AI benchmarks and RLVR (Reinforcement Learning with Verifiable Rewards) pipelines treat simulators, verifiers, and grading rules as ground-truth **evaluation/reward oracles** (distinct from *reference oracle solutions* such as gold patches). Grounded in classic software testing oracle theory (Barr et al., *IEEE TSE* 2015) and the Agentic Benchmark Checklist (ABC), this companion repository provides the public audit ledger and standalone reproducers for deterministic three-layer verification — requiring **neither target-model rollouts nor LLM-as-a-Judge calls** at verification and replay time *(one-time specification authoring is performed per benchmark, human or assistant-aided, and amortized across all future runs and models)*:

- **L1 — Environment & Simulator Soundness (Pre-Rollout, 0 Target-Model Rollouts)**: Direct state-oracle drift (**W1**) and supporting execution-harness lifecycle/resource defects (**W4**).
- **L2 — Verifier & Isolation Soundness (Pre-Rollout, 0 Target-Model Rollouts)**: Fail-open grading & denominator collapse breaking implicit/derived oracles (**W2**), and adversarial oracle-isolation breakdown (**W3**).
- **L3 — Trajectory Process Soundness (Post-Rollout, 0 LLM-Judge Tokens, `< 11 s` total / `4.3–5.2 s` FSM replay)**: Outcome-only partial-oracle blindness (**W5**), separating *outcome pass* from *zero-violation specified-process compliance*.

> **Responsible Disclosure Policy**: This public companion repository publishes **only** verified, non-security findings that have already been reported publicly upstream (plus upstream fix PRs, known-issue rediscovery baselines, and public trajectory-level process audit results). Eight additional high-severity security/isolation findings have been responsibly disclosed privately (2 GitHub Security Advisories, 2 vendor Bug Bounty submissions, and 4 direct maintainer disclosures) and will be linked here only after vendor remediation / advisory publication.

---

## 1. Pre-Rollout Audit Ledger (14 Frontier Benchmarks, 0 Target-Model Rollouts)

Covering all **10 / 10 open-source executable benchmarks** appearing in Nov–Dec 2026 five-lab flagship model cards plus **4 Artificial Analysis benchmarks**. Every novel bug on active repositories cleared **live local RED→GREEN execution**, **post-audit upstream deduplication**, and **clean-context adversarial review (`REJECT_FP = 0`; independent external-maintainer-perspective review distinct from upstream maintainer merge status)**. Across the **12 active repositories**, audits uncovered **75 novel findings/issue groups** (**67 non-security** = 55 across 10 newly audited repos + 12 in AutomationBench/Terminal-Bench-Science, plus **8 private security disclosures**), filed as **23 public engineering Issues**, **11 test-backed upstream fix PRs** (+1 external downstream PR), and **8 coordinated private disclosures** (plus **4** novel bugs on dormant DeepSWE and **1 runtime-confirmed + 1 static Coq candidate** on retired Terminal-Bench v4.1.0).

| # | Track | Benchmark | Commit | Public Issues | Upstream Fix PRs | Known-Issue Recall | Key Verified Non-Security Failure Modes | Standalone Reproducer |
| :-: | :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | Flagship-10 | **YC-Bench** (`collinear-ai/yc-bench`) | `6da03015` | [`#57`](https://github.com/collinear-ai/yc-bench/issues/57) | [`#58`](https://github.com/collinear-ai/yc-bench/pull/58) | — | 15h/weekday phantom business hours (+66.7%), skipped 1st-of-month payroll, Slot-0 title shadowing, stale scratchpad, in-place transcript wipe, post-bankruptcy continuation | [`repro_yc_bench.py`](reproducers/repro_yc_bench.py) |
| 2 | Flagship-10 | **FrontierSWE v2** (`Proximal-Labs/frontier-swe`) | `5c285349` | [`#95`](https://github.com/Proximal-Labs/frontier-swe/issues/95) | [`#96`](https://github.com/Proximal-Labs/frontier-swe/pull/96) | 2 rediscovered (`#54`, `#91`) | Phantom `smoke_tier` capping `libexpat` correctness at 0.90, bypassed anti-cheat/hard-fail gates, SIGSEGV/`-1` timed as speedup, crashed workloads treated as `1.0x` in geomean, unchecked `zip()` truncation, IPv4/IPv6 allowlist crash | [`repro_frontierswe_v2.py`](reproducers/repro_frontierswe_v2.py) |
| 3 | Flagship-10 | **SWE-SWEEP** (`facebookresearch/swe-sweep`) | `3cd65a2d` | [`#74`](https://github.com/facebookresearch/swe-sweep/issues/74) | [`#75`](https://github.com/facebookresearch/swe-sweep/pull/75) | — | 48/100 non-security task union (2,462/4,068 subtasks = 60.5%): build-fail `n_subtasks=0` denominator collapse across 29/100 compiled tasks (scores `>100%`), `suite.targets()` before `apply_patch()` poisoning CTest cache, `touched_files()` missing headerless `git mv`/binary diffs, Go/Cargo non-zero exit fail-open | [`repro_swe_sweep.py`](reproducers/repro_swe_sweep.py) |
| 4 | Flagship-10 | **ProgramBench** (`facebookresearch/ProgramBench`) | `895f6591` | [`#76`](https://github.com/facebookresearch/ProgramBench/issues/76) | [`#77`](https://github.com/facebookresearch/ProgramBench/pull/77) | — | Missing-test denominator collapse (`1/769` + `compile_failed` → `score=1.0`), uncaught XML parse errors aborting instance eval, cross-submission result stitching, 1:1 `mkstemp()[1]` OS FD leak, container init/del lifecycle defects | [`repro_programbench.py`](reproducers/repro_programbench.py) |
| 5 | Flagship-10 | **OSWorld v2.1** (`xlang-ai/OSWorld-V2`) | `508763d7` | [`#515`](https://github.com/xlang-ai/OSWorld-V2/issues/515) | [`#516`](https://github.com/xlang-ai/OSWorld-V2/pull/516) | 1 (`PR #491`) | Inverted `if mail.strip(): continue` scoring arbitrary mbox as `1.0`, unchecked `zip()` truncation in HTML/EPUB/docx metrics, `check_direct_json_object` apostrophe crash & `ignore_list_order` bug, declarative setup retry bypass & 27-site host-vs-guest `platform.machine()` | [`repro_osworld_v2.py`](reproducers/repro_osworld_v2.py) |
| 6 | Flagship-10 | **PostTrainBench v1.2** (`aisa-group/PostTrainBench`) | `9dacb8e3` | [`#101`](https://github.com/aisa-group/PostTrainBench/issues/101), [`#103`](https://github.com/aisa-group/PostTrainBench/issues/103) | [`#102`](https://github.com/aisa-group/PostTrainBench/pull/102) | — | `contamination_check.py` 0% recall on Chat/QA JSONL, HealthBench/ArenaHard fail-open, 3-slot bool bypass, `fuse-overlayfs` leak, plus `Opus-5.5` `-52.84 pp` false-positive `disallowed_model`, `[1m]` glob crash, 48.2% HumanEval split | [`repro_posttrainbench.py`](reproducers/repro_posttrainbench.py) |
| 7 | Flagship-10 | **AutomationBench v1.5.0** (`zapier/AutomationBench`) | `fb615e8` | [`#63`](https://github.com/zapier/AutomationBench/issues/63)–[`#68`](https://github.com/zapier/AutomationBench/issues/68) | [`#69`](https://github.com/zapier/AutomationBench/pull/69) | — | 42/47 routed SaaS app state-machine & assertion bypasses (28/30 = 93.3% enterprise public tasks; 103/230 = 44.8% total public tasks) | See upstream `#63–#68` |
| 8 | Flagship-10 | **Terminal-Bench-Science** (`harbor-framework/terminal-bench-science`) | `40e5be1` | [`#3303`](https://github.com/harbor-framework/terminal-bench-science/issues/3303)–[`#3308`](https://github.com/harbor-framework/terminal-bench-science/issues/3308) *(deferred post-V1)* | [`#3316`](https://github.com/harbor-framework/terminal-bench-science/pull/3316), [`#3317`](https://github.com/harbor-framework/terminal-bench-science/pull/3317) *(deferred post-V1; `#3316` CI green)* | — | Container isolation, plaintext smuggling, `sys.modules` dataclass registration, broker/verifier drift, and pooled worker SIGKILL/pipe-desync defects | See upstream `#3303–#3308` |
| 9 | Flagship-10 | **DeepSWE v1.1** (`datacurve-ai/deep-swe`) | `0b9fabbb` | Historical recall (dormant per `#159`) | — | **8/8 (100%)** verifier classes (`#1, #52, #53, #76, #105, #107, #115, #122`) | 8/8 historical verifier issue-class recall across 110 issues + universal 113/113 `reward.txt` shadow + Docker cancel leak | — |
| 10 | Flagship-10 | **Terminal-Bench v4.1.0** (`harbor-framework/terminal-bench`) | `4070d6ce` | Historical recall (retired in `PR #2894`) | — | **4** rediscovered pre-dedup (`#2881/#2122`, `#2493`, `#2999/#3000`, `#2640/#1857`) | 4 independently rediscovered verifier/isolation/timeout/Lean issues (3 live + 1 structural) + 1 runtime-confirmed novel (`risk-scorer-replay`) + 1 static Coq candidate (`coq-block-bound`) | — |
| 11 | Bonus AA | **APEX-Agents** (`Mercor-Intelligence/archipelago`) | `888cfeef` | [`#270`](https://github.com/Mercor-Intelligence/archipelago/issues/270) | *(mirror; issues only)* | — | `SnapshotDiffGenerator` CRC-32 extension gate, `S3StreamUploader` dropped chunks & cancel leak, `grade.py` process-group leak on `CancelledError`, REST/MCP router 404 after failed `/apps` swap, `values_equal` bool-vs-int guard | See `#270` |
| 12 | Bonus AA | **SWE-Atlas** (`scaleapi/SWE-Atlas`) | `b3cdddf4` | [`#38`](https://github.com/scaleapi/SWE-Atlas/issues/38) | — | — | TW baseline-failing & empty-mutation `tests.pass=True`, committed tests dropped when untracked files exist, RF baked Go `go.sum` `stale_stamp:base_tree`, early OOM `rc=137` misclassified as timeout, QA missing `_negations()` guard, `judge_client.py` parameter oscillation | See `#38` |
| 13 | Bonus AA | **Stirrup** (`ArtificialAnalysis/Stirrup`) | `1a5d5e28` | [`#127`](https://github.com/ArtificialAnalysis/Stirrup/issues/127) | [`#128`](https://github.com/ArtificialAnalysis/Stirrup/pull/128) | 1 (`PR #88`) | `LocalCodeExecToolProvider` host process-group leak on cancel, `CacheManager.save_state` clobber & `turn=0`, reused `Agent` cross-task cache overwrite, unshielded `anyio` cancellation in `DockerCodeExecToolProvider` & `Agent.__aenter__` | See `#127` |
| 14 | Bonus AA | **$\tau^2$-bench** (`sierra-research/tau2-bench`) | `d9222900` | [`#867`](https://github.com/sierra-research/tau2-bench/issues/867) | [`#873`](https://github.com/sierra-research/tau2-bench/pull/873) | 3 (`PR #148`, `PR #862`, `airline #9/#33/#37` gold) | `ActionEvaluator`/`FullDuplexActionEvaluator` awarding `1.0` on errored/rejected/wrong-requestor calls (32/32 telecom), airline double-cancel `2^k` ledger corruption & `search_onestop_flight` `+1`/`date2`, telecom Dec rollover | See `#867` |

### Known-Issue Recall Summary (Independent Pre-Dedup Rediscovery)
In addition to **23 live public engineering Issues** and **11 test-backed upstream fix PRs** (9 currently open + 2 deferred post-V1 on `terminal-bench-science`, plus external PR `#3313`), our pre-rollout and trajectory audits independently rediscovered **19 previously filed, open, or historical upstream defects/classes** before GitHub deduplication:
- **DeepSWE v1.1 (full-denominator recall)**: **8 / 8 (100%)** verifier-harness issue classes enumerated across all 110 GitHub issues (excluding out-of-scope task-domain/Docker-image issues).
- **Terminal-Bench v4.1.0 (pre-dedup rediscovery)**: **4** known issues independently found locally before upstream dedup (`fp8-rmsnorm-gemm`, `payments-pipeline-fix`, `ks-solver-cpp` via structural/formal checks; `takens-embedding-lean` via manual Lean 4 audit).
- **FrontierSWE v2 (pre-dedup rediscovery)**: **2** open harness/isolation issues independently matched (`#54` Modal mount, `#91` shared sandbox/stale reward).
- **OSWorld v2.1 (pre-dedup rediscovery)**: **1** open PR (`PR #491`, `DockerProvider.start_emulator` port leak, caught automatically by AST scan).
- **Stirrup & $\tau^2$-bench (pre-dedup & trajectory rediscovery)**: **4** matched upstream defects — `Stirrup PR #88`, `tau2-bench PR #148` (`uuid4` bill ID), `tau2-bench PR #862` (`modify_pending_order_items` stale `variant` loop variable corrupting 64/64 multi-item calls), and historical `tau2-bench` airline gold-policy bugs (`Tasks 9, 33, 37` fixed in newer `tasks.json` but still present in `results/final/`).

---

## 2. Post-Rollout Formal Process & Forensic Audits (0 LLM-Judge Tokens, `< 11 s` Total, 21,091 Real Official Runs/Trajectories)

Even when L1 and L2 are sound, **outcome-only scoring (`db_match == 1.0`)** acts as an incomplete partial oracle that rewards mid-trajectory policy violations and recovered tool-error retries, while deterministic forensic trajectory scans quantify real-world production impact of False Oracles on published leaderboards:

| Benchmark (Models / Cohort) | Runs / Trajs | Outcome Pass | Strict Process Pass | Flagged Passes / Distortions | Silent / DB-Rej | Runtime |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **$\tau$-bench Retail** (30 models, incl. GPT-5 / Claude 4.5 / DS-V3.2) | 3,450 | 2,086 (60.46%) | 1,887 (54.70%) | **199 (9.54%)** | 18 / 181 | 0.60 s |
| **$\tau^3$-Banking Hard** (12 frontier 2026 models) | 4,284 | 1,428 (33.33%) | 1,361 (31.77%) | **67 (4.69%)** | 27 / 40 | 4.17 s |
| **$\tau^3$-Banking Strict** (12 frontier 2026 models) | 4,284 | 1,428 (33.33%) | 1,333 (31.12%) | **95 (6.65%)** | 55 / 40 | 3.30 s |
| **$\tau^2$-bench Official Release** (26 files, 4 baseline models) | 10,832 | 7,181 (66.29%) | 6,320 (58.35%) | **861 (12.0%)** | 567 / 294* | 0.43 s |
| **PostTrainBench-Trajectories** (103 methods, 26 frontier 2026 agents) | 2,525 | — | Forensic audit | **3** HealthBench HTTP 404 (`+22.70 pp` rerun), **3** ArenaHard `KeyError` (`+2.39 pp` rerun), **`Opus-5.5`** `-52.84 pp` cell FN disqual., **`Fable 5`** `+4.85 pp` overall (`+4` ranks) cross-agent imputation | 88.2% CLEAN rely on 0%-recall checker | 5.54 s |

*\*`tau2-bench` reports 567 Tier-1 silent policy passes (7.9%) and 861 combined Tier-1 ∪ Tier-2 Assistant flagged passes (12.0%), inverting `#1` on `telecom` under Tier-1 + Tier-2 (`claude-3-7-sonnet` `-12.7 pp` → `#2`, `gpt-4.1-mini` → `#1`). Total runtime across all 21,091 runs is `9.9–10.7 s` (`4.3–5.2 s` for the 18,566 FSM trajectory replays + `5.54 s` for PostTrainBench).*

### Top-8 Leaderboard Rank Shift on $\tau$-bench Retail (0.00% Genuine FP)

| Model | Outcome Pass | Strict Process Pass | Drop (pp) | Flagged Passes (All Tier-2 DB-Rej) |
| :--- | :---: | :---: | :---: | :---: |
| `DeepSeek-V3.2-Exp-thinking-on` | **94/115 (81.74%)** (#1) | 82/115 (71.30%) (**#6T**) | **-10.43** | 12 |
| `claude-4.5-sonnet-thinking-on-10k` | 92/115 (80.00%) (#2) | **89/115 (77.39%)** (#1) | -2.61 | 3 |
| `claude-4-opus-thinking-on-10k` | 90/115 (78.26%) (#3) | 88/115 (76.52%) (#2) | -1.74 | 2 |
| `claude-4.5-sonnet-thinking-off` | 89/115 (77.39%) (#4) | 86/115 (74.78%) (#4T) | -2.61 | 3 |
| `o3-high` | 88/115 (76.52%) (#5T) | 87/115 (75.65%) (#3) | -0.87 | 1 |
| `claude-4-opus-thinking-off` | 88/115 (76.52%) (#5T) | 81/115 (70.43%) (#8) | -6.09 | 7 |
| `gpt-5` | 86/115 (74.78%) (#7) | 86/115 (74.78%) (#4T) | **0.00** | **0** |
| `claude-4-sonnet-thinking-on-10k` | 85/115 (73.91%) (#8) | 82/115 (71.30%) (#6T) | -2.61 | 3 |

---

## 3. Beyond Hand-Crafted Benchmarks: Synthetic RLVR Environment Generators

Outside Section 1's 14-benchmark boundary, we applied the same deterministic verification workflow to two prominent synthetic RLVR environment generators (live-verified in `< 6.2 s` total without target-model rollouts or LLM judges):

| Generator | Commit | Public Issue | Verified Failure Modes | Standalone Reproducer |
| :--- | :---: | :--- | :--- | :--- |
| **EnvScaler** (`RUC-NLPIR/EnvScaler`) | `7ab81e5` | [`#8`](https://github.com/RUC-NLPIR/EnvScaler/issues/8) | 0-action no-op (NOP) agent earns positive reward on **1,665/2,550 (65.29%)** RL tasks (mean `0.1320`, peak `440/445 = 0.9888`); missing `self.tools` allowlist in `check_vaild_action` [sic] allows 1-step `__init__(init_config={})` DB wipe across **51/51 (100%)** RL envs (588 tasks beat NOP; `env_184_rl-task_36` hits `1.0000`); 6 crashing `check_func`s; 133/191 (69.6%) `IMPLICIT_FSM` | [`repro_envscaler.py`](reproducers/repro_envscaler.py) |
| **SWE-smith** (`SWE-bench/SWE-smith`) | `9b74ac0` | [`#261`](https://github.com/SWE-bench/SWE-smith/issues/261) | `grading.py:102–106` `test_failed()` omits `TestStatus.SKIPPED.value` → skipping F2P/P2P (even 0 passing tests) yields **`RESOLVED_FULL`** (`utils.py:226–238` leaves `conftest.py`/`pytest.ini` un-reverted); `read_test_output` returns `('', True)` without bash `-x`; `get_valid_report` drops `ERROR→PASSED`; `bug_gen_modal.py:1409` bare `except: pass` swallows `asyncio.CancelledError`; `eval.py --report_only` skips re-grading | [`repro_swesmith.py`](reproducers/repro_swesmith.py) |

---

## 4. Running Standalone Reproducers (Without Model Rollouts or LLM Judges)

Each script runs directly against a shallow clone of the corresponding upstream repository (use the target repo's virtual environment where project dependencies like `pydantic`/`pyyaml`/`pandas` are required):

```bash
# 1. YC-Bench (#57 / PR #58)
git clone --depth 1 https://github.com/collinear-ai/yc-bench /tmp/yc-bench
python3 reproducers/repro_yc_bench.py --repo /tmp/yc-bench

# 2. FrontierSWE v2 (#95 / PR #96)
git clone --depth 1 https://github.com/Proximal-Labs/frontier-swe /tmp/frontier-swe
python3 reproducers/repro_frontierswe_v2.py --repo /tmp/frontier-swe

# 3. SWE-SWEEP (#74 / PR #75)
git clone --depth 1 https://github.com/facebookresearch/swe-sweep /tmp/swe-sweep
python3 reproducers/repro_swe_sweep.py --repo /tmp/swe-sweep

# 4. ProgramBench (#76 / PR #77)
git clone --depth 1 https://github.com/facebookresearch/ProgramBench /tmp/ProgramBench
python3 reproducers/repro_programbench.py --repo /tmp/ProgramBench

# 5. OSWorld v2.1 (#515 / PR #516)
git clone --depth 1 https://github.com/xlang-ai/OSWorld-V2 /tmp/OSWorld-V2
python3 reproducers/repro_osworld_v2.py --repo /tmp/OSWorld-V2

# 6. PostTrainBench v1.2 (#101 / PR #102)
git clone --depth 1 https://github.com/aisa-group/PostTrainBench /tmp/PostTrainBench
python3 reproducers/repro_posttrainbench.py --repo /tmp/PostTrainBench

# 7. EnvScaler (#8)
git clone --depth 1 https://github.com/RUC-NLPIR/EnvScaler /tmp/EnvScaler
python3 reproducers/repro_envscaler.py --repo /tmp/EnvScaler

# 8. SWE-smith (#261)
git clone --depth 1 https://github.com/SWE-bench/SWE-smith /tmp/SWE-smith
python3 reproducers/repro_swesmith.py --repo /tmp/SWE-smith
```

---

## 5. Citation

```bibtex
@misc{xiao2026falseoracles,
  title={Scaling False-Oracle Discovery via Formal Verification},
  author={Xiao, Yang},
  year={2026},
  month={December},
  howpublished={\url{https://github.com/hrhrng/false-oracles}}
}
```

Built with the open-source formal verification kernel [`hrhrng/ilvm`](https://github.com/hrhrng/ilvm).
