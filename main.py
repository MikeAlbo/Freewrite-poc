import argparse
from pathlib import Path
import sys

from CLIHelpers import cli_helpers
from CLIHelpers.cli_helpers import prepare_document_sandbox, show_welcome_screen, find_files_by_regex, \
    prompt_user_for_file, generate_file_name, clean_path_output, verify_unique_filename
from configApp.app_setup import ensure_application_setup, setup_user_configuration, handle_reset_request, \
    load_environment
from writing_app import launch_writing_environment
from view_document import open_editor_or_folder
from ai_service import call_ai_services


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
    mode_group.add_argument("-write", "-w", action="store_true", help="Create/write a new file (Default Mode)")
    mode_group.add_argument("-analysis", dest="analysis_mode", action="store_true", help="Send a file to an AI agent")
    mode_group.add_argument("-markdown", "-md", action="store_true", help="Open a given file in markdown")
    mode_group.add_argument("-js","-json", action="store_true", help="Open a JSON file")
    mode_group.add_argument("-view", action="store_true", help="Open the original writing file")
    mode_group.add_argument("-config", action="store_true", help="Re-run interactive configuration setup menu")
    mode_group.add_argument("-reset", action="store_true",
                            help="Delete configuration files and environment secret keys")
    parser.add_argument(
        "--ai",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Toggle AI for write mode (e.g. --no-ai will not send to AI, defaults to true)"
    )
    parser.add_argument("-filename", "--filename", "-f", "--f", help="Target filename or partial/regex search pattern")
    args = parser.parse_args()
    # Determine mode
    active_mode = "write"
    if args.config:
        setup_user_configuration()
        sys.exit(0)
    elif args.write: active_mode = "write"
    elif args.analysis_mode: active_mode = "analysis"
    elif args.markdown: active_mode = "markdown"
    elif args.js: active_mode = "js"
    elif args.view: active_mode = "view" #todo: refactor to read
    if active_mode != "write" and not args.filename:
        parser.error(f"The -filename argument is required when using the -{active_mode} mode.")

    # 3. RUN INTERACTIVE APP ACTIONS
    if active_mode == "write":
        #todo: extract into separate function
        base_name = generate_file_name(args.filename)
        verified_base_name, does_file_exist = verify_unique_filename(base_name, app_config["root_storage"])
        if does_file_exist:
            print("Opening existing file...")
            existing_file_path = f"{app_config["root_storage"]}/{verified_base_name}"
            launch_writing_environment(existing_file_path)
            print("Sending to AI LLM")  # todo: build prompt function to confirm send with error handle
            call_ai_services(existing_file_path, config=app_config, api_key=api_key)
        else:
            doc_dir, safe_name = prepare_document_sandbox(verified_base_name, app_config["root_storage"])
            raw_writing_file = doc_dir / f"{safe_name}.txt"
            print(f"\n------\n📁 Creating Folder: {doc_dir}")
            print(f"📝 New Writing File:    {raw_writing_file.name}")
            if args.ai:
                print(f"🤖 LLM Provider Active:   {app_config['provider'].upper()} ({app_config['model']})\n------\n ")
            else:
                print("Will not automatically send to AI LLM. \n------\n ")

            with open(raw_writing_file, "w", encoding="utf-8") as f:
                f.write("")
                # print(f"⏳ Awaiting processing to generate 'agent_response.md' and 'data.json' inside this folder.")
            launch_writing_environment(raw_writing_file)
            # handle --no-ai flag in writing mode
            if not args.ai:
                # todo: create better end message for user with instructions
                print("will not send to AI LLM")
                print(args.__dict__) #todo: remove
                sys.exit(0)
            print("Sending to AI LLM") #todo: build prompt function to confirm send with error handle
            call_ai_services(raw_writing_file, config=app_config, api_key=api_key)
    elif active_mode == "analysis":
        base_name = generate_file_name(args.filename)
        verified_base_name, does_file_exist = verify_unique_filename(base_name, app_config["root_storage"])
        full_path = app_config["root_storage"] + "/" + verified_base_name
        if does_file_exist:
            print(f"Full path: {full_path}")
            call_ai_services(full_path, config=app_config, api_key=api_key)
        else:
            print(f"File {base_name} does not exist")
            sys.exit(1)
    else:
        print(f"\nSearching storage structure at: '{app_config['root_storage']}'...\n")

        # set file extension for regex search
        extension = None
        if active_mode == "view": extension = ".txt"
        elif active_mode == "markdown": extension = ".md"
        elif active_mode == "js": extension = ".json"

        # return all files under the root dir, with the given file extension
        matching_files = find_files_by_regex(args.filename, search_dir=app_config["root_storage"], extension=extension)

        # handle file selection from returned list of files
        if not matching_files:
            print(f"\n-------\nError: No files found matching pattern '{args.filename}' inside local storage.\n------\n", file=sys.stderr)
            sys.exit(1)
        elif len(matching_files) == 1:
            target_file = matching_files[0]
            print(f"\n ------ \nFound exact match: {clean_path_output(target_file)}\n ------\n")
        else:
            target_file = f"{app_config["root_storage"]}/{prompt_user_for_file(matching_files)}"

            print(f"\nExecuting {active_mode.upper()} mode on resolved file pathway: {target_file}")

        # control opening of file or folder in appropriate view
        if active_mode == "view":
            launch_writing_environment(target_file)
        else:
            open_editor_or_folder(target_file)