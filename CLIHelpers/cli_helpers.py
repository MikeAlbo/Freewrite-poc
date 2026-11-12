import datetime
import re
import sys
from pathlib import Path
from typing import Tuple

# Define where the application configuration lives
APP_DIR = Path.home() / ".freeWritingPoC"
CONFIG_FILE = APP_DIR / "config.json"
ENV_FILE = APP_DIR / ".env"


def prepare_document_sandbox(filename_base, root_storage):
    """Creates a dedicated unique subdirectory folder for a new document string."""
    clean_name = re.sub(r'[^\w\-_. ]', '_', filename_base).replace(" ", "_")
    doc_dir = Path(root_storage) / clean_name
    doc_dir.mkdir(parents=True, exist_ok=True) #todo: if dir exist use dir, else create new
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


# def find_files_by_regex(pattern_str, search_dir):
#     """Recursively scans a directory structure for files matching a regex pattern."""
#     matched_files = []
#     try:
#         pattern = re.compile(pattern_str, re.IGNORECASE)
#     except re.error as e:
#         print(f"Error: Invalid regex pattern '{pattern_str}': {e}", file=sys.stderr)
#         sys.exit(1)
#
#     for path in Path(search_dir).rglob("*"):
#         if path.is_file() and pattern.search(path.name):
#             matched_files.append(path)
#
#     return sorted(matched_files)

def find_files_by_regex(pattern_str, search_dir, extension=None):
    """
    Recursively scans a directory structure for files matching a regex pattern
    and an optional file extension (e.g., '.md', 'js', '.txt').
    """
    matched_files = []
    try:
        pattern = re.compile(pattern_str, re.IGNORECASE)
    except re.error as e:
        print(f"Error: Invalid regex pattern '{pattern_str}': {e}", file=sys.stderr)
        sys.exit(1)

    # Normalize extension if provided (ensure it starts with a dot and is lowercase)
    norm_ext = None
    if extension:
        norm_ext = extension if extension.startswith(".") else f".{extension}"
        norm_ext = norm_ext.lower()

    for path in Path(search_dir).rglob("*"):
        if path.is_file() and pattern.search(path.name):
            # If an extension filter is set, check it before adding
            if norm_ext is None or path.suffix.lower() == norm_ext:
                matched_files.append(path)

    return sorted(matched_files)


def prompt_user_for_file(files):
    """Presents matching files to the user and gets their selection."""
    print(f"\nFound {len(files)} matching files. Please select one:")
    for idx, file_path in enumerate(files, 1):
        print(f"  [{idx}] {clean_path_output(file_path)}")
    print("  [0] Cancel")

    while True:
        try:
            choice = input("\nEnter the number of your choice: ").strip()
            choice_idx = int(choice)
            if choice_idx == 0:
                print("Operation cancelled.")
                sys.exit(0)
            if 1 <= choice_idx <= len(files):
                return clean_path_output(files[choice_idx - 1])
            print(f"Invalid selection. Please choose a number between 0 and {len(files)}.")
        except ValueError:
            print("Please enter a valid integer.")


def generate_file_name(file_name: str | None = None) -> str:
    """
        If a file name is provided, return filename
        If a file name is not provided, generate a filename ("freeWriting-<timestamp>"), return
    """
    return file_name if file_name else "freeWriting-" + datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")


def clean_path_output(full_path:str) -> str:
    """clean the file path for displaying to the user"""
    path = Path(full_path)
    return f"{path.parent.name}/{path.name}"

def verify_unique_filename(filename:str, search_dir: str) -> Tuple[str, bool]:
    matched_files = find_files_by_regex(filename, search_dir)
    if len(matched_files) == 0:
        return filename, False

    # handle filename exists
    print(f"\nConflict Warning: '{filename}' already exists.")
    print("  [1] Select/View existing file")
    print("  [2] Enter a new filename")
    print("  [3] Use timestamped version (name + date_time)")
    print("  [0] Cancel and exit")

    while True:
        choice = input("\nEnter choice (0-3): ").strip()
        if choice == "0":
            print("Operation cancelled.")
            sys.exit(0)
        elif choice == "1":
            return prompt_user_for_file(matched_files), True
        elif choice == "2":
            new_name = input("Enter new filename: ").strip()
            if new_name:
                return new_name, False
            print("Filename cannot be empty.")
        elif choice == "3":
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            p = Path(filename)
            new_filename = f"{p.stem}_{timestamp}{p.suffix}"
            modified_path = new_filename
            print(f"Generated timestamped name: {new_filename}")
            return modified_path, False
        else:
            print("Invalid choice. Please enter 0, 1, 2, or 3.")