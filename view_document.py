
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

vscode_executable = None
opened_with_vscode = False

OPEN_MESSAGE = ("You are attempting to view a file. The default viewer is VS Code. \n "
                "If VS Code is not available on your machine, if will open the appropriate file viewer \n"
                )

def prompt_user_to_use_vs_code() -> bool:
    user_input = input("Would you like to open VS Code? (y/n): ").lower()
    if user_input == "y" or user_input == "yes":
        return True
    return False


def open_editor_or_folder(file_path):
    """
    Attempts to open the file in VS Code. If VS Code is unavailable or fails,
    notifies the user and opens the parent directory in the OS file explorer.
    """
    global vscode_executable, opened_with_vscode
    try:
        file_path = Path(file_path)
    except FileNotFoundError:
        print(f"[-] File: {file_path} not found.")
        sys.exit(0)

    print(OPEN_MESSAGE)

    use_vs_cose = prompt_user_to_use_vs_code()

    if use_vs_cose:
        print(f"\n[*] Checking availability of VS Code for '{file_path.name}'...")
        # Check if the 'code' command exists in system PATH
        try:
            vscode_executable = shutil.which("code")
        except (subprocess.SubprocessError, OSError) as e:
            print("[-] VS Code ('code' command) not found in system PATH.")
            print(f"error code: {e}")


    if vscode_executable:
        try:
            print("[+] VS Code found. Launching editor...")
            subprocess.run([vscode_executable, str(file_path)], check=True)
            print("[+] Successfully opened in VS Code.")
            opened_with_vscode = True
        except (subprocess.SubprocessError, OSError) as e:
            print(f"[-] VS Code found but failed to launch: {e}")


    # Fallback: Open folder in Finder / Explorer if VS Code is missing or failed
    if not opened_with_vscode:
        folder_path = file_path.parent
        print(f"\n[*] Opening folder location in system file explorer...")
        print(f"📁 Folder: {folder_path}")

        system = platform.system()
        try:
            if system == "Darwin":  # macOS Finder
                subprocess.run(["open", str(folder_path)], check=True)
            elif system == "Windows":  # Windows Explorer
                os.startfile(str(folder_path))
            else:  # Linux / Unix (GNOME/KDE/etc.)
                subprocess.run(["xdg-open", str(folder_path)], check=True)
            print("[+] File explorer opened. Select your preferred application to open the file.")
        except Exception as e:
            print(f"[-] Failed to open folder explorer: {e}")