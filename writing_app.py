# writing app

import tkinter as tk
from tkinter import messagebox
from pathlib import Path


def launch_writing_environment(filename):
    """
    Launches a minimalist, distraction-free writing environment.

    Args:
        filename (str or Path): The file to read from and write back to.
        blocking (bool): If True, blocks the calling thread until the window closes.
                         If False, runs the editor in a background thread.
    """
    file_path = Path(filename)

    def run_editor():
        root = tk.Tk()
        root.title(f"Writing Environment — {file_path.name}")
        root.geometry("1000x850")

        # Create a plain text area without spell check, grammar checking, or autocomplete extras
        text_area = tk.Text(
            root,
            wrap=tk.WORD,
            font=("Georgia", 16),
            bd=0,
            highlightthickness=0,
            padx=20,
            pady=20,
            undo=True
        )
        text_area.pack(expand=True, fill=tk.BOTH)

        # Load existing file content if it already exists
        if file_path.exists():
            try:
                content = file_path.read_text(encoding="utf-8")
                text_area.insert("1.0", content)
            except Exception as e:
                messagebox.showerror("Read Error", f"Could not read file: {e}")

        def save_and_close():
            """Automatically saves the content to the file when the window is closed."""
            try:
                # Get all text up to the end, removing the trailing newline tkinter adds
                content = text_area.get("1.0", "end-1c")
                file_path.write_text(content, encoding="utf-8")
            except Exception as e:
                messagebox.showerror("Save Error", f"Could not save file: {e}")
            root.destroy()

        # Intercept the close (X) button to trigger auto-save
        root.protocol("WM_DELETE_WINDOW", save_and_close)

        # Focus on text area immediately
        text_area.focus_set()
        root.mainloop()

    run_editor()

