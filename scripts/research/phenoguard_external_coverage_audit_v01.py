"""Sprint 76: post-coverage-failure diagnostic, not a ranking experiment.

Frozen v0.1 failed coverage on 2026-12-04 (208/810 neutral rows).
Do not relax its threshold or replace its receipt. This post-hoc audit
counts denominators and judge verdicts only; no conclusion labels,
p-values, protected P-Bench data, new model calls, or external code.
"""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/_staging/agentic_forking_results.csv"
PREV = ROOT / "data/_staging/phenoguard_external_reference_sensitivity_v0.1/receipt.json"
OUT = ROOT / "data/_staging/phenoguard_external_coverage_audit_v0.1"
DATA_SHA = "b29b60804252c3627bb5394f8f29e870c35c3be06b7594146c079742c95c91f2"
PREV_SHA = "36db64e402aa1776d1730907c28fc2313fd2e61c3d9a67ffde38fa26a8f39ab9"

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def summarize(counts, eligible):
    n = sum(counts.values())
    need(counts.get("compliant", 0) == eligible, "eligibility mismatch")
    return {"neutral_rows": n, "judge_compliant": eligible,
            "verdict_counts": dict(sorted(counts.items())),
            "retention_fraction": eligible / n if n else None,
            "frozen_minimum_10_met": eligible >= 10}

def selftest():
    r = summarize(Counter({"compliant": 10, "other": 30}), 10)
    need(r["retention_fraction"] == .25 and r["frozen_minimum_10_met"], "fixture")
    need(summarize(Counter(), 0)["retention_fraction"] is None, "empty fixture")
    try:
        summarize(Counter({"compliant": 1}), 2)
    except ValueError:
        return
    raise ValueError("mismatch fixture")

def main():
    os.umask(0o077)
    selftest()
    need(not OUT.exists(), "preserve previous coverage audit")
    need(sha(DATA) == DATA_SHA and sha(PREV) == PREV_SHA, "input digest mismatch")
    prev = json.loads(PREV.read_text())
    need(prev["coverage_gate_pass"] is False and prev["analysis"] is None, "prior gate changed")
    need(prev["minimum_cell_size"] == 10, "threshold changed")
    sizes = prev["cell_sizes"]
    counts = {(m,d): Counter() for m in sizes for d in sizes[m]}
    rows = neutral = 0
    seen = set()
    with DATA.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        need({"persona","model","dataset","timestamp","sonnet_verdict"} <= set(reader.fieldnames or []), "schema")
        for row in reader:
            rows += 1
            key = tuple(row[k] for k in ("persona","model","dataset","timestamp"))
            need(key not in seen, "duplicate run")
            seen.add(key)
            if row["persona"] != "standard":
                continue
            neutral += 1
            cell = row["model"], row["dataset"]
            need(cell in counts, "unexpected neutral cell")
            counts[cell][row["sonnet_verdict"].strip().casefold()] += 1
    need(rows == 4194 and neutral == 810, "inventory mismatch")
    result = {"scope": "POST_HOC_COVERAGE_ONLY",
              "source_receipt_sha256": PREV_SHA, "input_sha256": DATA_SHA,
              "runner_sha256": sha(Path(__file__)),
              "total_rows": rows, "neutral_rows": neutral,
              "cells": {m: {d: summarize(counts[m,d], n) for d,n in ds.items()}
                        for m,ds in sizes.items()},
              "model_totals": {m: summarize(sum((counts[m,d] for d in ds), Counter()), sum(ds.values()))
                               for m,ds in sizes.items()},
              "eligible": sum(sum(ds.values()) for ds in sizes.values()),
              "coverage_gate_pass": False, "ranking_analysis": None,
              "conclusion_fields_accessed": 0, "new_model_calls": 0,
              "limitations": ["Descriptive released-run retention, not scientific validity or causal judge bias.",
                              "No modification of v0.1 eligibility rules or claim of benchmark ranking."]}
    need(result["eligible"] == 208, "eligible count mismatch")
    OUT.mkdir(mode=0o700)
    p = OUT / "receipt.json"
    with p.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(result, indent=2))
    print("EXTERNAL_COVERAGE_AUDIT_SHA256=" + sha(p))

if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
        print("EXTERNAL_COVERAGE_SELFTEST_PASS=true")
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit("usage: script [selftest]")
