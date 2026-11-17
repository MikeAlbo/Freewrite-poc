import json
import sys
from pathlib import Path

from CLIHelpers.cli_helpers import CONFIG_FILE, ENV_FILE, APP_DIR

DEFAULT_CONFIG = {
    "root_storage": str(Path.home() / ".freeWritingPoC"),
    "provider": "openai",
    "model": "gpt-4o",
    "local_llm_url": "http://localhost:11434"
}


def ensure_application_setup():
    """Checks if the application is initialized. If not, prompts the user and configures it."""
    if not CONFIG_FILE.exists() or not ENV_FILE.exists():
        print("======================================================================")
        print("🚀 First-Time Setup: Welcome to Free Writing PoC! 🚀")
        print("======================================================================")
        print("It looks like this is your first time running the app or configuration is missing.")
        print(f"Configuration files will be safely isolated outside your Git repo at:\n  📁 {APP_DIR}\n")
        print("⚠️  SECURITY NOTE FOR GIT/GITHUB:")
        print("   Because these configuration files live in your User Home directory,")
        print("   they are automatically protected and cannot be leaked to GitHub via Git.")
        print("======================================================================\n")

        confirm = input("Would you like to initialize the application and configure setup now? (y/n): ").strip().lower()
        if confirm != 'y':
            print("Initialization cancelled. The application cannot run without configuration.")
            sys.exit(0)

        APP_DIR.mkdir(parents=True, exist_ok=True)
        setup_user_configuration()


def setup_user_configuration():
    """Interactive loop to collect directory paths and LLM provider credentials."""
    # Load existing config if it exists to allow selective updates, otherwise use defaults
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
    else:
        config = DEFAULT_CONFIG.copy()

    print("\n--- 📁 Storage Configuration ---")
    root_input = input(f"Enter root folder path for documents [{config['root_storage']}]: ").strip()
    if root_input:
        config["root_storage"] = str(Path(root_input).expanduser().resolve())

    Path(config["root_storage"]).mkdir(parents=True, exist_ok=True)
    print(f"✅ Root folder confirmed at: {config['root_storage']}")

    print("\n--- 🤖 LLM / AI Agent Configuration ---")
    print(f"Current configuration: {config['provider'].upper()} ({config['model']})")
    print("Select your preferred AI provider:")
    print(" [1] OpenAI")
    print(" [2] Anthropic")
    print(" [3] Local LLM (Ollama, LM Studio, etc.)")

    provider_choice = input("Enter choice (1-3, press Enter to keep current): ").strip()

    api_key = None
    # Track if they actually provided a choice, otherwise keep existing
    if provider_choice == "1":
        config["provider"] = "openai"
        config["model"] = "gpt-4o"
        api_key = input("Enter your OpenAI API Key: ").strip()
    elif provider_choice == "2":
        config["provider"] = "anthropic"
        config["model"] = "claude-3-5-sonnet-latest"
        api_key = input("Enter your Anthropic API Key: ").strip()
    elif provider_choice == "3":
        config["provider"] = "local"

        # 1. Ask for the specific local model string needed by Ollama/LM Studio
        print(f"\nEnter local model identifier (e.g., llama3, mistral, phi3) [llama3]: ")
        model_input = select_local_model_interactive()
        config["model"] = model_input if model_input else "ollama/llama3"

        # 2. Ask for the local endpoint URL
        url_input = input(f"Enter your Local LLM API URL [{config['local_llm_url']}]: ").strip()
        if url_input:
            config["local_llm_url"] = url_input
        print(f"ℹ️ Local LLM configured. Ensure your local server is running at {config['local_llm_url']}")
        # 3. Set api_key placeholder text
        print("\nEnter your Local LLM API Key")
        local_key_input = input("Leave Blank if none (common): ").strip()
        if not local_key_input == "":
            api_key = local_key_input
        else:
            api_key = "LOCAL LLM KEY NOT REQUIRED"
    # Only update the .env file if a new API key was explicitly entered
    if api_key is not None:
        with open(ENV_FILE, "w", encoding="utf-8") as env_f:
            if api_key:
                env_f.write(f"AI_API_KEY={api_key}\n")
            else:
                env_f.write("AI_API_KEY=\n# Local LLM chosen or key skipped\n")

    # Save updated preferences to config.json
    with open(CONFIG_FILE, "w", encoding="utf-8") as config_f:
        json.dump(config, config_f, indent=4)

    print(f"\n✅ Configuration updated successfully!")
    print(f"   Active Provider: {config['provider'].upper()}")
    print(f"   Active Model:    {config['model']}")
    if config['provider'] == 'local':
        print(f"   Target Endpoint: {config['local_llm_url']}")
    print("======================================================================\n")


