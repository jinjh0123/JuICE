#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

MODELS=$(python -c 'import json; print(" ".join(json.load(open("models.json", encoding="utf-8"))))')
PROMPTS='span_detection_0 span_detection_1 span_detection_2 span_detection_3'

for MODEL in $MODELS
do
    for PROMPT in $PROMPTS
    do
        python llmjudge_span_detection_1_inference.py \
            --model "$MODEL" --prompt-id "$PROMPT"
    done
done
