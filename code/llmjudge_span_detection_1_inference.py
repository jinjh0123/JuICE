import json
import argparse
import pandas as pd
from pathlib import Path

from utils.inference import model_inference


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    parser.add_argument("--num-gpus", type=int, default=None)
    parser.add_argument("--max-model-len", type=int, default=None)
    parser.add_argument("--api-key-idx", type=int, default=0)
    parser.add_argument("--max-tokens", type=int, default=16384)
    parser.add_argument("--prompt-id", type=str, required=True, choices=[
        "span_detection_0", "span_detection_1", "span_detection_2", "span_detection_3",
        "span_detection_thin_ex_0", "span_detection_thin_ex_1", "span_detection_thin_ex_2", "span_detection_thin_ex_3",
        "span_detection_thick_ex_0", "span_detection_thick_ex_1", "span_detection_thick_ex_2", "span_detection_thick_ex_3",
        "span_detection_thick_def_0", "span_detection_thick_def_1", "span_detection_thick_def_2", "span_detection_thick_def_3",
        "span_detection_thick_def_thick_ex_0", "span_detection_thick_def_thick_ex_1", "span_detection_thick_def_thick_ex_2", "span_detection_thick_def_thick_ex_3",
    ])
    parser.add_argument("--output-dir", type=str, default="./outputs")
    args = parser.parse_args()
    return args


if __name__ == "__main__":
    args = parse_args()

    with open(Path(__file__).parent / f"prompts/prompt_{args.prompt_id}.txt", "r") as f:
        prompt = f.read().strip()

    with open(Path(__file__).parent.parent / 'data/JuICE.json', 'r') as f:
        data_filtered = json.load(f)

    ids, lines, prompts= [], [], []
    for qa_id, data_item in data_filtered.items():

        query = data_item['query_text']
        response_paragraphs = data_item['response_text'].strip().split('\n\n')

        for i, paragraph in enumerate(response_paragraphs):
            if not paragraph.strip():
                continue

            ids.append(f"{qa_id}_{i}")
            lines.append(paragraph.strip())

            format_map = {
                'query': query.strip(),
                'response': data_item['response_text'].strip(),
                'paragraph': paragraph.strip()
            }

            prompts.append(prompt.format(**format_map))

    df_input = pd.DataFrame({
        "id": ids,
        "input": lines,
        "prompt": prompts,
    })
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"llmjudge_{args.prompt_id}_{args.model.split('/')[-1]}.csv"
    
    model_inference(args.model, df_input, output_path, max_tokens=args.max_tokens, api_key_idx=args.api_key_idx, num_gpus=args.num_gpus, max_model_len=args.max_model_len)