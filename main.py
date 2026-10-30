"""
Steps to Complete:
1. Check to find a parent folder to store ALL writing
2. If folder - use, else: ask to create a folder (needed to proceed)
3. Prompt the user for what is about to happen in the app
4. Prompt user for title - default to day's date + 'freewrite'
5. Create a folder with a title in the parent directory
6. Touch file with title
7. Open the default text editor for device
8. Prompt the user to re-run the app with the "-ai" flag and filename
9. AI workflow
    9a. Store API credentials in a seperate file, not added to git.
    9b. use LiteLLM to access AI API (local, openAPI)
    9c. Model prompt - prompt for AI to analysis user text and return 2 separate files (Markdown, JSON)
    9d. Parse the returned responses
    9e. Store the JSON in a JSON file, the Markdown in a Markdown file
    9f. Open the Markdown File
10. Prompt the user of errors
11. Prompt the user when the application is complete.


"""
from ast import Str
from importlib.resources import path

# imports
from litellm import completion
from pathlib import Path
from typing import List, Dict

# FreeWrite Folder Name
FREEWRITEFOLDER = "freeWriting"

def main():
    print("Welcome to FreeWrite PoC")

    folder = Path(FREEWRITEFOLDER)
    cwd = Path.cwd()
    folder_path = cwd.joinpath(folder.name)

    if folder_path.is_dir():
        print("Folder exists")
    else:
        setup_completed = setup_flow(folder_path)
        if setup_completed:
            print("Setup Completed")
        else:
            print("FreeWrite Setup Exited")




def setup_flow(folder_path: Path) -> bool:
    print(f"\n TO USE the program, a folder: {FREEWRITEFOLDER} will be created in the current directory. ")
    answer = input('Enter "e" or "exit" to  exit the application without creating a new folder. Any other input will continue.')
    if answer == "e" or answer == "exit":
        return False

    try:
        Path(folder_path).mkdir(parents=True, exist_ok=True)
        return True
    except FileExistsError:
        print("Folder already exists")
        return False
    except PermissionError:
        print("Permission denied")
        return False
    except (FileNotFoundError, IsADirectoryError):
        print("Folder not exists")
        return False



def launch_writing_app():
    print("Launching app")

def launch_ai_synthesis():
    print("Launching AI synthesis")

def launch_markdown_viewer():
    print("Launching Markdown viewer")

def launch_json_viewer():
    print("Launching JSON viewer")

def launch_freewrite_viewer():
    print("Launching FreeWrite viewer")
