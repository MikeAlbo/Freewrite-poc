# Freewrite PoC

Freewrite PoC is a work-in-progress desktop writing tool. Write freely in a minimal text editor, then optionally ask a configured AI provider to summarize ideas and return Markdown and structured JSON alongside the original writing.

## Requirements

- Python 3.12 or newer.
- A working Tkinter installation (used for the writing window).
- An internet connection and provider credentials for a remote AI provider, or a running compatible local LLM server if using a local model.

Install the project's dependencies from `requirements.txt` in a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows, create and activate the environment with `py -3.12 -m venv .venv` and `.venv\Scripts\activate`, then run `python -m pip install --upgrade pip` and `python -m pip install -r requirements.txt`.

## First run and configuration

Start the app from the project directory:

```bash
python freewrite-poc.py
```

On first run, confirm initialization, choose a document storage folder, and select a provider. The default storage folder is `~/.freeWritingPoC` (your home directory’s `.freeWritingPoC` folder). Choose a provider explicitly during initial setup so the app creates its environment file:

- **OpenAI**: uses the configured `gpt-4o` model; enter an OpenAI API key.
- **Anthropic**: setup accepts an Anthropic key and selects a Claude model. See [Current limitations](#current-limitations) before relying on this option.
- **Local LLM**: select a model and endpoint. The default endpoint is `http://localhost:11434`; have the server and selected model ready before analysis.

Configuration is stored outside the project in `~/.freeWritingPoC/config.json`; the provider key (if applicable) is stored in `~/.freeWritingPoC/.env`. The key file is plain text, so protect access to your user account and do not share or commit it. The default document storage location is the same directory, but you can select a different storage folder during setup.

To change the storage folder or provider later, run:

```bash
python freewrite-poc.py -config
```

## Write and analyze

Create a new document and automatically offer it for AI analysis after writing:

```bash
python freewrite-poc.py -w --filename "morning-pages"
```

The app opens a simple Tkinter writing window. Text is saved when you close the window. If you omit `--filename`, the app generates a timestamped name. A new document is stored in its own folder, for example:

```text
~/.freeWritingPoC/morning-pages/
├── morning-pages.txt
├── morning-pages.md   # AI response, if generated
└── morning-pages.json # structured AI data, if generated
```

After the editor closes, the app asks before sending the document contents to the selected provider. To write without automatically starting an AI request:

```bash
python freewrite-poc.py -w --filename "private-notes" --no-ai
```

To analyze a previously saved file:

```bash
python freewrite-poc.py -analysis --filename "morning-pages"
```

Analysis also asks for confirmation before sending the selected file. The AI prompt is intended to identify and synthesize ideas, make connections, and suggest questions for further reflection. Its response is saved as a Markdown file and a JSON file beside the source text. Running analysis again for the same source replaces those same-name output files.

## Other commands

Use `--help` to see the available options. Initial setup runs before CLI options are parsed, so the first `--help` invocation also starts setup. Once setup is complete, running with no arguments displays the welcome screen and help. For the file-selection modes below, `--filename` (or `-f`) is a case-insensitive regular-expression search against filenames; if several files match, the app asks you to choose one.

```bash
python freewrite-poc.py -view -f "morning-pages"  # Open matching original text in the writing window
python freewrite-poc.py -md -f "morning-pages"    # Open a matching Markdown file or its folder
python freewrite-poc.py -json -f "morning-pages"  # Open a matching JSON file or its folder
python freewrite-poc.py -reset                    # Interactively remove configuration and/or keys
```

The Markdown and JSON commands ask whether to open the file in VS Code; if that is unavailable or declined, the app opens its containing folder in the system file browser. Reset only removes configuration/key files; it does not delete saved writing or analysis files.

## Basic concepts

- **Writing**: `-w` creates a plain `.txt` document and opens it in the distraction-free editor. Closing the window saves the text.
- **Analysis**: AI analysis is optional and requires confirmation. The configured prompt requests a reflective Markdown response plus structured JSON data.
- **Storage**: Each new document has a folder of its own. Its source text and generated outputs share the same folder.
- **Configuration**: Provider, model, and storage settings live in `config.json`; the provider key lives separately in `.env`, outside the project directory.

## Current limitations

This is a proof of concept; expect rough edges. In particular:

- `--no-ai` is honored when creating a new document, but the existing-document path in write mode still starts the AI flow. Use `-view` to open an existing text file without starting analysis.
- Although setup offers Anthropic, the current AI request code handles provider credentials incompletely; OpenAI and local-model workflows are the primary configured paths.
- The local-model check calls the server’s `/api/tags` endpoint and looks for the selected model there. A local server that does not provide this Ollama-style endpoint may fail the check, even if its model API is otherwise compatible.
- Re-running analysis overwrites the corresponding `.md` and `.json` files without a backup.
