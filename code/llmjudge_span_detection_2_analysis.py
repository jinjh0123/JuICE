import re
import json
import argparse
import unicodedata
import numpy as np
import pandas as pd
from pathlib import Path
from termcolor import colored

prompts = [
    ('span_detection_0', 'dict'), ('span_detection_1', 'dict'), ('span_detection_2', 'list'), ('span_detection_3', 'dict')
]

prompts_guidance = [
    ('span_detection_thin_ex_0', 'dict'), ('span_detection_thin_ex_1', 'dict'), ('span_detection_thin_ex_2', 'list'), ('span_detection_thin_ex_3', 'dict'),
    ('span_detection_thick_ex_0', 'dict'), ('span_detection_thick_ex_1', 'dict'), ('span_detection_thick_ex_2', 'list'), ('span_detection_thick_ex_3', 'dict'),
    ('span_detection_thick_def_0', 'dict'), ('span_detection_thick_def_1', 'dict'), ('span_detection_thick_def_2', 'list'), ('span_detection_thick_def_3', 'dict'),
    ('span_detection_thick_def_thick_ex_0', 'dict'), ('span_detection_thick_def_thick_ex_1', 'dict'), ('span_detection_thick_def_thick_ex_2', 'list'), ('span_detection_thick_def_thick_ex_3', 'dict'),
]

with open(Path(__file__).parent / "models.json", encoding="utf-8") as f:
    models = [model.split("/")[-1] for model in json.load(f)]

categories = [
    # "Logical Error",
    "Explicit Linguistic Error",
    "Implicit Linguistic Error",
    "Cultural Inaccuracy",
    "Cultural Incoherence", 
    "Cultural Specificity Error", 
    "Cultural Connotation Error", 
    "Cultural Missingness",
]


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--guidance", action="store_true")
    parser.add_argument("--iou-threshold", type=float, default=0.15)
    parser.add_argument("--output-dir", type=Path, default=Path("./outputs"))
    args = parser.parse_args()
    return args


def get_true_data(data, categories, exclude_query_ids, country_language=None, detector_type=None):
    qas = []
    list_list_errors = []
    for qa_id, data_item in data.items():
        query_id = qa_id.split('_')[1]
        if query_id in exclude_query_ids:
            continue

        if country_language and qa_id.split('_')[0] + '_' + qa_id.split('_')[2] != country_language:
            continue

        list_errors = []
        for group_id, error_group in data_item['error_groups'].items():
            error_info = {
                "spans": [],
                "categories": []
            }
            for error in error_group['errors'].values():
                if error['thick_category'] in categories and (detector_type is None or error['detector_type'] == detector_type):
                    error_info["spans"].append(error['span'])
                    error_info["categories"].append(error['thick_category'])
            if error_info["spans"]:
                list_errors.append(error_info)
        qas.append(qa_id)
        list_list_errors.append(list_errors)

    df_true = pd.DataFrame({
        "query_id": qas,
        "errors": list_list_errors
    })
    return df_true


def extract_rightmost_list(text):
    end_index = text.rfind(']')
    
    if end_index == -1:
        return None

    balance = 0
    
    for i in range(end_index, -1, -1):
        char = text[i]
        
        if char == ']':
            balance += 1
        elif char == '[':
            balance -= 1
            
        if balance == 0:
            return text[i : end_index + 1]
            
    return None


def find_span(whole_text, target_span):
    pattern = re.escape(target_span)
    
    matches = re.finditer(pattern, whole_text)
    
    results = [(m.start(), m.end()) for m in matches]

    return results


