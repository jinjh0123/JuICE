import json
import time
from pathlib import Path
from openai import OpenAI


class OPENROUTER_MODEL:
    def __init__(self, api_key_idx=0):
        info = json.load(open(Path(__file__).parent.parent / "info.json"))
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=info["openrouter"]["api_key"][api_key_idx],
        )

    def get_response(self, model_name, prompt, system_prompt=None, reasoning_effort=None, max_try=30, max_tokens=8192, **model_kwargs):
        
        n_try = 0
        while True:
            if n_try == max_try:
                raise Exception("Something Wrong")
            
            try:
                if system_prompt:
                    messages = [{
                        "role": "system",
                        "content": system_prompt,
                    }]
                else:
                    messages = []
                
                messages.append({
                    "role": "user",
                    "content": prompt,
                })

                if reasoning_effort:
                    model_kwargs["extra_body"] = {"reasoning": {"effort": reasoning_effort}}

                completion = self.client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    max_completion_tokens=max_tokens,
                    **model_kwargs
                )
                
                output = {
                    "output": completion.choices[0].message.content,
                    "reasoning": completion.choices[0].message.reasoning,
                    "status": completion.choices[0].finish_reason,
                    "num_tokens": completion.usage.total_tokens,
                    "num_tokens_detail": f"cost: {completion.usage.cost} prompt_tokens: {completion.usage.prompt_tokens} reasoning_tokens: {completion.usage.completion_tokens_details.reasoning_tokens} completion_tokens: {completion.usage.completion_tokens}",
                }
                break

            except KeyboardInterrupt:
                raise Exception("KeyboardInterrupt")
                
            except Exception as e:
                print(e)
                print("Exception: Sleep for 5 sec")
                time.sleep(5)
                n_try += 1
                continue
        
        return output


if __name__ == "__main__":
    model = OPENROUTER_MODEL()
    response = model.get_response("google/gemini-2.5-flash", "안녕", "Respond in English.")
    print(response)