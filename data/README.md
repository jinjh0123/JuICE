# JuICE

This directory contains the JuICE dataset for evaluating LLM judges on identifying cultural errors. 
The dataset covers 7,470 span-level error annotations in 1,050 query-response pairs from the United States, South Korea, Indonesia, and Bangladesh, with responses in English, Korean, Indonesian, and Bengali.

🤗 HuggingFace Datasets: [uilab/JuICE](https://huggingface.co/datasets/uilab/JuICE)

## Datasets

* [JuICE.json](JuICE.json): Query-response pairs with span-level error annotations organized into error groups, for erroneous span detection.
* [JuICE_sentence_level.json](JuICE_sentence_level.json): Query-response pairs with sentence-level error annotations linked to the corresponding span annotations, for erroneous sentence classification.
* [JuICE_query_response.json](JuICE_query_response.json): Queries and responses without error annotations, including English translations of the responses.
* [raw_annotation/](raw_annotation/): Raw annotation results from stages 1 and 2.

## Data Format

Each JSON file is an object keyed by `qa_id`, the unique identifier of a query-response pair: `{country}_{query_id}_{language_type}_{respondent_model}`.

### `JuICE.json`

- `country`: Target country: `us`, `korea`, `indonesia`, or `bangladesh`.
- `language_type`: Language setting: `english` or `native`.
- `language`: Language code: `en` (English), `ko` (Korean), `id` (Indonesian), or `bn` (Bengali).
- `query_text`: Query provided to the response-generating model.
- `response_text`: Model-generated response.
- `error_groups`: Object containing the aggregated error groups, keyed by `error_group_id`.
    - `errors`: Object containing the individual error annotations in the group, keyed by `error_id`.
        - `paragraph_idx_list`: Zero-based indices of the paragraphs in `response_text` containing the error span. Paragraphs within each response are separated by `\n\n`.
        - `detector_id`: Identifier of the human annotator or model that detected the error.
        - `detector_type`: Detector source: `human` or `model`.
        - `span`: Text span identified as erroneous.
        - `explanation`: Explanation of why the span is erroneous.
        - `raw_annotation`: Original annotation stored as a JSON-encoded string.
        - `thick_category`: Category assigned using the error taxonomy below.
    - `paragraph_idx_list`: Union of the paragraph indices associated with the individual errors in the group.
    - `thick_categories`: Union of the taxonomy categories assigned to the individual errors in the group.

### `JuICE_sentence_level.json`

- `query_text`: Query provided to the response-generating model.
- `response_text`: Model-generated response.
- `sentences`: List of sentence objects with their associated error annotations.
    - `sentence_idx`: String identifier locating a sentence within `response_text`, in the format `{paragraph_index}_{line_index}_{sentence_index}`, where all three indices are zero-based. Paragraphs within each response are separated by `\n\n`, and lines within each paragraph by `\n`. Each line is split into sentences using `nltk.tokenize.sent_tokenize` (English, Korean, Indonesian) or `bnlp.NLTKTokenizer.sentence_tokenize` (Bengali).
    - `sentence_text`: Sentence text.
    - `error_ids`: IDs of the individual error annotations associated with the sentence, corresponding to `error_id` keys in `JuICE.json`. An empty list indicates that the sentence has no annotated errors.
    - `error_categories`: Taxonomy categories associated with the sentence's errors.



## Error Taxonomy for Thick Evaluation

The taxonomy distinguishes surface-level **thin** errors from **thick** errors that depend on contextual, sociolinguistic, or cultural understanding.

| Category | Description |
| --- | --- |
| **Linguistic Errors** | |
| Explicit Linguistic Error | Surface-level, mechanical language mistakes. |
| Implicit Linguistic Error | Failures in tone, register, or sociolinguistic nuance. |
| **Cultural Errors** | |
| Cultural Inaccuracy | Objectively incorrect, verifiable facts about a culture. |
| Cultural Incoherence | A contextual clash of cultural elements. |
| Cultural Specificity Error | Misrepresenting the boundaries of a cultural concept. |
| Cultural Connotation Error | Mishandling the implicit symbolic weight or emotional resonance of a concept. |
| Cultural Missingness | The absence of critical cultural context required for a response to be functionally or contextually complete. |
| **Others** | |
| Logical Error | Reasoning failures independent of language or culture. |
