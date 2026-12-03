#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$HOME/PhenoAssistant"
MODE="${1:-run}"
P="scripts/research/phenoguard_assignment_binding_dev_v01.py"
COMMIT=1f1f661a69a8f72948a7a3793ebece8b9cbadd49
OUT="data/_staging/phenoguard_assignment_binding_dev_v0.1"
NAME="pheno-assignment-binding01"
PY="$HOME/p01/envs/p01-v2-vlm/bin/python"
mkdir -p logs
if [[ "$MODE" == status ]]; then
    sacct -X --name="$NAME" --starttime=2026-12-03 --format=JobID,State,ExitCode,Elapsed || true
    if [[ -f "$OUT/score.json" ]]; then
        "$PY" - "$OUT/score.json" <<'PY'
import sys,json
with open(sys.argv[1]) as f:r=json.load(f)
r["results"]={k:{a:b for a,b in v.items() if a!="rows"} for k,v in r["results"].items()}
print(json.dumps(r,indent=2))
PY
        sha256sum "$OUT/score.json"
    else
        shopt -s nullglob
        for f in logs/assignment-binding01-*.log; do tail -n 24 "$f"; done
    fi
    exit 0
fi
[[ "$MODE" == run ]]
if [[ -e "$P" ]]; then
    git show "$COMMIT:$P" | cmp - "$P"
else
    T=$(mktemp "$P.XXXXXX")
    git show "$COMMIT:$P" > "$T"
    mv "$T" "$P"
fi
unset HF_TOKEN OPENAI_API_KEY OPENROUTER_API_KEY WANDB_API_KEY CUDA_VISIBLE_DEVICES
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$PY" -m py_compile "$P"
"$PY" "$P" selftest
if [[ ! -e "$OUT" ]]; then
    "$PY" -u "$P" stage 2>&1 | tee logs/assignment-binding01-stage.log
elif [[ ! -f "$OUT/stage.json" ]]; then
    echo "Incomplete staging preserved; inspect logs."
    exit 1
fi
if [[ -f "$OUT/score.json" ]]; then echo "Existing score preserved."; exit 0; fi
ACTIVE=$(squeue -h -u "$USER" -n "$NAME" -o '%i')
if [[ -n "$ACTIVE" ]]; then echo "Already active: $ACTIVE"; exit 0; fi
if [[ -f "$OUT/inference.json" ]]; then
    "$PY" -u "$P" score
    exit 0
elif [[ -e "$OUT/attempts.jsonl" ]]; then
    echo "Incomplete inference preserved; inspect logs."
    exit 1
fi
PART=$(sacct -X -n -j 65930 --format=Partition | awk 'NF && !p {p=$1} END {print p}')
[[ -n "$PART" ]]
JOB=$(sbatch --parsable --job-name="$NAME" --partition="$PART" --gres=gpu:1 --cpus-per-task=4 --mem=16G --time=02:00:00 --output="$PWD/logs/assignment-binding01-%j.log" --wrap="cd '$PWD' && '$PY' -u '$P' infer && '$PY' -u '$P' score")
echo "ASSIGNMENT_BINDING_JOB=$JOB"
