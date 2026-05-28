# Attractive Password Generator (Tkinter)

A desktop password generator built with Python and Tkinter.
Features:
- Secure passwords (secrets)
- Policy enforcement: min uppercase/lower/digit/symbol, no repeats, no sequential chars
- Passphrase (diceware-style)
- Entropy estimate and strength label
- Attractive Tkinter UI with session history and copy-to-clipboard

## Quick start

1. Create & activate a virtual environment:
   - Windows PowerShell:
     ```powershell
     python -m venv .venv
     . .\.venv\Scripts\Activate.ps1   # or use Command Prompt: .venv\Scripts\activate.bat
     ```
   - macOS / Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

2. (Optional) Install extras:
   ```bash
   pip install -r requirements.txt
