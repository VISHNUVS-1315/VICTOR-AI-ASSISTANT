# VICTOR — Local Agent v0.4

This prototype preserves the approved small ARC Reactor HTML interface and embeds its existing background. It runs as a local web application in the default Windows browser, not a native EXE. Keep it for personal use; the supplied character artwork is not licensed by this project for redistribution.

## Start on Windows
1. Clone this repository once using Git for Windows: `git clone https://github.com/VISHNUVS-1315/VICTOR-AI-ASSISTANT.git`. Open the cloned folder.
2. Install Python 3.10+ and Ollama if needed. Start Ollama. In PowerShell, run `ollama list`. If `qwen3.5:9b` is missing, run `ollama pull qwen3.5:9b` (requires internet for the initial download). If the model tag is unavailable, set `$env:VICTOR_MODEL = 'your-installed-model:tag'` in PowerShell and run `python agent.py` from the cloned folder instead.
3. Double-click `start-victor.bat`, or run `python agent.py`. Open `http://127.0.0.1:8769/` if the browser does not launch. Do not open `index.html` directly: the server injects the session token and serves the API.
4. ONLINE means Ollama reports the configured model is installed. Click it for status and task history. Typed chat and task planning use the real local model, not a demo. Click the plan's **Approve & implement** button to execute. Cancel or close the overlay as appropriate. Plans expire after 10 minutes. To stop the server, press Ctrl+C in its console.

## Try these commands
- What is the difference between CAD and CAE? (chat reply)
- Create a folder called `ProjectNotes` and a text file inside it called `ideas.txt` with three robotics project ideas. (preview, approve, and verify)
- List the files in my Victor workspace.
- Open Calculator. (Windows only)

Workspace: `%USERPROFILE%\VictorWorkspace`. The model can propose creating folders, writing new files, reading workspace text, listing folders, and launching a few fixed Windows apps. It cannot overwrite files, delete, run shell commands or generated programs, access arbitrary file paths, or elevate permissions. Approval is for exactly the server-stored plan, not arbitrary actions submitted by the browser. If a step fails, execution stops; previously completed steps remain. File writes are verified by reading bytes back. App launching is requested, not independently verified. Review generated file contents before approval; the model can make mistakes. Run as a standard Windows user. No always-on admin privileges.

## Voice
Replies use Windows System.Speech to generate real WAV audio on demand, played through the existing audio-reactive waveform. Installed Windows voices determine language and quality. Speech may fail on systems without the speech component; text remains available.

For optional **offline voice commands**, install Vosk (`python -m pip install vosk`) in the same Python environment. Download and extract a compatible recognition model from https://alphacephei.com/vosk/models, then in PowerShell (change the example path):

```powershell
$env:VICTOR_VOSK_MODEL = 'D:\models\vosk-model-small-en-us-0.15'
python agent.py
```

Press the mic, speak, and press again (or let 8 seconds elapse). Audio stays on the local server; transcribed text is placed in the input for review, then press send. Recognition language depends on the selected model. Microphone permission is required. Browser mic and Windows TTS were not tested on a Windows host here. No cloud speech service is required. Optional Vosk and its model are not bundled.

## Data and limitations
The local history of up to 100 tasks/replies is saved in `%USERPROFILE%\.victor-agent\history.json` (plain text); the last few turns are used as context. Stop the app and remove that file if you want to erase history. Set `VICTOR_WORKSPACE` and `VICTOR_DATA` environment variables to change locations. The server listens only on 127.0.0.1 and uses a random per-process token. Do not expose it publicly or run it as administrator. This is an initial bounded agent, not a full computer-use agent: screenshot understanding, mouse/keyboard automation, broad app control, automatic coding/test/debug loops and permission-gated administrator operations are future modules. The old Tkinter entry point has been replaced with a compatibility launcher. Both python victor.py and python agent.py now launch the same HTML Arc Reactor interface. The original Tkinter code is available in earlier Git commits. No local history or credentials should be committed.

## Tests
`python -m unittest -v test_agent.py` runs local safety and execution tests using a mocked model. A real Ollama model and Windows hardware are required for an end-to-end device test.

## Update without ZIP files
Close the previous VICTOR server (Ctrl+C). Double-click `update-and-launch.bat` in the cloned repository to fast-forward main from origin, run the backend tests, and launch the app. It refuses to update with tracked local changes, does not force-reset, and stops on a pull or test failure. For offline use, run `start-victor.bat` without checking GitHub. For manual updates: `git pull --ff-only origin main`, then `python agent.py`. Updates need internet; inference uses the local Ollama model. Review the repository's changes before running code from it. Personal workspace/history live outside the repo and are not replaced by a pull.


## Seeing an old interface?
Close old VICTOR windows and stop the previous server with Ctrl+C. In this clone, run `git pull --ff-only origin main`, then `start-victor.bat`. Both entry points now launch the final HTML interface. The browser tab title reads `VICTOR — Arc Reactor v0.4`; open `http://127.0.0.1:8769/` and press Ctrl+F5 if an old page remains. Avoid launching a desktop shortcut that points to a different folder.

## v0.4 Auto Agent
The default local model remains qwen3.5:9b. Auto-execute safe tasks is enabled by the visible checkbox; turn it off for a rough plan and approval every time. Auto tasks are limited to new workspace files/folders, reads and inventory, Python syntax checks (never executes generated code), and a laptop status report. Any plan containing app launching still needs explicit approval. Each run produces a persistent JSON report with actual tool outputs, timing, and success/failure in the local data directory's reports folder. Open ONLINE/status > Task reports to view or download reports; ONLINE/status > Automations creates or removes recurring read-only system or folder reports. Schedules persist locally and run only while the server is running; missed intervals are coalesced on restart. No unrestricted desktop control, admin elevation, external messages, or arbitrary shell execution. No additional LLM installation is needed. The UI still uses the approved small reactor and supplied background. Run `python -m unittest -v test_agent.py` for regression coverage. Windows voice, hardware monitoring, and actual model inference require device testing.

## v0.4 desktop and voice
The normal launcher still uses the same Qwen model. Windows Speech is now the built-in offline STT fallback if the appropriate installed Windows speech recognizer is available; Vosk remains optional and its model is cached. Voice input is reviewed before sending. Replies use the existing Windows TTS waveform. Run setup-desktop.bat once for optional PyAutoGUI and Pillow. Desktop inspection, screenshot analysis, mouse move/click/scroll, typing printable ASCII and approved keys/shortcuts use a separate visible approval plan with exact target window titles. After approval switch windows within 5 seconds. Only supported non-elevated Windows apps can receive input; mouse points must be in the visible target window on the primary screen. Move mouse to a corner to trigger PyAutoGUI failsafe; Stop task stops between steps, not necessarily an ongoing model call. Screen capture is single-use approval; screenshots are resized and sent only to the local Ollama model if it supports images; textual descriptions are retained in local reports. Do not capture passwords/private data. No fully autonomous visual clicking or unrestricted PC control. For coding ask to repair broken.py into fixed.py: up to two syntax-check attempts, new file only; original unchanged. Trusted existing test_*.py can run after standalone explicit approval, with file hash check and 45-second parent-process timeout. This is NOT sandboxed and imported code may access the user's files or spawn children; run only personally reviewed code. Do not run generated/untrusted code. For admin use ask to open administrator console; UAC remains manual, no elevated agent execution. VICTOR refuses to start elevated. Windows hardware, vision model compatibility, speech packs and actual foreground automation require device testing. Fixed Windows path normalization in test fixtures and workspace path checks after v0.3 CI failures.
