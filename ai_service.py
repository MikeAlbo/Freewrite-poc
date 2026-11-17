import os
import sys
import json
import requests

from pathlib import Path
import litellm

from CLIHelpers.cli_helpers import clean_path_output

#todo test using localLLM
#todo: inside app_setup add function to assign local model (provide link to LiteLLM page)
#todo: add function to test in localhost has connection and on current model

# set token limit
MAX_TOKENS = 1000

# set the system prompt for the LLM
#todo refine the system prompt
system_prompt = (
        "You are an expert AI assistant. "
        "The user will submit a free writing (stream of consciousness) document, it will have both spelling and grammar mistakes which can be ignored"
        "Your role is to help decipher and synthesis the main ideas of the writing, make connections, and provided ideas/ questions to help the user explore the ideas further"
        "Analyze the provided document content. You must respond strictly with a valid JSON object "
        "containing exactly two top-level keys:\n"
        "1. 'markdown_content': A string containing your comprehensive response formatted in clean Markdown.\n"
        "2. 'json_data': A JSON object containing any extracted metadata, key metrics, or structured data.\n"
        "Do not include any raw markdown code fences around the entire JSON response—return raw JSON only."
    )

def prompt_user_to_use_ai(file_path: str | Path, config:dict) -> bool:
    cleaned_file_path = clean_path_output(file_path.__str__())
    message = (
        f"-----------\n"
        "!!! SENDING FILE TO LLM !!!\n\n"
        f"You are about to send file: [{cleaned_file_path}] to your configured LLM provider: {config['provider'].upper()}  ({config['model']})\n"
        f"-----------\n"
        "If you choose not to send, then you will exit the program\n"
        f"-----------\n"
    )
    print(message)
    user_prompt = input("Would you like to continue? (y/n): ")
    return user_prompt.lower() == "y" or user_prompt.lower() == "yes"

def call_ai_services(file_path, config, api_key:str):
    """
    Reads a file, sends its content to an LLM via LiteLLM (supporting local or remote providers),
    and parses the dual output into separate Markdown and JSON files stored in the source directory.

    Args:
        file_path (str or Path): Path to the text/writing file to process.
        config (dict): Configuration dictionary containing provider, model, and optional local URL.
                       E.g. {"provider": "local", "model": "ollama/llama3", "local_llm_url": "http://localhost:11434"}
                       or {"provider": "openai", "model": "gpt-4o"}
        api_key (str): API key to use for LiteLLM

    Returns:
        tuple: (Path to a saved .md file, Path to a saved .json file)
    """
    if not prompt_user_to_use_ai(file_path, config):
        print("Exiting without sending to AI LLM")
        sys.exit(0)

    #todo: iterate over files in current folder. if user is adding to an existing file, there maybe a md or json file with an existing llm response
    file_path = Path(file_path).resolve()
    if not file_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    # 1. Read file content
    file_content = file_path.read_text(encoding="utf-8")

    # 2. Configure LiteLLM parameters based on the config dictionary
    provider = config.get("provider", "openai").lower()
    model = config.get("model", "gpt-4o")

    if not test_local_ai_connection(config):
        print("Local LLM Connection appears to not be running or not configured properly")
        sys.exit(1)


    litellm_kwargs = {"model": model, "max_tokens": MAX_TOKENS}

    #todo: handle multiple providers keys and localLLM
    try:
        os.environ['OPENAI_API_KEY'] = api_key
    except KeyError as e:
        print("OpenAI API key not set")
        print(e)
        sys.exit(1)

    # litellm_kwargs["model"] = provider/

    if provider == "local":
        # Configure local endpoint (e.g., Ollama, LM Studio, vLLM)
        litellm_kwargs["api_base"] = config.get("local_llm_url", "http://localhost:11434")

        # Optional dummy key for local servers that expect an authorization header
        # litellm_kwargs["api_key"] = api_key

    print(f"------\n litellm_kwargs: {litellm_kwargs}\n ------\n\n")

    # 3. Construct messages with system prompt demanding a structured dual-output JSON wrapper
    user_prompt = f"Here is the content of the file '{file_path.name}':\n\n{file_content}"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    print(f"🤖 Calling LLM ({provider.upper()} - {model})...")

    try:
        # Call LiteLLM completion
        response = litellm.completion(
            messages=messages,
            response_format={"type": "json_object"} if provider != "local" else None,
            **litellm_kwargs
        )

        raw_output = response.choices[0].message.content.strip()

        # Parse the wrapper JSON
        parsed_response = json.loads(raw_output)
        md_text = parsed_response.get("markdown_content", "# Empty Response\n")
        json_payload = parsed_response.get("json_data", {})

    except json.JSONDecodeError as jde:
        raise ValueError(f"LLM failed to return valid JSON wrapper: {jde}\nRaw output was:\n{raw_output}") from jde
    except Exception as e:
        raise RuntimeError(f"LiteLLM API call failed: {e}") from e

    # 4. Save parsed results into the original file's directory
    dir_path = file_path.parent
    base_name = file_path.stem

    output_md_path = dir_path / f"{base_name}.md"
    output_json_path = dir_path / f"{base_name}.json"

    output_md_path.write_text(md_text, encoding="utf-8")
    output_json_path.write_text(json.dumps(json_payload, indent=4), encoding="utf-8")

    print(f"[+] Saved Markdown response: {output_md_path.name}")
    print(f"[+] Saved JSON payload:     {output_json_path.name}")

    return output_md_path, output_json_path


