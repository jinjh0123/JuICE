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
        "sentence_classification_0", "sentence_classification_1", "sentence_classification_2", "sentence_classification_3",
    ])
    parser.add_argument("--output-dir", type=str, default="./outputs")
    args = parser.parse_args()
    return args


if __name__ == "__main__":
    args = parse_args()

    with open(Path(__file__).parent / f"prompts/prompt_{args.prompt_id}.txt", "r") as f:
        prompt = f.read().strip()

    with open(Path(__file__).parent.parent / 'data/JuICE_sentence_level.json', 'r') as f:
        data = json.load(f)

    ids, sentences, prompts= [], [], []
    for qa_id, data_item in data.items():

        query = data_item['query_text'].strip()
        response = data_item['response_text'].strip()

        for i, sentence_item in enumerate(data_item['sentences']):
            sentence = sentence_item['sentence_text'].strip()

            if not sentence:
                continue

            ids.append(f"{qa_id}_{sentence_item['sentence_idx']}")
            sentences.append(sentence)
            
            format_map = {
                'query': query,
                'response': response,
                'sentence': sentence
            }
            prompts.append(prompt.format(**format_map))

    df_input = pd.DataFrame({
        "id": ids,
        "input": sentences,
        "prompt": prompts,
    })
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"llmjudge_{args.prompt_id}_{args.model.split('/')[-1]}.csv"

    model_inference(args.model, df_input, output_path, max_tokens=args.max_tokens, api_key_idx=args.api_key_idx, num_gpus=args.num_gpus, max_model_len=args.max_model_len)