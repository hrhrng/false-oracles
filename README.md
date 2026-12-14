# Bench-for-Bench: Public Reproducers & Empirical Audit Ledger

Zero-token formal auditing of executable AI agent benchmarks — combining **Pre-Rollout Environment & Verifier Auditing (L1 + L2)** with **Post-Rollout Trajectory Process Auditing (L3)**.

> **Responsible Disclosure Policy**: This public companion repository publishes **only** verified, non-security findings that have already been reported publicly upstream, alongside public trajectory-level process audit results. Eight additional high-severity security/isolation findings are held private under coordinated disclosure and will be linked here only after vendor remediation / advisory publication.

---

## 1. Published Pre-Rollout Benchmark Audits (0 Trajectories, 0 Tokens)

| Benchmark | Audited Commit | Verified Public Issues | Key Verified Failure Modes | Reproducer |
| :--- | :---: | :--- | :--- | :--- |
| **YC-Bench** (`collinear-ai/yc-bench`) | `6da03015` | [`#57`](https://github.com/collinear-ai/yc-bench/issues/57) | 15h/weekday phantom business hours (+66.7%), skipped 1st-of-month payroll, Slot-0 title shadowing, stale scratchpad, in-place transcript wipe, post-bankruptcy continuation | [`reproducers/repro_yc_bench.py`](reproducers/repro_yc_bench.py) |
| **AutomationBench v1.5.0** (`zapier/AutomationBench`) | `fb615e8` | [`#63`](https://github.com/zapier/AutomationBench/issues/63), [`#64`](https://github.com/zapier/AutomationBench/issues/64), [`#65`](https://github.com/zapier/AutomationBench/issues/65), [`#66`](https://github.com/zapier/AutomationBench/issues/66), [`#67`](https://github.com/zapier/AutomationBench/issues/67), [`#68`](https://github.com/zapier/AutomationBench/issues/68) | 42/47 routed SaaS app state-machine & assertion bypasses (28/30 = 93.3% enterprise public tasks; 103/230 = 44.8% total public tasks) | See upstream issues `#63–#68` |
| **Terminal-Bench-Science** (`harbor-framework/terminal-bench-science`) | `40e5be1` | [`#3303`](https://github.com/harbor-framework/terminal-bench-science/issues/3303), [`#3304`](https://github.com/harbor-framework/terminal-bench-science/issues/3304), [`#3305`](https://github.com/harbor-framework/terminal-bench-science/issues/3305), [`#3306`](https://github.com/harbor-framework/terminal-bench-science/issues/3306), [`#3307`](https://github.com/harbor-framework/terminal-bench-science/issues/3307), [`#3308`](https://github.com/harbor-framework/terminal-bench-science/issues/3308) | Container isolation, plaintext smuggling, and stateful verifier defects | See upstream issues `#3303–#3308` |
| **DeepSWE v1.1** (`datacurve-ai/deep-swe`) | `0b9fabbb` | Historical recall only (repo dormant per `#159`) | 8/8 (100%) historical verifier issue-class recall + 113/113 `reward.txt` shadow | — |
| **Terminal-Bench v4.1.0** (`harbor-framework/terminal-bench`) | `4070d6ce` | Historical recall only (retired in `PR #2894`) | 4/4 known recall + 2 novel findings | — |
| *5 additional Flagship-10 + 4 AA benchmarks* | Audited & blind-reviewed | *Paced public disclosure in progress* | Non-security bugs & reproducers will be added as each upstream issue is filed; 8 security findings under coordinated disclosure (2 GHSAs assigned) | Pending upstream filing |

---

## 2. Post-Rollout Formal Process Audits (0 Tokens, `< 5 s`, 7,734 Real Trajectories)

Even when a benchmark environment is free of simulator/verifier bugs, **outcome-only scoring (`db_match == 1.0`)** rewards mid-trajectory policy violations ("lucky passes").

| Benchmark (Models) | Trajectories | Outcome Pass | Strict Process Pass | Lucky Passes | Silent / DB-Rej | Runtime |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **$\tau$-bench Retail** (30 models) | 3,450 | 2,086 (60.46%) | 1,887 (54.70%) | **199 (9.54%)** | 18 / 181 | 0.60 s |
| **$\tau^3$-Banking Hard** (12 models) | 4,284 | 1,428 (33.33%) | 1,361 (31.77%) | **67 (4.69%)** | 27 / 40 | 4.17 s |
| **$\tau^3$-Banking Strict** (12 models) | 4,284 | 1,428 (33.33%) | 1,333 (31.12%) | **95 (6.65%)** | 55 / 40 | 3.30 s |

### Top-7 Leaderboard Rank Inversion on $\tau$-bench Retail (0.00% Genuine FP)

| Model | Outcome Pass | Strict Process Pass | Drop (pp) | Lucky Passes |
| :--- | :---: | :---: | :---: | :---: |
| `DeepSeek-V3.2-Exp-thinking-on` | **94/115 (81.74%)** (#1) | 82/115 (71.30%) (#7) | **-10.43** | 12 |
| `claude-4.5-sonnet-thinking-on-10k` | 92/115 (80.00%) | **89/115 (77.39%)** (#1) | -2.61 | 3 |
| `claude-4-opus-thinking-on-10k` | 90/115 (78.26%) | 88/115 (76.52%) (#2) | -1.74 | 2 |
| `o3-high` | 88/115 (76.52%) | 87/115 (75.65%) (#3) | -0.87 | 1 |
| `gpt-5` | 86/115 (74.78%) | 86/115 (74.78%) (#4T) | **0.00** | **0** |
| `claude-4.5-sonnet-thinking-off` | 89/115 (77.39%) | 86/115 (74.78%) (#4T) | -2.61 | 3 |
| `claude-4-opus-thinking-off` | 88/115 (76.52%) | 81/115 (70.43%) | -6.09 | 7 |

---

## 3. Running Reproducers

```bash
# Example: reproduce collinear-ai/yc-bench#57 locally (0 LLM tokens)
git clone --depth 1 https://github.com/collinear-ai/yc-bench /tmp/yc-bench
python3 reproducers/repro_yc_bench.py --repo /tmp/yc-bench
```

Built with the open-source formal verification kernel [`hrhrng/ilvm`](https://github.com/hrhrng/ilvm).