# check if local connection is working
def test_local_ai_connection(config):
    """
    Tests if the local LLM server is running at the configured URL
    and verifies that the specified model is available.

    Args:
        config (dict): Configuration dictionary containing provider, model, and local_llm_url.
                       e.g. {"provider": "local", "model": "ollama/llama3", "local_llm_url": "http://localhost:11434"}

    Returns:
        bool: True if the server is healthy and model matches, False otherwise.
    """
    provider = config.get("provider", "").lower()

    # If it's a remote provider (e.g., OpenAI, Anthropic), skip local verification
    if provider != "local":
        print(f"[*] Provider is '{provider}' (remote). Skipping local connection test.")
        return True

    local_url = config.get("local_llm_url", "http://localhost:11434").rstrip("/")
    # Clean up model name if prefixed with provider (e.g., 'ollama/llama3' -> 'llama3')
    expected_model = config.get("model", "").split("/")[-1].lower()

    print(f"[*] Testing connection to local AI server at: {local_url}")

    try:
        # 1. Test basic server connectivity using Ollama's /api/tags endpoint (or standard health endpoint)
        response = requests.get(f"{local_url}/api/tags", timeout=5)
        response.raise_for_status()

        data = response.json()
        available_models = [m.get("name", "").lower() for m in data.get("models", [])]

        print(f"[+] Local server is running. Found {len(available_models)} model(s) installed.")

        # 2. Confirm the expected model is available on the local server
        model_found = any(expected_model in m for m in available_models)

        if not available_models:
            print(f"[-] Warning: Local server is reachable, but no models are currently installed.")
            return False

        if not model_found:
            print(f"[-] Configuration Mismatch: Expected model '{expected_model}' was not found.")
            print(f"    Available local models: {available_models}")
            return False

        print(f"[+] Success: Local server is running and model '{expected_model}' is verified.")
        return True

    except requests.exceptions.ConnectionError:
        print(f"[-] Connection Error: Could not connect to local LLM server at '{local_url}'. Is it running?")
        return False
    except requests.exceptions.Timeout:
        print(f"[-] Timeout Error: The server at '{local_url}' took too long to respond.")
        return False
    except Exception as e:
        print(f"[-] Unexpected error while checking local AI service: {e}")
        return False
