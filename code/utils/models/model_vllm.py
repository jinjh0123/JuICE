import time
import torch
from vllm import LLM


class VLLM_MODEL:
    def __init__(self, model_name, num_gpus=None, max_model_len=None):
        kwargs = {}
        if max_model_len is not None:
            kwargs["max_model_len"] = max_model_len

        self.model = LLM(
            model=model_name,
            tensor_parallel_size=num_gpus if num_gpus is not None else torch.cuda.device_count(),
            **kwargs
        )
    
    def get_response(self, model_name, prompt, system_prompt=None, max_try=30, max_tokens=16384, **model_kwargs):
        n_try = 0
        while True:
            if n_try == max_try:
                raise Exception("Something Wrong")
            
            try:
                sampling_params = self.model.get_default_sampling_params()
                if max_tokens is not None:
                    model_kwargs["max_tokens"] = max_tokens
                for key, value in model_kwargs.items():
                    if hasattr(sampling_params, key):
                        setattr(sampling_params, key, value)
                    else:
                        raise ValueError(f"Warning: sampling_params has no attribute {key}")

                if system_prompt is not None:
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

                chat_outputs = self.model.chat(messages, sampling_params=sampling_params, use_tqdm=False)

                if len(chat_outputs) != 1:
                    raise NotImplementedError
                
                output = {
                    "output": chat_outputs[0].outputs[0].text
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
    model_name = "google/gemma-4-E2B-it"
    vllm_model = VLLM_MODEL(model_name, num_gpus=4)
    response = vllm_model.get_response(model_name, "안녕", system_prompt="Respond in English.")
    print(response)