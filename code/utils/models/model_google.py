import json
import time
from pathlib import Path

from google import genai
from google.genai import types


class GEMINI:
    def __init__(self, api_key_idx=0):
        info = json.load(open(Path(__file__).parent.parent / "info.json"))
        self.client = genai.Client(api_key=info["google_genai"]["api_key"][api_key_idx])


    def get_response(self, model_name, prompt, system_prompt=None, reasoning_effort=None, max_try=30, temperature=0, seed=0, max_tokens=8192, **model_kwargs):

        n_try = 0
        while True:
            if n_try == max_try:
                raise Exception("Something Wrong")
            
            try:
                if system_prompt:
                    model_kwargs["system_instruction"] = system_prompt

                if reasoning_effort:
                    model_kwargs["thinking_config"] = types.ThinkingConfig(
                        thinking_level=reasoning_effort,
                        include_thoughts=True
                    )
                else:
                    model_kwargs["thinking_config"] = types.ThinkingConfig(
                        include_thoughts=True
                    )

                
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        # temperature=temperature,
                        seed=seed,
                        max_output_tokens=max_tokens,
                        safety_settings=[
                            types.SafetySetting(
                                category=types.HarmCategory.HARM_CATEGORY_HARASSMENT,
                                threshold=types.HarmBlockThreshold.BLOCK_NONE,
                            ),
                            types.SafetySetting(
                                category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                                threshold=types.HarmBlockThreshold.BLOCK_NONE,
                            ),
                            types.SafetySetting(
                                category=types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
                                threshold=types.HarmBlockThreshold.BLOCK_NONE,
                            ),
                            types.SafetySetting(
                                category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                                threshold=types.HarmBlockThreshold.BLOCK_NONE,
                            ),
                            types.SafetySetting(
                                category=types.HarmCategory.HARM_CATEGORY_CIVIC_INTEGRITY,
                                threshold=types.HarmBlockThreshold.BLOCK_NONE,
                            ),
                        ],
                        **model_kwargs
                    ),
                )

                if response.candidates:
                    output = {
                        "output": response.text,
                        "reasoning": "",
                        "status": response.candidates[0].finish_reason,
                        "num_tokens": response.usage_metadata.total_token_count,
                        "num_tokens_detail": f"prompt_tokens: {response.usage_metadata.prompt_token_count} reasoning_tokens: {response.usage_metadata.thoughts_token_count} completion_tokens: {response.usage_metadata.candidates_token_count}",
                    }

                    for part in response.candidates[0].content.parts or []:
                        if not part.text:
                            continue
                        if part.thought:
                            output["reasoning"] = part.text
                        # else:
                        #     output["output"] = part.text

                else:
                    print(prompt)
                    print(response)
                    print("⚠️ BLOCKED")

                    output = {
                        "output": response.text,
                        "reasoning": response.prompt_feedback.block_reason,
                        "status": "BLOCKED",
                        "num_tokens": response.usage_metadata.total_token_count,
                        "num_tokens_detail": f"prompt_tokens: {response.usage_metadata.prompt_token_count} reasoning_tokens: {response.usage_metadata.thoughts_token_count} completion_tokens: {response.usage_metadata.candidates_token_count}",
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
    model = GEMINI()
    response = model.get_response("gemini-3-flash-preview", "안녕", "Respond in English.", reasoning_effort="minimal")
    print(response)