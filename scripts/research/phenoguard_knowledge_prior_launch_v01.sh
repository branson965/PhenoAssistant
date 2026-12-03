#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$HOME/PhenoAssistant"
MODE="${1:-run}"
OUT="data/_staging/external_source_metadata_v0.1/releaf_knowledge_prior_dev_v0.1"
NAME="pheno-knowledge-v01"
if [[ "$MODE" == status ]]; then
    sacct -X --name="$NAME" --starttime=2026-12-03 --format=JobID,State,ExitCode,Elapsed || true
    if [[ -f "$OUT/score.json" ]]; then
        cat "$OUT/score.json"
        sha256sum "$OUT/score.json"
    else
        shopt -s nullglob
        for f in logs/knowledge-prior-*.log; do tail -n 30 "$f"; done
    fi
    exit 0
fi
[[ "$MODE" == run ]]
P="scripts/research/phenoguard_knowledge_prior_dev_v01.py"
COMMIT=c6e57cef7723f636cd2283a98bd7496a75e17e32
R="data/_staging/external_source_metadata_v0.1/releaf_acquisition_prior_baselines_v0.2/receipt.json"
printf '%s  %s\n' 34d3c234dcc86a8c2ee01c846e84fc21f452fe419a72b7e997b617a86a1dcbee "$R" | sha256sum -c -
if [[ -e "$P" ]]; then
    git show "$COMMIT:$P" | cmp - "$P"
else
    TMP=$(mktemp "$P.XXXXXX")
    git show "$COMMIT:$P" > "$TMP"
    mv "$TMP" "$P"
fi
PY="$HOME/p01/envs/p01-v2-vlm/bin/python"
unset OPENROUTER_API_KEY OPENAI_API_KEY HF_TOKEN WANDB_API_KEY CUDA_VISIBLE_DEVICES
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1
mkdir -p logs
"$PY" -m py_compile "$P"
"$PY" "$P" selftest
if [[ -e "$OUT" ]]; then echo "Existing output preserved. Use status."; exit 0; fi
ACTIVE=$(squeue -h -u "$USER" -n "$NAME" -o '%i')
if [[ -n "$ACTIVE" ]]; then echo "Already active: $ACTIVE"; exit 0; fi
PART=$(sacct -X -n -j 65930 --format=Partition | awk 'NF && !p {p=$1} END {print p}')
[[ -n "$PART" ]]
JOB=$(sbatch --parsable --job-name="$NAME" --partition="$PART" --gres=gpu:1 --cpus-per-task=4 --mem=24G --time=01:00:00 --output="$PWD/logs/knowledge-prior-%j.log" --wrap="cd '$PWD' && '$PY' -u '$P' infer && '$PY' -u '$P' score")
echo "KNOWLEDGE_PRIOR_JOB=$JOB"
