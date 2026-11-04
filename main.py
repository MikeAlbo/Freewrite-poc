import argparse
import json
import os
from pathlib import Path
import re
import sys

# Define where the application configuration lives
APP_DIR = Path.home() / ".workspace_assistant"
CONFIG_FILE = APP_DIR / "config.json"
ENV_FILE = APP_DIR / ".env"

DEFAULT_CONFIG = {
    "root_storage": str(Path.home() / "freeWriting"),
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
        model_input = input("Enter local model identifier (e.g., llama3, mistral, phi3) [llama3]: ").strip()
        config["model"] = model_input if model_input else "llama3"

        # 2. Ask for the local endpoint URL
        url_input = input(f"Enter your Local LLM API URL [{config['local_llm_url']}]: ").strip()
        if url_input:
            config["local_llm_url"] = url_input
        print(f"ℹ️ Local LLM configured. Ensure your local server is running at {config['local_llm_url']}")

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
    if ENV_FILE.exists():
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("AI_API_KEY="):
                    api_key = line.split("=", 1)[1].strip()

    return config, api_key


def prepare_document_sandbox(filename_base, root_storage):
    """Creates a dedicated unique subdirectory folder for a new document string."""
    clean_name = re.sub(r'[^\w\-_\. ]', '_', filename_base).replace(" ", "_")
    doc_dir = Path(root_storage) / clean_name
    doc_dir.mkdir(parents=True, exist_ok=True)
    return doc_dir, clean_name


def show_welcome_screen(parser):
    """Displays a friendly greeting, application description, and the help menu."""
    welcome_text = f"""
======================================================================
🌟 Welcome to the Workspace Automation & Writing Assistant CLI tool 🌟
======================================================================
Description:
  This utility manages your local document workflow. It lets you compose 
  new files (with or without AI assistance), view existing files, parse JSON, 
  and send your work directly to AI agents using partial filename matching.

Configuration Info:
  Your active options are stored in: {CONFIG_FILE}
  Your private API keys are stored in: {ENV_FILE}

  * Note: These files reside in your User profile path (~/). Because they 
    live outside your code project directory, they are completely safe from 
    accidental code repository commits or leaking on GitHub.

Resetting/Deleting Configuration:
  If you need to change your settings or delete your keys from this machine,
  simply run this script using the '-reset' flag.
"""
    print(welcome_text)
    parser.print_help()
    sys.exit(0)


def find_files_by_regex(pattern_str, search_dir):
    """Recursively scans a directory structure for files matching a regex pattern."""
    matched_files = []
    try:
        pattern = re.compile(pattern_str, re.IGNORECASE)
    except re.error as e:
        print(f"Error: Invalid regex pattern '{pattern_str}': {e}", file=sys.stderr)
        sys.exit(1)

    for path in Path(search_dir).rglob("*"):
        if path.is_file() and pattern.search(path.name):
            matched_files.append(path)

    return sorted(matched_files)


def prompt_user_for_file(files):
    """Presents matching files to the user and gets their selection."""
    print(f"\nFound {len(files)} matching files. Please select one:")
    for idx, file_path in enumerate(files, 1):
        print(f"  [{idx}] {file_path}")
    print("  [0] Cancel")

    while True:
        try:
            choice = input("\nEnter the number of your choice: ").strip()
            choice_idx = int(choice)
            if choice_idx == 0:
                print("Operation cancelled.")
                sys.exit(0)
            if 1 <= choice_idx <= len(files):
                return files[choice_idx - 1]
            print(f"Invalid selection. Please choose a number between 0 and {len(files)}.")
        except ValueError:
            print("Please enter a valid integer.")


def main():
    # If the user is specifically trying to clear settings, run it before setup validation triggers
    if "-reset" in sys.argv:
        handle_reset_request()

    # 1. TRAP INITIALIZATION
    ensure_application_setup()

    # 2. LOAD STORED CONFIG AND KEYS
    app_config, api_key = load_environment()

    parser = argparse.ArgumentParser(
        description="App with multiple modes, regex file searching, and interactive menus.",
        add_help=True
    )

    if len(sys.argv) == 1:
        show_welcome_screen(parser)

    # CLI Architecture
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("-write", action="store_true", help="Create/write a new file (Default Mode)")
    mode_group.add_argument("-ai", dest="ai_mode", action="store_true", help="Send a file to an AI agent")
    mode_group.add_argument("-markdown", action="store_true", help="Open a given file in markdown")
    mode_group.add_argument("-js", action="store_true", help="Open a JSON file")
    mode_group.add_argument("-view", action="store_true", help="Open the original writing file")
    mode_group.add_argument("-config", action="store_true", help="Re-run interactive configuration setup menu")
    mode_group.add_argument("-reset", action="store_true",
                            help="Delete configuration files and environment secret keys")
    parser.add_argument(
        "--ai",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Toggle AI for write mode (e.g., --ai or --no-ai, defaults to true)"
    )
    parser.add_argument("-filename", "--filename", help="Target filename or partial/regex search pattern")
    args = parser.parse_args()
    # Determine mode
    active_mode = "write"
    if args.config:
        setup_user_configuration()
        sys.exit(0)
    elif args.write: active_mode = "write"
    elif args.ai_mode: active_mode = "ai"
    elif args.markdown: active_mode = "markdown"
    elif args.js: active_mode = "js"
    elif args.view: active_mode = "view"
    if active_mode != "write" and not args.filename:
        parser.error(f"The -filename argument is required when using the -{active_mode} mode.")

    # 3. RUN INTERACTIVE APP ACTIONS
    if active_mode == "write":
        base_name = args.filename if args.filename else "autogenerated_name"
        doc_dir, safe_name = prepare_document_sandbox(base_name, app_config["root_storage"])
        raw_writing_file = doc_dir / f"{safe_name}.txt"
        print(f"📁 Created Sandbox Folder: {doc_dir}")
        print(f"📝 Target Writing File:    {raw_writing_file.name}")
        print(f"🤖 LLM Provider Active:   {app_config['provider'].upper()} ({app_config['model']})")
        with open(raw_writing_file, "w", encoding="utf-8") as f:
            f.write("Draft content placeholder...")
            print(f"⏳ Awaiting processing to generate 'agent_response.md' and 'data.json' inside this folder.")
    else:
        print(f"Searching storage structure at: '{app_config['root_storage']}'...")
        matching_files = find_files_by_regex(args.filename, search_dir=app_config["root_storage"])

        if not matching_files:
            print(f"Error: No files found matching pattern '{args.filename}' inside local storage.", file=sys.stderr)
            sys.exit(1)
        elif len(matching_files) == 1:
            target_file = matching_files[0]
            print(f"Found exact match: {target_file}")
        else:
            target_file = prompt_user_for_file(matching_files)
            print(f"\nExecuting {active_mode.upper()} mode on resolved file pathway: {target_file}")