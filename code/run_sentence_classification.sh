#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

MODELS=$(python -c 'import json; print(" ".join(json.load(open("models.json", encoding="utf-8"))))')
PROMPTS='sentence_classification_0 sentence_classification_1 sentence_classification_2 sentence_classification_3'

for MODEL in $MODELS
do
    for PROMPT in $PROMPTS
    do
        python llmjudge_sentence_classification_1_inference.py \
            --model "$MODEL" --prompt-id "$PROMPT"
    done
done
