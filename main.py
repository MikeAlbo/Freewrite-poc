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

# imports

def main():
    print("Placeholder - App run")
