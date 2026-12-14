#!/usr/bin/env python3
"""Standalone RED reproducer for xlang-ai/OSWorld-V2 non-security evaluator bugs.

Usage:
    python3 reproducers/repro_osworld_v2.py --repo /path/to/OSWorld-V2
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
import tempfile
import types
from pathlib import Path


def load_isolated_metric(repo: Path, mod_name: str):
    """Load a single metric module without importing unrelated optional GUI deps from __init__.py."""
    pkg_names = [
        "desktop_env",
        "desktop_env.evaluators",
        "desktop_env.evaluators.metrics",
    ]
    for pname in pkg_names:
        if pname not in sys.modules:
            pkg = types.ModuleType(pname)
            pkg.__path__ = [str(repo / Path(*pname.split(".")))]
            sys.modules[pname] = pkg
    if "desktop_env.evaluators.metrics.utils" not in sys.modules:
        utils_stub = types.ModuleType("desktop_env.evaluators.metrics.utils")
        utils_stub._match_record = lambda *a, **kw: False
        utils_stub._match_value_to_rule = lambda *a, **kw: False
        utils_stub.are_lists_equal = lambda a, b: a == b
        utils_stub.compare_urls = lambda a, b: a == b
        sys.modules["desktop_env.evaluators.metrics.utils"] = utils_stub
    # Stub unrelated optional document/fuzzy dependencies imported at top-level of general.py
    optional_stubs = {
        "lxml": {},
        "lxml.etree": {"_Element": object},
        "lxml.cssselect": {"CSSSelector": object},
        "pdfplumber": {},
        "yaml": {},
        "docx": {"Document": object},
        "rapidfuzz": {"fuzz": types.SimpleNamespace()},
    }
    stubbed_roots: set[str] = set()
    for opt_name, attrs in optional_stubs.items():
        root_pkg = opt_name.split(".")[0]
        if opt_name in sys.modules:
            continue
        if root_pkg not in stubbed_roots:
            if root_pkg in sys.modules or importlib.util.find_spec(root_pkg) is not None:
                continue
            stubbed_roots.add(root_pkg)
        stub = types.ModuleType(opt_name)
        for k, v in attrs.items():
            setattr(stub, k, v)
        sys.modules[opt_name] = stub
        if "." in opt_name:
            parent_name, child_name = opt_name.rsplit(".", 1)
            setattr(sys.modules[parent_name], child_name, stub)
    full_name = f"desktop_env.evaluators.metrics.{mod_name}"
    path = repo / "desktop_env" / "evaluators" / "metrics" / f"{mod_name}.py"
    spec = importlib.util.spec_from_file_location(full_name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[full_name] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Path to cloned xlang-ai/OSWorld-V2")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()

    # 1. OSW-01: check_thunderbird_folder inverted skip (`if mail.strip(): continue`)
    tb = load_isolated_metric(repo, "thunderbird")
    gen = load_isolated_metric(repo, "general")

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        pred = p / "pred.mbox"
        gold = p / "gold.mbox"
        pred.write_text("From - Mon Jan 1 00:00:00 2025\nSubject: COMPLETELY WRONG\n\nGarbage\n")
        gold.write_text("From - Mon Jan 1 00:00:00 2025\nSubject: EXPECTED INVOICE\n\nReal body\n")
        score = tb.check_thunderbird_folder(str(pred), str(gold))
        print(f"[OSW-01] check_thunderbird_folder(wrong_mbox, gold_mbox) = {score} (expected 0.0)")
        assert score == 1.0

    # 2. OSW-10: check_direct_json_object crashes on apostrophes and fails on ignore_list_order=True
    score_order = gen.check_direct_json_object(
        '{"items": ["b", "a"]}',
        {"expected": {"items": ["a", "b"], "ignore_list_order": True}},
    )
    print(f"[OSW-10a] check_direct_json_object with ignore_list_order=True -> {score_order} (expected 1.0)")
    assert score_order == 0.0

    try:
        gen.check_direct_json_object('{"name": "O\'Brien"}', {"expected": {"name": "O'Brien"}})
        raise AssertionError("Expected JSONDecodeError on apostrophe")
    except Exception as exc:
        print(f"[OSW-10b] valid JSON with apostrophe raised {type(exc).__name__}: {exc}")

    print("ALL OSWorld-V2 NON-SECURITY REPRODUCERS CONFIRMED (RED).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
