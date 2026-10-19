# Data Construction Prompts

During the construction of the JuICE benchmark, the LLM responses to the queries were generated using the prompt in [prompt_span_detection_0.txt](prompt_span_detection_0.txt).

The `prompt_data_*.txt` files contain the prompts used for post-processing. They support "refinement and aggregation" and "classification based on the thick error taxonomy."


# Evaluation Prompts

The `prompt_span_detection_*.txt` and `prompt_sentence_classification_*.txt` files contain prompt templates for evaluating LLM-judges on JuICE through span detection and sentence classification, respectively. See the [evaluation guide](../README.md) for model configuration, inference, and scoring.

## Select a Prompt

Pass a prompt ID to the corresponding inference script with `--prompt-id`. The ID is the template filename without the `prompt_` prefix or `.txt` extension: for example, `span_detection_0` loads `prompt_span_detection_0.txt`.


## Span Detection

The `prompt_span_detection_*.txt` prompts identify erroneous spans in a target paragraph using the query and full response as context. Each family provides four variants, with `N` replaced by `0`, `1`, `2`, or `3`.

| Prompt ID | Description |
| --- | --- |
| `span_detection_N` | Base evaluation prompts |
| `span_detection_thin_ex_N` | Guidance with only thin examples |
| `span_detection_thick_ex_N` | Guidance with taxonomy examples |
| `span_detection_thick_def_N` | Guidance with taxonomy definitions |
| `span_detection_thick_def_thick_ex_N` | Guidance with taxonomy definitions and examples |

Variants `0` and `1` request a JSON array of objects containing `span`, `reason`, and `error_type`. Variant `2` requests a list of span strings. Variant `3` requests a JSON array of objects containing `span` and `reason`.

To evaluate a guidance prompt, include its ID in the `PROMPTS` list in [run_span_detection.sh](../run_span_detection.sh) or pass it directly to `--prompt-id`. After generating the outputs, add `--guidance` to the span detection scoring command to include these prompt families. The scoring program uses `prompt_span_detection_ex_N_query_ids.csv` to exclude queries used as examples (demonstrations).

## Sentence Classification

The `prompt_sentence_classification_*.txt` prompts assess a target sentence in the context of the query and full response, returning `True` if it contains a cultural or linguistic error and `False` otherwise.
