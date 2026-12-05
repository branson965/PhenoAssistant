"""Assemble the next private prospective review packet, not an approval.
Preserves v0.2, independent review sheets, and both unset trust pins.
No provider calls, GPU calls, or outcomes. Prior checkpoint receipt is
bound as historical evidence; reverify actual checkpoints at final release.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from scripts.research import phase8_prepare_release_review as review
from scripts.research.phase8_qualification_environment_audit import audit, PACKET, PACKET_SHA
from scripts.research.phase8_request_budget_guard import MAX_REQUEST_BYTES, MIN_TRIAL_RESERVE_USD, PLANNING_INPUT_TOKENS
from scripts.research.phase8_condition_rehearsal import C3,C4,C8
from scripts.research.phase8_image_fixture_registry import TRUSTED_REVIEWED_FIXTURE_REGISTRY_SHA256
from phenoassistant_mcp.scientific_inference_v1 import TRUSTED_APPROVED_RUNTIME_SHA256

OUT=review.STAGING/"phase8_release_review_packet_v0.3.json"
CHECKPOINT=review.STAGING/"phase8_release_review_checkpoint_receipt_v0.2.json"
CHECKPOINT_SHA="4346a52badeb67aa6ee41ea15cea455231dc17b70d5be4437a608b293e94fed3"
TESTED="1d0f15ec784188bba8d403cf7042be8c06c3a906"
ALLOWED_DIFF={str(Path(__file__).relative_to(ROOT)), "docs/research/PHENOGUARD_SUPERVISOR_VIABILITY_BRIEF_20261126.md"}

def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args],text=True).strip()

def main():
    os.umask(0o077)
    if os.environ.get("OPENROUTER_API_KEY"): raise ValueError("remove provider credential")
    if OUT.exists(): raise FileExistsError("preserve existing packet")
    if git("status","--porcelain","--untracked-files=no"): raise ValueError("tracked source dirty")
    if set(git("diff","--name-only",TESTED,"HEAD").splitlines())-ALLOWED_DIFF:
        raise ValueError("source changed since regression evidence")
    if TRUSTED_REVIEWED_FIXTURE_REGISTRY_SHA256 is not None or TRUSTED_APPROVED_RUNTIME_SHA256 is not None:
        raise ValueError("unexpected trust pin")
    env=audit()
    prior=json.loads(PACKET.read_text())
    if review.sha(CHECKPOINT)!=CHECKPOINT_SHA: raise ValueError("checkpoint receipt drift")
    checkpoint=json.loads(CHECKPOINT.read_text())
    if checkpoint["refreshed_packet_sha256"]!=PACKET_SHA: raise ValueError("checkpoint receipt mismatch")
    matrix,historic=review.load_verified_controls()
    count,freeze=review.verify_manifest()
    if (count,freeze)!=(prior["method_freeze_file_count"],prior["method_freeze_sha256"]):
        raise ValueError("method drift")
    for field,p in (("fixture_candidate_sha256",review.CANDIDATE),("image_worksheet_sha256",review.IMAGE_CSV),
                    ("scenario_worksheet_sha256",review.SCENARIO_CSV),("contact_sheet_sha256",review.STAGING/"phase8_private_fixture_contact_sheet.png")):
        if review.sha(p)!=prior[field]: raise ValueError("prior private review evidence changed: "+field)
    if review.REVIEWED.exists(): raise ValueError("unexpected independently reviewed candidate; inspect separately")
    paths=git("ls-files","functions","utils","phenoassistant_maf","phenoassistant_mcp","research/phenoguard","scripts/research","scripts/gpu","model_zoo.json","experiments/ijcai2027","tests/research").splitlines()
    source={p:review.sha(ROOT/p) for p in paths if p.endswith((".py",".json",".lock",".txt"))}
    staging=review.STAGING
    evidence=[staging/"researcher_review_20261128"/"arabidopsis_acquisition_receipt.json",
              staging/"researcher_review_20261128"/"zenodo_version_source.json",
              staging/"researcher_review_20261128"/"datacite_version_source.json",
              staging/"potato_cross_capability_pilot_v0.1"/"source_record.json",
              staging/"maize_wholeplant_1002675_v3"/"acquisition_receipt.json"]
    ara=json.loads(evidence[0].read_text())
    if ara["doi"]!="10.5281/zenodo.18940283" or ara["license"]!="cc-by-nc-sa-4.0" or ara["archive_md5_verified"] is not True or len(ara["images"])!=3:
        raise ValueError("unexpected Arabidopsis receipt")
    packet=dict(prior)
    packet.update(schema="phase8-release-review-packet-v0.3",created_utc=datetime.now(timezone.utc).isoformat(),
                  source_commit=git("rev-parse","HEAD"),source_sha256=source,prior_packet_sha256=PACKET_SHA,
                  prior_checkpoint_receipt_sha256=CHECKPOINT_SHA,environment_audit=env,
                  researcher_reported_regression={"tested_commit":TESTED,"passed":308,"deselected":88,"historical_environment_test_excluded":1,
                    "historical_exact_environment_reproduced":False,"provider_calls":0,"evidence_scope":"researcher-reported Plato terminal output"},
                  researcher_review={"preliminary_scenario_agreement":12,"independent_approval":0,
                    "original_fixture_integrity_reported":9,"source_or_receipt_bindings_reported":9,
                    "full_maize_archive_md5_verified":False,
                    "provenance_evidence_sha256":{str(p.relative_to(ROOT)):review.sha(p) for p in evidence}})
    packet["proposed_qualification_controls"].update(
        per_trial_worst_case_reserve_usd=MIN_TRIAL_RESERVE_USD,
        reserve_is_verified_worst_case=False,
        reserve_note="Planning assumption; serialized bytes are not exact provider prompt tokens; measured reconciliation and dedicated external cap required",
        max_request_bytes=MAX_REQUEST_BYTES,planning_input_tokens=PLANNING_INPUT_TOKENS,
        max_http_requests_by_condition={C3:2,C4:3,C8:2},max_output_tokens=2048,
        request_budget_guard_sha256=source["scripts/research/phase8_request_budget_guard.py"],
        runner_sha256=source["scripts/research/phase8_native_qualification_runner_candidate.py"],
        qualification_scorer_sha256=source["scripts/research/phase8_score_qualification_v1.py"],
        external_key_spend_cap_verified=False)
    packet["review_requirements"].append("Review provider route pricing, actual request shape and reserve; dedicated USD 8 non-resetting key evidence is outstanding. Reverify checkpoint bytes at final release.")
    packet["scientific_execution_permitted"]=False
    packet["independent_approval_granted"]=False
    review.write_exclusive(OUT,packet)
    print("RELEASE_REVIEW_PACKET_V03="+str(OUT.relative_to(ROOT)))
    print("RELEASE_REVIEW_PACKET_V03_SHA256="+review.sha(OUT))
    print("SOURCE_COMMIT="+packet["source_commit"])
    print("PACKAGE_INVENTORY_SHA256="+packet["installed_package_inventory_sha256"])
    print("INDEPENDENT_APPROVAL_GRANTED=false")
    print("SCIENTIFIC_EXECUTION_PERMITTED=false")

if __name__=="__main__": main()
