#!/usr/bin/env bash
# Run or inspect the existing Round 2 campaigns. No scientific changes.
set -euo pipefail
umask 077
cd "$HOME/PhenoAssistant"
MODE="${1:-run}"
BASE="data/_staging/external_source_metadata_v0.1"
AO="$BASE/releaf_instrument_audit_dev_v0.3"
BO="$BASE/releaf_acquisition_prior_baselines_v0.2"
NAME="pheno-instrument-v03"
if [[ "$MODE" == status ]]; then
    python3 - "$AO" "$BO" <<'PY'
import hashlib,json,sys
from pathlib import Path
for name, path in (("A: instrument audit",Path(sys.argv[1])/"score.json"),("B: acquisition baselines",Path(sys.argv[2])/"receipt.json")):
    print("\n=== "+name+" ===")
    if not path.is_file():
        print("Not complete")
        continue
    print("SHA256="+hashlib.sha256(path.read_bytes()).hexdigest())
    d=json.loads(path.read_text())
    if name.startswith("A:"):
        print(json.dumps({k:v for k,v in d.items() if k!="pairs"},indent=2))
    else:
        for quantity,r in d["results"].items():
            print(quantity)
            for method,s in r["stats"].items():
                print(method,"gain=",s["gain_vs_uniform"],"allocation=",s["allocation"])
            print("BEST NON-ORACLE:",r["best_nonoracle"],"ORACLE GATE:",r["oracle_gate_15pct"])
PY
    sacct -X --name="$NAME" --starttime=2026-12-03 --format=JobID,State,ExitCode,Elapsed || true
    shopt -s nullglob
    for f in logs/instrument-v03-*.log; do
        echo "=== $f ==="
        tail -n 20 "$f"
    done
    if [[ -f logs/acquisition-prior-baselines-v02.log ]]; then
        tail -n 10 logs/acquisition-prior-baselines-v02.log
    fi
    exit 0
fi
[[ "$MODE" == run ]] || { echo "Usage: $0 [run|status]" >&2; exit 2; }
R="data/_staging/phenoguard_round2_preflight_v0.1/receipt.json"
printf '%s  %s\n' a6eb152678ec40f676518c71a3be48c0281d767c5678d2ced4bd576e139cc749 "$R" | sha256sum -c -
A="scripts/research/phenoguard_instrument_audit_dev_v03.py"
B="scripts/research/phenoguard_acquisition_prior_baselines_v02.py"
install_pinned() {
    local commit="$1" path="$2"
    if [[ -e "$path" ]]; then
        git show "$commit:$path" | cmp - "$path"
    else
        local tmp
        tmp=$(mktemp "${path}.XXXXXX")
        if ! git show "$commit:$path" > "$tmp"; then
            rm -f "$tmp"
            return 1
        fi
        mv "$tmp" "$path"
    fi
}
install_pinned d65b3585ff98e8327374fa1b82a28b93c6faebfb "$A"
install_pinned acffecd2024b98868fcba8121699efc2cec13fb5 "$B"
GPU_PY="$HOME/.local/envs/phenoguard-releaf-v01/bin/python"
CPU_PY="$HOME/p01/envs/p01-v2-vlm/bin/python"
unset OPENROUTER_API_KEY OPENAI_API_KEY HF_TOKEN WANDB_API_KEY CUDA_VISIBLE_DEVICES
export HF_HUB_OFFLINE=1 YOLO_OFFLINE=true HF_HUB_DISABLE_IMPLICIT_TOKEN=1
mkdir -p logs
"$GPU_PY" -m py_compile "$A"
"$CPU_PY" -m py_compile "$B"
"$GPU_PY" "$A" selftest
ACTIVE=$(squeue -h -u "$USER" -n "$NAME" -o '%i')
if [[ -f "$AO/score.json" ]]; then
    echo "GPU score exists; preserving it."
elif [[ -n "$ACTIVE" ]]; then
    printf 'GPU job already active: %s\n' "$ACTIVE"
elif [[ -e "$AO" ]]; then
    echo "GPU output already exists but is incomplete; preserving for diagnosis."
else
    PART=$(sacct -X -n -j 65638 --format=Partition | awk 'NF && !p {p=$1} END {print p}')
    [[ -n "$PART" ]]
    JOB=$(sbatch --parsable --job-name="$NAME" --partition="$PART" --gres=gpu:1 --cpus-per-task=4 --mem=16G --time=02:00:00 --output="$PWD/logs/instrument-v03-%j.log" --wrap="cd '$PWD' && '$GPU_PY' -u '$A' infer && '$GPU_PY' -u '$A' score")
    echo "INSTRUMENT_AUDIT_JOB=$JOB"
fi
if [[ -f "$BO/receipt.json" ]]; then
    echo "CPU receipt exists; preserving it."
elif [[ -e "$BO" ]]; then
    echo "CPU output already exists but is incomplete; preserving for diagnosis."
else
    CUDA_VISIBLE_DEVICES="" "$CPU_PY" -u "$B" 2>&1 | tee logs/acquisition-prior-baselines-v02.log
fi
squeue -u "$USER"