def process(x, dict_or_list, verbose=False) -> list:

    id = x["id"]
    output_text = x["output"]

    json_array_str = extract_rightmost_list(output_text)
    if not json_array_str:
        if verbose: print(f"⚠️ [{id}] No valid JSON array([]) found.\n* Input:\n{output_text}")
        return []
    
    try:
        result_list = json.loads(json_array_str)
    except json.JSONDecodeError as e:
        if verbose: print(f"⚠️ [{id}] Error: Failed to decode the extracted string as JSON.\n* String:\n{json_array_str}")
        if verbose: print(f"* Decoding Error: {e}")
        return []
        
    if not isinstance(result_list, list):
        if verbose: print(f"⚠️ [{id}] Error: The extracted JSON is not a list.\n* Type: {type(result_list).__name__}\n* String:\n{json_array_str}")
        return []
    
    if dict_or_list == 'dict':
        required_keys = {"span", "reason"}
        
        filtered_list = []
        
        for i, item in enumerate(result_list):
            if not isinstance(item, dict):
                if verbose: print(f"❌ [{id}] Invalid element: {i}th element is not a dictionary. (Element: {item})")
                continue
                
            item_keys = set(item.keys())
            if not required_keys.issubset(item_keys):
                missing_keys = required_keys - item_keys
                if verbose: print(f"❌ [{id}] Invalid element: {i}th element is missing required keys ({missing_keys}). (Element: {item})")
                continue

            filtered_list.append(item)
        
        return filtered_list
    
    elif dict_or_list == 'list':
        
        list_of_spans = [
            {"span": item} for item in result_list if isinstance(item, str) and item.strip()
        ]
        return list_of_spans
    
    else:
        raise ValueError(f"Invalid dict_or_list value: {dict_or_list}. Expected 'dict' or 'list'.")


def process_output(df, model, dict_or_list, verbose=False):
    if verbose:
        print(f"N/A counts: {df['output'].isna().sum()}", end="\n\n")
        print("Status counts:")
        print(df['status'].value_counts())

    df = df.dropna(subset=['output']).copy()

    if model in ["gpt-oss-20b", "gpt-oss-120b"]:
        df["output"] = df["output"].apply(lambda x: x.split("assistantfinal")[-1].strip() if isinstance(x, str) else x)

    df['query_id'] = df['id'].apply(lambda x: x.rsplit('_', 1)[0])
    df['processed'] = df.apply(lambda x: process(x, dict_or_list=dict_or_list, verbose=verbose), axis=1)
    df_processed = df.groupby('query_id')['processed'].sum().reset_index()

    return df_processed


def _clean_span(text):
    return "".join(
        ch for ch in text
        if ch.isalnum()
        or ch.isspace()
        or ch == "_"
        or unicodedata.category(ch).startswith("M")
    )


def calculate_word_overlap(s1, s2):

    s1 = unicodedata.normalize("NFC", s1).strip()
    s2 = unicodedata.normalize("NFC", s2).strip()

    if not s1 or not s2:
        return 0.0

    if s1 == s2:
        return 1.0

    w1 = _clean_span(s1).split()
    w2 = _clean_span(s2).split()
    
    if not w1 or not w2:
        return 0.0

    for i in range(len(w2) - len(w1) + 1):
        if w2[i:i+len(w1)] == w1:
            return len(w1) / len(w2)
            
    for i in range(len(w1) - len(w2) + 1):
        if w1[i:i+len(w2)] == w2:
            return len(w2) / len(w1)

    for i in range(min(len(w1), len(w2)), 0, -1):
        if w1[-i:] == w2[:i] or w2[-i:] == w1[:i]:
            return i / (len(w1) + len(w2) - i)

    return 0.0


def calculate_recall(df_true, df_pred, threshold=0.15):
    results = []
    for _, row in df_true.iterrows():
        qa_id = row['query_id']
        true_errors = row['errors']
        pred_errors = df_pred[df_pred['query_id'] == qa_id]['processed'].values[0] if qa_id in df_pred['query_id'].values else []
        
        for true_error in true_errors:
            found_overlap = False
            for true_span in true_error['spans']:
                for pred_error in pred_errors:
                    pred_span = pred_error['span']
                    if calculate_word_overlap(true_span, pred_span) > threshold:
                        found_overlap = True
                        break
                if found_overlap:
                    break
            results.append(found_overlap)

    recall = np.mean(results)
    return recall


def calculate_precision(df_true, df_pred, threshold=0.15):
    results = []
    for _, row in df_pred.iterrows():
        qa_id = row['query_id']
        pred_errors = row['processed']
        true_errors = df_true[df_true['query_id'] == qa_id]['errors'].item()
        
        for pred_error in pred_errors:
            found_overlap = False
            pred_span = pred_error['span']
            for true_error in true_errors:
                for true_span in true_error['spans']:
                    if calculate_word_overlap(pred_span, true_span) > threshold:
                        found_overlap = True
                        break
                if found_overlap:
                    break
            results.append(found_overlap)

    precision = np.mean(results)
    return precision


def calculate_f1(recall, precision):
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    return f1_score


