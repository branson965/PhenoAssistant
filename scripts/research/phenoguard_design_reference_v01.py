"""Exact reference for the proposed finite-design ambiguity protocol.
Engineering/math reference only: no model, source outcomes, hidden gold, or release.
Uniform independent within-stratum assignment; fixed two-arm quotas; integer outcomes.
This is a conventional counting algorithm, not a claimed novel method.
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from math import comb, prod
from pathlib import Path
import hashlib
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/_staging/phenoguard_design_reference_v0.1"
STATE_CAP = 200_000
OP_CAP = 5_000_000
ENUM_CAP = 200_000

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def validate(y, z, strata):
    n = len(y)
    need(2 <= n <= 256 and len(z) == n, "unsupported unit count")
    need(all(type(v) is int for v in y), "integer outcomes required; no implicit rounding")
    need(all(type(v) is int and v in (0, 1) for v in z), "two-arm assignments required")
    need(0 < sum(z) < n, "both treatment arms required")
    need(bool(strata), "empty design")
    ids = [i for ix, k in strata for i in ix]
    need(all(type(i) is int for i in ids) and sorted(ids) == list(range(n)), "strata must partition measured assignment units")
    for ix, k in strata:
        need(bool(ix) and type(k) is int and 0 <= k <= len(ix), "invalid quota")
        need(sum(z[i] for i in ix) == k, "observed assignment outside candidate support")

def statistic(n, k, total, treated):
    # Integer numerator of absolute difference in means; denominator k*(n-k)
    # is constant under all candidates containing the observed assignment.
    return abs(n * treated - k * total)

def enumerate_exact(y, z, strata):
    validate(y, z, strata)
    den = prod(comb(len(ix), k) for ix, k in strata)
    need(den <= ENUM_CAP, "enumeration resource limit")
    n, k, total = len(y), sum(z), sum(y)
    obs = statistic(n, k, total, sum(v*a for v,a in zip(y,z)))
    tails = 0
    counts = 0
    choices = [tuple(combinations(ix,q)) for ix,q in strata]
    for groups in product(*choices):
        s = sum(y[i] for g in groups for i in g)
        tails += statistic(n,k,total,s) >= obs
        counts += 1
    need(counts == den, "support count mismatch")
    return tails, den

def count_exact(y, z, strata):
    validate(y, z, strata)
    n,k,total = len(y),sum(z),sum(y)
    obs = statistic(n,k,total,sum(v*a for v,a in zip(y,z)))
    combined = Counter({0:1})
    operations = 0
    for ix,q in strata:
        table = [Counter() for _ in range(q+1)]
        table[0][0] = 1
        for j,i in enumerate(ix,1):
            for t in range(min(q,j),0,-1):
                operations += len(table[t-1])
                need(operations <= OP_CAP, "counting resource limit")
                for s,c in table[t-1].items():
                    table[t][s+y[i]] += c
                    need(len(table[t]) <= STATE_CAP, "state cap")
        need(sum(table[q].values()) == comb(len(ix),q), "within-stratum count mismatch")
        operations += len(combined)*len(table[q])
        need(operations <= OP_CAP, "convolution resource limit")
        new = Counter()
        for a,ca in combined.items():
            for b,cb in table[q].items():
                new[a+b] += ca*cb
                need(len(new) <= STATE_CAP, "state cap")
        combined = new
    den = prod(comb(len(ix),q) for ix,q in strata)
    need(sum(combined.values()) == den, "joint support mismatch")
    tails = sum(c for s,c in combined.items() if statistic(n,k,total,s)>=obs)
    return tails,den

def decision(pvalues, exhaustive, alpha=Fraction(1,20)):
    # A nonempty set is not proof that all compatible designs were included.
    # exhaustive is an explicit stipulated input, not inferred or certified here.
    if exhaustive is not True or not pvalues:
        return "UNKNOWN_SCOPE"
    need(isinstance(alpha,Fraction) and 0<alpha<1,"invalid alpha")
    need(all(isinstance(p,Fraction) and 0<=p<=1 for p in pvalues),"invalid p-value")
    if max(pvalues) <= alpha:
        return "ALL_REJECT"
    if min(pvalues) > alpha:
        return "ALL_FAIL_TO_REJECT"
    return "DESIGN_DEPENDENT"

WITNESSES = (
    ((13,8,5,-1,2,-6,5,0,11,10,4,-7,-4,-9,-5,-3),2208,6,"DESIGN_DEPENDENT"),
    ((-2,-17,8,9,12,-3,3,-5,-5,-5,1,2,-4,-14,-3,0),2286,32,"ALL_FAIL_TO_REJECT"),
    ((2,9,-2,11,-7,3,6,14,6,10,6,11,-12,-3,0,7),302,2,"ALL_REJECT"),
    ((3,14,-9,3,6,5,-3,7,4,3,4,3,-10,6,3,15),342,16,"DESIGN_DEPENDENT"),
)

def selftest():
    import random
    z = tuple(1-i%2 for i in range(16))
    whole = [(tuple(range(16)),8)]
    blocked = [(tuple(range(i,i+2)),1) for i in range(0,16,2)]
    witnesses = []
    for y,a,b,want in WITNESSES:
        results = []
        for design,expected in ((whole,(a,12870)),(blocked,(b,256))):
            e=enumerate_exact(y,z,design)
            c=count_exact(y,z,design)
            need(e==c==expected,"witness drift")
            # Affine transforms and treatment-label complement preserve two-sided test.
            need(count_exact(tuple(3*v+11 for v in y),z,design)==c,"affine invariance")
            need(count_exact(y,tuple(1-v for v in z),[(ix,len(ix)-q) for ix,q in design])==c,"label complement")
            # Reverse row order and remap indices consistently.
            rev=[(tuple(15-i for i in ix),q) for ix,q in design]
            need(count_exact(y[::-1],z[::-1],rev)==c,"row order invariance")
            results.append(c)
        need(decision([Fraction(*p) for p in results],True)==want,"decision oracle")
        witnesses.append({"complete":results[0],"blocked":results[1],"decision":want})
    rng = random.Random(20261203)
    for j in range(64):
        # Synthetic arithmetic tests, including ties and unequal group sizes.
        y=tuple(rng.randrange(-5,6) for _ in range(8))
        z=tuple(int(i in (0,2,3)) for i in range(8))
        d=[(tuple(range(4)),3),(tuple(range(4,8)),0)] if j%2 else [(tuple(range(8)),3)]
        need(count_exact(y,z,d)==enumerate_exact(y,z,d),"count vs enumeration mismatch")
    for y,z,d in (
        ((1,2),(1,0),[((0,0),1)]),
        ((1,2),(1,0),[((0,),0),((1,),1)]),
        ((1,2),(1,0),[]),
        ((1.0,2),(1,0),[((0,1),1)]),
    ):
        try:
            count_exact(y,z,d)
        except ValueError:
            pass
        else:
            raise ValueError("invalid fixture accepted")
    need(decision([Fraction(1,100)],False)=="UNKNOWN_SCOPE","scope must fail closed")
    need(decision([],True)=="UNKNOWN_SCOPE","empty design scope")
    need(decision([Fraction(1,20)],True)=="ALL_REJECT","boundary at alpha")
    return {"witnesses":witnesses,"counting_enumeration_agreement":72,
            "metamorphic_checks":24,"invalid_input_checks":4,"decision_boundary_checks":3}

def main():
    os.umask(0o077)
    result=selftest()
    need(not OUT.exists(),"preserve existing reference receipt")
    OUT.mkdir(mode=0o700)
    receipt={"scope":"SYNTHETIC_REFERENCE_ENGINEERING_ONLY",
             "script_sha256":sha(Path(__file__)),"results":result,
             "new_model_calls":0,"source_payload_reads":0,"protected_payload_reads":0,
             "independent_study_count":0,"novelty_established":False,
             "evaluation_release_authorised":False,
             "limitations":["Exact for the stipulated uniform independent fixed-quota strata only.",
             "Measured units must already be validated assignment units; no biological unit mapping is inferred.",
             "Two implementations share the same mathematical statistic and fixtures; not independent human validation.",
             "Integer outcomes and resource caps restrict applicability; no automatic approximation or rounding.",
             "All-reject validity depends on true-design inclusion, prespecified hypothesis and valid design-specific tests."]}
    p=OUT/"receipt.json"
    with p.open("x") as f:
        json.dump(receipt,f,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(receipt,indent=2))
    print("DESIGN_REFERENCE_RECEIPT_SHA256="+sha(p))

if __name__=="__main__":
    if sys.argv[1:]==["selftest"]:
        print(json.dumps(selftest(),indent=2))
    else:
        need(not sys.argv[1:],"unsupported argument")
        main()
