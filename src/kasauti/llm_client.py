"""LLM client: sends one prompt to the model and returns the answer plus timing info."""

import time

import requests


def ask_llm(prompt, config):
    settings = config["llm"]
    if settings["provider"] != "ollama":
        raise NotImplementedError("Only the ollama provider is built so far.")

    url = settings["base_url"].rstrip("/") + "/api/chat"
    payload = {
        "model": settings["model"],
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {
            "temperature": settings["temperature"],
            "num_ctx": settings["num_ctx"],
            "num_predict": settings["max_output_tokens"],
        },
    }

    answer = {
        "text": "",
        "error": None,            # None means the call worked
        "seconds": 0.0,
        "prompt_tokens": None,    # tokens Ollama counted in our prompt
        "output_tokens": None,
        "cut_off": False,         # True if the answer hit max_output_tokens
    }
    start = time.time()
    try:
        response = requests.post(url, json=payload, timeout=settings["timeout_seconds"])
        response.raise_for_status()
        data = response.json()
        answer["text"] = data["message"]["content"]
        answer["prompt_tokens"] = data.get("prompt_eval_count")
        answer["output_tokens"] = data.get("eval_count")
        answer["cut_off"] = data.get("done_reason") == "length"
    except requests.exceptions.Timeout:
        answer["error"] = "timeout"
    except requests.exceptions.ConnectionError:
        answer["error"] = "connection_error"
    except requests.exceptions.RequestException as e:
        answer["error"] = "api_error: " + str(e)[:200]
    except (KeyError, ValueError) as e:
        answer["error"] = "bad_response: " + str(e)[:200]
    answer["seconds"] = round(time.time() - start, 2)
    return answer