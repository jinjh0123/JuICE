import json
import time
from pathlib import Path
from openai import OpenAI


class GPT:
    def __init__(self, api_key_idx=0):
        info = json.load(open(Path(__file__).parent.parent / "info.json"))
        self.client = OpenAI(
            api_key=info["openai"]["api_key"][api_key_idx],
        )

    def get_response(self, model_name, prompt, system_prompt=None, reasoning_effort=None, max_try=30, max_tokens=8192, **model_kwargs):
        
        n_try = 0
        while True:
            if n_try == max_try:
                raise Exception("Something Wrong")
            
            try:
                if system_prompt:
                    model_kwargs["instructions"] = system_prompt
                
                if reasoning_effort:
                    model_kwargs["reasoning"] = {"effort": reasoning_effort}

                response = self.client.responses.create(
                    model=model_name,
                    input=prompt,
                    max_output_tokens=max_tokens,
                    **model_kwargs
                )
                
                output = {
                    "output": response.output_text,
                    "reasoning": "",
                    "status": response.status if response.status != "incomplete" else f"{response.status}: {response.incomplete_details}",
                    "num_tokens": response.usage.total_tokens,
                    "num_tokens_detail": f"input_tokens: {response.usage.input_tokens} reasoning_tokens: {response.usage.output_tokens_details.reasoning_tokens} completion_tokens: {response.usage.output_tokens}",
                }
                for r in response.output:
                    if r.type == "reasoning" and r.content:
                        output["reasoning"] = r.content[0].text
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
    model = GPT()
    response = model.get_response("gpt-5-mini-2025-08-07", "안녕", "Respond in English.")
    print(response)