# LLM-Judge Evaluation

This directory contains code for evaluating LLM-judges using the JuICE benchmark.
It supports two tasks: erroneous span detection and erroneous sentence classification.

## 1. Select models

Add the model IDs to be evaluated into [models.json](models.json), a JSON array shared by the inference runners and scoring scripts.
The current list contains the models evaluated in the paper's main experiments.
Every model ID must also appear in the appropriate model list in [utils/inference.py](utils/inference.py).

For API-based models, add your API key to [utils/info.json](utils/info.json) in the corresponding provider's `api_key` list. <br/>
※ Keep this file local: do not push it to a remote Git repository.


## 2. Run inference

Run the shell script for the task you want to evaluate:

```bash
# Span detection
bash run_span_detection.sh

# Sentence classification
bash run_sentence_classification.sh
```

Each shell script sequentially runs its corresponding `*_1_inference.py` script for every model in `models.json` and every prompt ID in its `PROMPTS` variable.
By default, both runners use the four base prompts for their task. Choose prompts from the [prompts](prompts/README.md) directory and update `PROMPTS` in the shell
script to run the variants.

You can also run inference for a single model and prompt directly, for example:

```bash
python llmjudge_span_detection_1_inference.py \
  --model google/gemma-4-31B-it \
  --prompt-id span_detection_0
```

The inference codes save LLM predictions to `--output-dir`, which defaults to `./outputs`.

## 3. Score results

The scoring scripts evaluate the models listed in `models.json`. Run the script for your task and pass the directory containing the inference result files as `--output-dir`:

```bash
# Span detection
python llmjudge_span_detection_2_analysis.py --output-dir ./outputs

# Sentence classification
python llmjudge_sentence_classification_2_analysis.py --output-dir ./outputs
```

For the span detection task, if you want to include scores for the 'guiding LLM-judges with thick taxonomy' experiments, first run inference with the guidance prompts described in the [prompt guide](prompts/README.md), then add `--guidance` when scoring:

```bash
python llmjudge_span_detection_2_analysis.py \
  --output-dir ./outputs \
  --guidance
```

The scoring codes print the scores and save a summary CSV in `--output-dir`.
