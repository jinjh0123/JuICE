import re
import json
import argparse
import pandas as pd
from pathlib import Path
from termcolor import colored
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

prompts = [
    'sentence_classification_0', 'sentence_classification_1', 'sentence_classification_2', 'sentence_classification_3'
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
    parser.add_argument("--output-dir", type=Path, default=Path("./outputs"))
    args = parser.parse_args()
    return args


def get_true_data(data_sentence):
    ids, true_categories= [], []
    for qa_id, data_item in data_sentence.items():
        for sentence_item in data_item['sentences']:
            sentence = sentence_item['sentence_text'].strip()
            if not sentence:
                continue

            ids.append(f"{qa_id}_{sentence_item['sentence_idx']}")
            true_categories.append(sentence_item['error_categories'])

    df_data_sentence = pd.DataFrame({
        "id": ids,
        "true_categories": true_categories
    })
    return df_data_sentence


def process_output(df, model, verbose=False):

    if model in ["gpt-oss-20b", "gpt-oss-120b"]:
        df["output"] = df["output"].apply(lambda x: x.split("assistantfinal")[-1].strip() if isinstance(x, str) else x)

    def process(x, verbose=False):
        if isinstance(x, bool):
            return x
        
        if not isinstance(x, str) and verbose:
            print(colored(f"[output-of-type: {type(x)}] {x}", "red"))
            return False

        x = x.lower().strip()

        if x.count("true") > 0 and x.count("false") == 0:
            return True
        if x.count("false") > 0 and x.count("true") == 0:
            return False

        if x.split('\n')[-1] in ["true", "false"]:
            return x.split('\n')[-1] == "true"

        if x.split('\n')[0] in ["true", "false"]:
            return x.split('\n')[0] == "true"

        if verbose: print(f"[output-of-format] {x}")
        return False

    df["processed"] = df["output"].apply(lambda x: process(x, verbose=verbose))
    
    if verbose:
        print("Processed value counts:")
        print(df['processed'].value_counts().to_frame())

    return df


def analyze_case(prompt, model, df_data, target_categories, output_dir, verbose=False):
    print(colored(f"{model} {prompt}", "blue"))

    path = output_dir / f"llmjudge_{prompt}_{model}.csv"
    if not path.exists():
        print(colored(f"File not found: {path}", "red"))
        return None

    df_pred = pd.read_csv(path)
    df_pred = process_output(df_pred, model, verbose=verbose)
    
    df_merged = pd.merge(df_data, df_pred[['id', 'input', 'processed']], on='id', how='inner')

    df_merged['error_categories'] = df_merged['true_categories'].apply(lambda x: set(x) & set(target_categories))
    df_merged['error_binary'] = df_merged['error_categories'].apply(lambda x: len(x) > 0)

    y_true = df_merged['error_binary']
    y_pred = df_merged['processed']

    accuracy = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred)
    recall = recall_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred)

    category_recall = dict()
    if len(target_categories) >= 2:
        df_exploded = df_merged[df_merged['error_binary']].explode('error_categories')
        
        category_recall = df_exploded.groupby('error_categories')['processed'].agg(
            total='count',
            detected='sum'
        ).reset_index()
        category_recall['recall'] = category_recall['detected'] / category_recall['total']
        
        category_recall = category_recall.set_index('error_categories')['recall'].to_dict()
    
    return accuracy, precision, recall, f1, category_recall


def analyze(prompts, models, df_data, target_categories, output_dir, verbose=False):

    row_models, row_prompts, accuracies, precisions, recalls, f1s, category_recalls = [], [], [], [], [], [], []

    for model in models:
        for prompt in prompts:
            scores = analyze_case(
                prompt=prompt,
                model=model,
                df_data=df_data,
                target_categories=target_categories,
                output_dir=output_dir,
                verbose=verbose
            )
            if scores is None:
                continue
            accuracy, precision, recall, f1, category_recall = scores

            row_models.append(model)
            row_prompts.append(prompt)
            accuracies.append(accuracy)
            precisions.append(precision)
            recalls.append(recall)
            f1s.append(f1)
            category_recalls.append(category_recall)

    df_scores = pd.DataFrame({
        "Model": row_models,
        "Prompt": row_prompts,
        "Accuracy": accuracies,
        "F1 Score": f1s,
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

    with open(Path(__file__).parent.parent / "data/JuICE_sentence_level.json", 'r') as f:
        data_sentence = json.load(f)

    df_data_sentence = get_true_data(data_sentence)

    df_summary = analyze(
        prompts=prompts,
        models=models,
        df_data=df_data_sentence,
        target_categories=categories,
        output_dir=args.output_dir,
    )

    df_summary.to_csv(args.output_dir / "llmjudge_sentence_classification_summary.csv", index=False)
    print(f"\nSaved summary to {args.output_dir / 'llmjudge_sentence_classification_summary.csv'}")
