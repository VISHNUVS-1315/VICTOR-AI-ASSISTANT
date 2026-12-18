# VICTOR AI ASSISTANT — Sovereign Edition

A fresh Windows desktop agent foundation with an emerald-black Doctor Doom-inspired command center, original animated vector artwork, local AI planning and explicit execution approval.

## Quick start

1. Install Python 3.11+ for Windows (with Tcl/Tk).
2. Install/start Ollama separately. Run `ollama list` and choose an installed chat model. The default UI value is `qwen3.5:9b`; edit it if your installed tag differs.
3. Clone this repo and double-click `start-victor.bat`, or run `python victor.py`.
4. Use **Load demo** to test the application without Ollama, or enter a task and select **Generate rough plan**.
5. Review the complete JSON preview (including proposed file contents) and click **Approve & implement**. Confirm execution. Inspect logs and open the workspace.

Files are created under your home directory in `VictorWorkspace`. Existing files are never overwritten by the agent. The demo is intentionally not repeatable until its existing README is manually removed or moved.

## Current functionality (v0.1)

- Native Tkinter desktop dashboard; emerald/black color scheme, animated rings and original hooded armored-mask portrait.
- Local Ollama chat API; JSON task proposal with strict action validation.
- Approved folder creation, new text/code file creation, directory listing and launch of Notepad, Calculator or Explorer.
- File content verification; stop between steps; visible execution log. Failed or interrupted plans may leave completed steps on disk.
- Separate **Admin console (UAC)** button opens an interactive elevated PowerShell if the user accepts Windows UAC. The model cannot execute commands there. Do not launch the whole application as administrator.
- No paid API or Python package dependency. Model inference resource usage depends on Ollama and the model.

## Limitations

This is an initial desktop agent, not a full computer-use agent. The rough plan is a structured preview, not a live application mockup. No general mouse/keyboard automation, voice, unrestricted shell, automated code execution, screen vision, or automatic installation yet. No custom trained model; the agent uses an existing local Ollama model. The artwork is vector-based, not official Marvel artwork. No Marvel affiliation.

## Tests

`python -m unittest -v`

Windows CI is configured to compile the Python sources and test the bounded execution core. The interactive UI, Windows app launch, UAC and local model require manual testing on the target laptop.
