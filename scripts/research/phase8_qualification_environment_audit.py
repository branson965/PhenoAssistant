"""Separate current qualification environment verification from historical v0.3 replay.
No provider access, no package modifications, no historical lock replacement.
"""
from __future__ import annotations
import hashlib
import importlib.metadata as md
import json
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from scripts.research import prepare_phase8_runtime_v03 as historical
from scripts.research import phase8_prepare_release_review as review

PACKET=review.STAGING/"phase8_release_review_packet_v0.2.json"
PACKET_SHA="3bf6c26e35324cf48a5ee7f6a76fbbbbd37f794549eead4fbc23e9a7995d710a"
INVENTORY_SHA="500958915a8373cba64dfd446625b22bb1ab02bd1e58cb0cb34489b9cedb3911"

def audit():
    if Path(sys.prefix).name!="phenoassistant-phase8-qualification":
        raise ValueError("incorrect qualification interpreter")
    if review.sha(PACKET)!=PACKET_SHA: raise ValueError("prior release packet changed")
    p=json.loads(PACKET.read_text())
    if p["installed_package_inventory_sha256"]!=INVENTORY_SHA:
        raise ValueError("prior inventory mismatch")
    packages=sorted({(d.metadata["Name"].lower().replace("_","-"),d.version) for d in md.distributions()})
    observed=hashlib.sha256(json.dumps(packages,separators=(",",":")).encode()).hexdigest()
    if observed!=INVENTORY_SHA or json.loads(json.dumps(packages))!=p["installed_packages_name_version"]:
        raise ValueError("qualification package inventory changed")
    if sys.version.split()[0]!=p["python_version"]: raise ValueError("Python version changed")
    # Invoke the historical validator intact, with only its environment
    # probe redirected to the immutable historical lock in this process.
    # This verifies its non-environment invariants, NOT historical replay.
    from unittest.mock import patch
    locked=tuple(sorted(x.strip() for x in historical.PACKAGE_LOCK.read_text().splitlines() if x.strip()))
    with patch.object(historical,"pip_freeze",return_value=locked):
        historical.check_inputs()
    subprocess.run([sys.executable,"-m","pip","check"],check=True)
    return {"qualification_inventory_sha256":observed,"prior_packet_sha256":PACKET_SHA,
            "historical_non_environment_invariants_verified":True,
            "historical_exact_environment_reproduced":False,
            "scientific_execution_permitted":False}

if __name__=="__main__":
    print(json.dumps(audit(),indent=2))
    print("QUALIFICATION_ENVIRONMENT_AUDIT_PASS=true")
