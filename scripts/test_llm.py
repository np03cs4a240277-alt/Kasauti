
import requests
import yaml

# Read the configuration file
with open("config.yaml", "r") as file:
    config = yaml.safe_load(file)

# Get LLM settings
llm_config = config["llm"]

provider = llm_config["provider"]
model = llm_config["model"]
temperature = llm_config["temperature"]
timeout = llm_config["timeout_seconds"]

# Check the provider
if provider != "ollama":
    raise ValueError("This test currently supports Ollama only.")

# Send a request to Ollama
url = "http://localhost:11434/api/generate"

payload = {
    "model": model,
    "prompt": "Say hello",
    "stream": False,
    "options": {
        "temperature": temperature
    }
}

print(f"Testing model: {model}")
print("Sending request to Ollama...")

try:
    response = requests.post(
        url,
        json=payload,
        timeout=timeout
    )

    response.raise_for_status()

    result = response.json()

    print("\nLLM Response:")
    print(result["response"])

    print("\nLLM test successful!")

except requests.exceptions.ConnectionError:
    print("Error: Cannot connect to Ollama.")
    print("Make sure Ollama is running.")

except requests.exceptions.Timeout:
    print("Error: The request took too long.")

except requests.exceptions.RequestException as error:
    print(f"Request failed: {error}")
