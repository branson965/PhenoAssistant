#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$HOME/PhenoAssistant"
MODE="${1:-run}"
P="scripts/research/phenoguard_sorghum_multiview_dev_v01.py"
COMMIT=6f9ddfcdd509d83a6f119d027b5a73409089d68f
OUT="data/_staging/phenoguard_sorghum_multiview_dev_v0.1"
NAME="pheno-sorghum-mv01"
if [[ "$MODE" == status ]]; then
    sacct -X --name="$NAME" --starttime=2026-12-03 --format=JobID,State,ExitCode,Elapsed || true
    if [[ -f "$OUT/score.json" ]]; then
        cat "$OUT/score.json"
        sha256sum "$OUT/score.json"
    else
        shopt -s nullglob
        for f in logs/sorghum-mv01-*.log; do tail -n 30 "$f"; done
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
PY="$HOME/p01/envs/p01-v2-vlm/bin/python"
unset HF_TOKEN OPENAI_API_KEY OPENROUTER_API_KEY WANDB_API_KEY CUDA_VISIBLE_DEVICES
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1
mkdir -p logs
"$PY" -m py_compile "$P"
"$PY" "$P" selftest
if [[ ! -e "$OUT" ]]; then
    "$PY" -u "$P" stage 2>&1 | tee logs/sorghum-mv01-stage.log
elif [[ ! -f "$OUT/stage.json" ]]; then
    echo "Incomplete staging preserved; inspect logs/sorghum-mv01-stage.log."
    exit 1
fi
if [[ -f "$OUT/score.json" ]]; then echo "Existing score preserved."; exit 0; fi
ACTIVE=$(squeue -h -u "$USER" -n "$NAME" -o '%i')
if [[ -n "$ACTIVE" ]]; then echo "Already active: $ACTIVE"; exit 0; fi
if [[ -f "$OUT/predictions.json" ]]; then
    "$PY" -u "$P" score
    exit 0
fi
PART=$(sacct -X -n -j 66161 --format=Partition | awk 'NF && !p {p=$1} END {print p}')
[[ -n "$PART" ]]
JOB=$(sbatch --parsable --job-name="$NAME" --partition="$PART" --gres=gpu:1 --cpus-per-task=4 --mem=16G --time=02:00:00 --output="$PWD/logs/sorghum-mv01-%j.log" --wrap="cd '$PWD' && '$PY' -u '$P' train && '$PY' -u '$P' score")
echo "SORGHUM_MULTIVIEW_JOB=$JOB"