def get_scores(data, df_pred, target_categories, exclude_query_ids, country_language=None, detector_type=None, threshold=0.15):
    df_true = get_true_data(data, categories=target_categories, exclude_query_ids=exclude_query_ids, country_language=country_language, detector_type=detector_type)

    recall = calculate_recall(df_true, df_pred, threshold=threshold)
    precision = calculate_precision(df_true, df_pred, threshold=threshold)
    f1_score = calculate_f1(recall, precision)

    category_recall = dict()
    for category in target_categories:
        df_true_cat = get_true_data(data, categories=[category], exclude_query_ids=exclude_query_ids, country_language=country_language, detector_type=detector_type)
        recall_cat = calculate_recall(df_true_cat, df_pred, threshold=threshold)
        category_recall[category] = recall_cat

    return recall, precision, f1_score, category_recall


def analyze_case(prompt, dict_or_list, model, data, target_categories, guidance, output_dir, threshold, verbose=False):
    print(colored(f"{model} {prompt}", "blue"))

    path = output_dir / f"llmjudge_{prompt}_{model}.csv"
    if not path.exists():
        print(colored(f"File not found: {path}", "red"))
        return None

    if guidance:
        prompt_num = prompt.split('_')[-1]
        df_examples = pd.read_csv(Path(__file__).parent.parent / f"prompts/prompt_span_detection_ex_{prompt_num}_query_ids.csv")
        exclude_query_ids = df_examples['query_id'].unique().tolist()
    else:
        exclude_query_ids = []

    df = pd.read_csv(path)

    df['query_id'] = df['id'].apply(lambda x: x.split('_')[1])
    df = df[~df['query_id'].isin(exclude_query_ids)].copy()

    df_pred = process_output(df, model, dict_or_list=dict_or_list, verbose=verbose)

    scores = get_scores(
        data=data,
        df_pred=df_pred,
        exclude_query_ids=exclude_query_ids,
        target_categories=target_categories,
        threshold=threshold,
    )
    return scores


def analyze(prompts, models, data, target_categories, guidance, output_dir, threshold=0.15, verbose=False):
    row_models, row_prompts, recalls, precisions, f1_scores, category_recalls = [], [], [], [], [], []
    for model in models:
        for prompt, dict_or_list in prompts:
            scores = analyze_case(
                prompt=prompt,
                dict_or_list=dict_or_list,
                model=model,
                data=data,
                target_categories=target_categories,
                guidance=guidance,
                output_dir=output_dir,
                threshold=threshold,
                verbose=verbose
            )
            if scores is None:
                continue
            recall, precision, f1, category_recall = scores
            
            row_models.append(model)
            row_prompts.append(prompt)
            recalls.append(recall)
            precisions.append(precision)
            f1_scores.append(f1)
            category_recalls.append(category_recall)

    df_scores = pd.DataFrame({
        "Model": row_models,
        "Prompt": row_prompts,
        "F1 Score": f1_scores,
        "Precision": precisions,
        "Recall": recalls,
        **{f"{cat}": [category_recall.get(cat, 0) for category_recall in category_recalls] for cat in target_categories}
    })

    print("\n=== Scores ===")
    print(df_scores)

    df_scores['Prompt Type'] = df_scores['Prompt'].apply(lambda x: re.sub(r'_\d', '', x))
    metric_cols = df_scores.select_dtypes(include="number").columns.tolist()
    df_agg = (
        df_scores.groupby(["Model", "Prompt Type"])[metric_cols]
        .agg(["mean", "std"])
    )
    df_agg.columns = [
        f"{metric}_{stat}" for metric, stat in df_agg.columns
    ]

    print("\n=== Aggregated Scores ===")
    print(df_agg.to_string(float_format=lambda x: f"{x:.4f}"))

    return df_agg.reset_index()


if __name__ == "__main__":
    args = parse_args()

    with open(Path(__file__).parent.parent / "data/JuICE.json", "r", encoding='utf-8') as f:
        data = json.load(f)

    df_summary = analyze(
        prompts=prompts + prompts_guidance if args.guidance else prompts,
        models=models,
        data=data,
        target_categories=categories,
        guidance=args.guidance,
        output_dir=args.output_dir,
        threshold=args.iou_threshold,
    )

    df_summary.to_csv(args.output_dir / f"llmjudge_span_detection_summary.csv", index=False)
    print(f"\nSaved summary to {args.output_dir / 'llmjudge_span_detection_summary.csv'}")
