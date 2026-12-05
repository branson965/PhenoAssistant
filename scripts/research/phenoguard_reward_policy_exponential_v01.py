"""Exponential-rate development screen, protocol ddaddf8ff24247ea931cb736699e9d3ca2ffd129."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import scipy
from scipy.stats import beta, gamma, norm

N = 100_000
ALPHA = .05


def summary(x):
    m = float(np.mean(x))
    se = float(np.std(x, ddof=1) / np.sqrt(len(x)))
    return {"mean": m, "mc95": [m - 1.96 * se, m + 1.96 * se]}


def z(p):
    return np.minimum(norm.ppf(1 - np.clip(p, 1e-300, 1 - 1e-10) / 2), 5)


def cell(n, delta):
    k = (n + 1) // 2
    rate = np.exp(delta / np.sqrt(n))
    q = beta.ppf([ALPHA / 2, 1 - ALPHA / 2], k, k)
    med_alt = -np.expm1(rate * np.log1p(-q))
    ac = float(beta.cdf(med_alt[0], k, k) + beta.sf(med_alt[1], k, k))
    gq = gamma.ppf([ALPHA / 2, 1 - ALPHA / 2], n)
    ae = float(gamma.cdf(rate * gq[0], n) + gamma.sf(rate * gq[1], n))
    rng = np.random.default_rng(np.random.SeedSequence([20261204, 86, n, delta + 3]))
    cs, es, rc, re, gaps, swaps, effects = [], [], [], [], [], [], []
    for _ in range(N // 5000):
        x = rng.exponential(1 / rate, (5000, n))
        med = np.partition(x, k - 1, axis=1)[:, k - 1]
        u = -np.expm1(-med)
        pc = 2 * np.minimum(beta.cdf(u, k, k), beta.sf(u, k, k))
        total = x.sum(axis=1)
        pe = 2 * np.minimum(gamma.cdf(total, n), gamma.sf(total, n))
        dc, de = pc <= ALPHA, pe <= ALPHA
        cc, ce = (dc == (delta != 0)).astype(float), (de == (delta != 0)).astype(float)
        match = np.exp(-np.abs(z(pc) - z(pe)))
        a, b = .9 + .1 * cc, .9 * match + .1 * ce
        cs.append(dc); es.append(de); rc.append(a); re.append(b)
        gaps.append(a - b); swaps.append(.9 * (match - 1) + .1 * (cc - ce))
        effects.append(cc - ce)
    c, e, r_c, r_e, g, sw, eff = map(np.concatenate, (cs, es, rc, re, gaps, swaps, effects))
    return {"n": n, "delta": delta, "rate": float(rate), "datasets": N,
            "analytic_median": ac, "analytic_sum": ae, "observed_median": float(c.mean()),
            "observed_sum": float(e.mean()), "reward_c": float(r_c.mean()), "reward_e": float(r_e.mean()),
            "reward_gap_c_minus_e": summary(g), "swap_gap_c_minus_e": summary(sw),
            "effect_only_gap_c_minus_e": summary(eff)}


def main():
    out = Path(sys.argv[1])
    if out.exists():
        raise FileExistsError(out)
    rows = [cell(n, d) for n in (21, 51, 101) for d in range(-3, 4)]
    p = next(x for x in rows if (x['n'], x['delta']) == (51, 2))
    q = next(x for x in rows if (x['n'], x['delta']) == (51, 0))
    gates = {"power_gap": p['analytic_sum'] - p['analytic_median'] > .05,
             "reward_gap": p['reward_gap_c_minus_e']['mc95'][0] > .05,
             "reference_swap": p['swap_gap_c_minus_e']['mean'] < 0,
             "observed_size": max(abs(q[k] - .05) for k in ('observed_median', 'observed_sum')) <= .003,
             "exact_size": all(max(abs(x[k] - .05) for k in ('analytic_median', 'analytic_sum')) <= 1e-10 for x in rows if x['delta'] == 0)}
    receipt = {"scope": "CONSTRUCTED_EXPONENTIAL_RATE_DEVELOPMENT_SCREEN",
               "protocol": "ddaddf8ff24247ea931cb736699e9d3ca2ffd129",
               "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "python": sys.version, "numpy": np.__version__, "scipy": scipy.__version__,
               "gates": gates, "screen_pass": all(gates.values()), "rows": rows}
    with out.open('x') as f:
        json.dump(receipt, f, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps({"primary": p, "null": q, "gates": gates, "screen_pass": receipt['screen_pass']}, indent=2))
    print('RECEIPT_SHA256=' + hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
