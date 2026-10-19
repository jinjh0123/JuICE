import csv
import time
import pandas as pd
from pathlib import Path
from datetime import datetime
from rich.live import Live
from rich.text import Text
from rich.panel import Panel
from rich.console import Group
from rich.progress import Progress, TextColumn, SpinnerColumn, TaskProgressColumn, BarColumn, TimeElapsedColumn, TimeRemainingColumn


# models accessed through the OpenAI API
GPT_NAMES = [
    "gpt-5-mini-2025-08-07", "gpt-5.4-mini-2026-03-17",
    "gpt-5.1-2025-11-13", "gpt-5.5-2026-04-23",
]

# models accessed through the Google API
GEMINI_NAMES = [
    "gemini-3-flash-preview",  
    "gemini-3-pro-preview", "gemini-3.1-pro-preview",
]

# models accessed through OpenRouter
OPENROUTER_NAMES = [
    "google/gemini-2.5-flash",
    "openai/gpt-5.4-mini", "openai/gpt-5.5",
    "anthropic/claude-haiku-4.5", "anthropic/claude-opus-4.7",
]

# models run locally with vLLM
VLLM_MODEL_NAMES = [
    "google/gemma-4-31B-it",
    "openai/gpt-oss-120b",
    "meta-llama/Llama-4-Scout-17B-16E-Instruct",
    "Qwen/Qwen3-30B-A3B-Instruct-2507", 
    "Qwen/Qwen3-235B-A22B-Instruct-2507",
]


def init_model(model_name, api_key_idx=0, num_gpus=None, max_model_len=None):
    if model_name in GPT_NAMES:
        from .models.model_openai import GPT
        model = GPT(api_key_idx=api_key_idx)
    elif model_name in GEMINI_NAMES:
        from .models.model_google import GEMINI
        model = GEMINI(api_key_idx=api_key_idx)
    elif model_name in OPENROUTER_NAMES:
        from .models.model_openrouter import OPENROUTER_MODEL
        model = OPENROUTER_MODEL(api_key_idx=api_key_idx)
    elif model_name in VLLM_MODEL_NAMES:
        from .models.model_vllm import VLLM_MODEL
        model = VLLM_MODEL(model_name=model_name, num_gpus=num_gpus, max_model_len=max_model_len)
    else:
        raise ValueError(model_name)
    return model


def init_output(output_path, verbose_output=False):
    output_path = Path(output_path)

    if output_path.is_file():
        print(f'Continue on {output_path}')
        done_ids = set(pd.read_csv(output_path)["id"])
    else:
        done_ids = set()
        
        output_dir = output_path.parent
        output_dir.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding="utf-8") as f:
            writer = csv.writer(f)
            if verbose_output:
                writer.writerow(["time", "id", "input", "output", "reasoning", "status", "num_tokens", "num_tokens_detail"])
            else:
                writer.writerow(["time", "id", "input", "output"])
    
    return done_ids


def progress_inference(model, model_name, df, output_path, done_ids, sleep=0, verbose_output=False, **model_kwargs):
    
    progress = Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        TaskProgressColumn(),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TextColumn("•"), TimeElapsedColumn(),
        TextColumn("<"), TimeRemainingColumn()
    )

    task = progress.add_task(model_name, total=len(df))

    with Live(refresh_per_second=5) as live:
        for idx, row in df.iterrows():

            if row["id"] in done_ids:
                progress.update(task, advance=1)
                continue

            if sleep > 0:
                time.sleep(sleep)

            prompt_panel = Panel(Text(row["prompt"], overflow="ellipsis", no_wrap=True), title="Prompt", expand=True, height=min(20, row["prompt"].count('\n') + 3))
            input_panel = Panel(Text(row["input"], overflow="ellipsis", no_wrap=True), title="Input", expand=True)

            if row.get("system_prompt") and row["system_prompt"]:
                system_prompt = row["system_prompt"]
            else:
                system_prompt = None
            
            output_dict = model.get_response(
                model_name=model_name,
                prompt=row["prompt"],
                system_prompt=system_prompt,
                **model_kwargs
            )
            output_panel = Panel(output_dict["output"], title="Output", expand=True, border_style="cyan")

            group = Group(progress, prompt_panel, input_panel, output_panel)
            live.update(group)

            open_trial = 0
            while True:
                if open_trial >= 10:
                    raise Exception(f"[{datetime.now()}] Open Fail Exception")
                    
                try:
                    with open(output_path, 'a', encoding="utf-8") as f:
                        writer = csv.writer(f)
                        if verbose_output:
                            writer.writerow([
                                datetime.now(),
                                row["id"],
                                row["input"],
                                output_dict["output"],
                                output_dict.get("reasoning", ""),
                                output_dict.get("status", ""),
                                output_dict.get("num_tokens", ""),
                                output_dict.get("num_tokens_detail", ""),
                            ])
                        else:
                            writer.writerow([
                                datetime.now(), 
                                row["id"], 
                                row["input"], 
                                output_dict["output"]
                            ])
                    break
                except KeyboardInterrupt:
                    raise Exception("Keyboard Interrupt")
                except:
                    print("Open Failed")
                    open_trial += 1
                    continue

            progress.update(task, advance=1)


def infer(model, model_name, df, output_path, sleep=0, verbose_output=False, **model_kwargs):
    done_ids = init_output(output_path, verbose_output)
    progress_inference(model, model_name, df, output_path, done_ids, sleep, verbose_output, **model_kwargs)


def model_inference(model_name, df, output_path, sleep=0, api_key_idx=0, num_gpus=None, max_model_len=None, verbose_output=False, **model_kwargs):
    done_ids = init_output(output_path, verbose_output)
    
    if df['id'].isin(done_ids).all():
        print(f"Done for {output_path}")
        return

    model = init_model(model_name, api_key_idx=api_key_idx, num_gpus=num_gpus, max_model_len=max_model_len)
    progress_inference(model, model_name, df, output_path, done_ids, sleep, verbose_output, **model_kwargs)