def handle_reset_request():
    """Interactive prompt allowing users to wipe configuration and environmental secret keys."""
    print("\n======================================================================")
    print("🗑️  Configuration Reset Utility")
    print("======================================================================")
    print(f"Configuration directory: {APP_DIR}")
    print(f"  [1] Delete configuration file only ({CONFIG_FILE.name})")
    print(f"  [2] Delete environment keys file only ({ENV_FILE.name})")
    print(f"  [3] Delete EVERYTHING (Wipe entire configuration directory)")
    print(f"  [4] Cancel")

    choice = input("\nSelect an action (1-4): ").strip()

    if choice == "1":
        if CONFIG_FILE.exists():
            CONFIG_FILE.unlink()
            print(f"✅ Deleted {CONFIG_FILE.name}")
        else:
            print("ℹ️  Configuration file didn't exist.")

    elif choice == "2":
        if ENV_FILE.exists():
            ENV_FILE.unlink()
            print(f"✅ Deleted {ENV_FILE.name}")
        else:
            print("ℹ️  Environment secrets file didn't exist.")

    elif choice == "3":
        confirm = input(
            "\n⚠️ Are you absolutely sure you want to delete all configurations and keys? (y/n): ").strip().lower()
        if confirm == 'y':
            if CONFIG_FILE.exists(): CONFIG_FILE.unlink()
            if ENV_FILE.exists(): ENV_FILE.unlink()
            if APP_DIR.exists():
                try:
                    APP_DIR.rmdir()  # Only removes if empty
                except OSError:
                    pass  # Leaves directory structure if other custom files are inside
            print("✅ All application configuration files have been successfully purged.")
        else:
            print("Operation aborted.")
            sys.exit(0)
    else:
        print("Operation cancelled.")
        sys.exit(0)

    print("Application state reset. On next execution, you will be prompted to re-initialize.")
    sys.exit(0)


def load_environment():
    """Loads operational configurations and environment keys into variables."""
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)

    api_key = None
    #todo: check if model is local first, if so, do not use api key
    if ENV_FILE.exists():
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("AI_API_KEY="):
                    api_key = line.split("=", 1)[1].strip()

    return config, api_key


def select_local_model_interactive():
    """
    Presents an interactive menu to choose a popular local LLM service/model
    or enter a custom one. Returns a formatted 'provider/model' string.
    """
    predefined_models = [
        ("Ollama — Llama 3.2 (3B / 1B)", "ollama/llama3.2"),
        ("Ollama — Llama 3 (8B)", "ollama/llama3"),
        ("Ollama — Mistral (7B)", "ollama/mistral"),
        ("Ollama — Phi-3 (Mini)", "ollama/phi3"),
        ("Ollama — Gemma 2 (9B)", "ollama/gemma2"),
        ("LM Studio / Custom (OpenAI-compatible wrapper)", "openai/local-model")
    ]

    print("\n==============================")
    print("      LOCAL LLM SELECTOR      ")
    print("==============================")
    for idx, (label, _) in enumerate(predefined_models, 1):
        print(f"  [{idx}] {label}")
    print(f"  [{len(predefined_models) + 1}] Enter a custom provider/model manually")
    print("  [0] Cancel / Exit")

    total_options = len(predefined_models) + 1

    while True:
        try:
            choice = input(f"\nEnter your choice (0-{total_options}): ").strip()
            if not choice.isdigit():
                print("Please enter a valid integer number.")
                continue

            choice_idx = int(choice)
            if choice_idx == 0:
                print("Operation cancelled.")
                return None

            # Select from predefined list
            if 1 <= choice_idx <= len(predefined_models):
                selected_model_str = predefined_models[choice_idx - 1][1]
                print(f"[+] Selected model config: {selected_model_str}")
                return selected_model_str

            # Manual entry option
            elif choice_idx == total_options:
                custom_input = input(
                    "Enter custom string (format 'provider/model', e.g., 'ollama/deepseek-r1'): ").strip()
                if custom_input:
                    if "/" not in custom_input:
                        print("[-] Warning: Expected format is usually 'provider/model'. Proceeding with your input.")
                    print(f"[+] Custom model config: {custom_input}")
                    return custom_input
                print("Input cannot be empty. Please try again.")
            else:
                print(f"Invalid selection. Please choose a number between 0 and {total_options}.")

        except ValueError:
            print("Please enter a valid integer.")