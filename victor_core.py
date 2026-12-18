"""Local planning and bounded execution for VICTOR."""
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request

APPS = {"notepad": "notepad.exe", "calculator": "calc.exe", "explorer": "explorer.exe"}
FIELDS = {"mkdir": {"action", "path"}, "write_file": {"action", "path", "content"},
          "list_files": {"action", "path"}, "open_app": {"action", "app"}}
MAX_STEPS = 12
SYSTEM = """You are Victor, a Windows desktop task planner. Return ONLY a JSON object:
{"summary":"what will be delivered and any limitations","steps":[{"action":"mkdir","path":"project"},{"action":"write_file","path":"project/README.md","content":"full text"}]}
Supported actions only: mkdir(path), write_file(path,content), list_files(path), open_app(app: notepad, calculator, explorer).
Use relative paths within VictorWorkspace. No existing file overwrites, no arbitrary shell, no execution of generated programs, no deletion.
Include complete file contents. A plan is a proposal; do not claim a task is done. If unsupported, explain in summary and use an empty steps list. Do not add actions the user did not ask for. Maximum 12 steps."""

def workspace_path(root, value):
    if not isinstance(value, str) or not value or len(value) > 240:
        raise ValueError("Invalid path")
    if "\\" in value or ":" in value or value.startswith("/") or "\x00" in value:
        raise ValueError("Use relative forward-slash paths")
    for part in value.split("/"):
        if part in ("", "..") or (part == "." and value != ".") or part.endswith((" ", ".")) and part != ".":
            raise ValueError("Unsafe path component")
        if re.search(r'[<>\"|?*\x00-\x1f]', part) or re.match(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)", part, re.I):
            raise ValueError("Reserved filename")
    base = root.resolve()
    target = (base / value).resolve()
    if not target.is_relative_to(base):
        raise ValueError("Path leaves workspace")
    return target

def validate(plan, root):
    if not isinstance(plan, dict) or set(plan) != {"summary", "steps"}:
        raise ValueError("Invalid plan structure")
    if not isinstance(plan["summary"], str) or not plan["summary"] or len(plan["summary"]) > 8000:
        raise ValueError("Invalid summary")
    steps = plan["steps"]
    if not isinstance(steps, list) or len(steps) > MAX_STEPS:
        raise ValueError("Invalid step count")
    total = 0
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get("action"), str):
            raise ValueError("Invalid step")
        action = step["action"]
        if action not in FIELDS or set(step) != FIELDS[action]:
            raise ValueError("Unsupported action or arguments")
        if action == "open_app":
            if not isinstance(step["app"], str) or step["app"] not in APPS:
                raise ValueError("Unknown app")
        else:
            target = workspace_path(root, step["path"])
            if action == "write_file":
                if target == root.resolve() or not isinstance(step["content"], str):
                    raise ValueError("Invalid file")
                total += len(step["content"].encode("utf-8"))
    if total > 250_000:
        raise ValueError("Plan exceeds file-content limit")
    return plan

def plan_task(task, model, root):
    if not task.strip():
        raise ValueError("Enter a task")
    if not model.strip():
        raise ValueError("Enter the installed Ollama model name")
    payload = {"model": model.strip(), "stream": False, "format": "json",
               "messages": [{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": task}],
               "options": {"temperature": 0.1}}
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    # Ignore system HTTP proxy settings: the model endpoint is loopback only.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=180) as response:
        result = json.loads(response.read(2_000_000))
    return validate(json.loads(result["message"]["content"]), root)

def execute(plan, root, log, cancelled=lambda: False):
    validate(plan, root)
    root.mkdir(parents=True, exist_ok=True)
    for i, step in enumerate(plan["steps"], 1):
        if cancelled():
            log("Stopped before next step; completed changes remain.")
            return False
        action = step["action"]
        log(f"{i}/{len(plan['steps'])} | {action}")
        if action == "open_app":
            if os.name != "nt":
                raise RuntimeError("Windows required for application launch")
            # Fixed executable path; never accept command lines from the model.
            executable = Path(os.environ.get("SystemRoot", r"C:\Windows"))
            if step["app"] == "explorer":
                executable = executable / "explorer.exe"
                args = [str(executable), str(root)]
            else:
                executable = executable / "System32" / APPS[step["app"]]
                args = [str(executable)]
            subprocess.Popen(args, shell=False)
            log("Launch requested: " + step["app"])
        else:
            p = workspace_path(root, step["path"])
            if action == "mkdir":
                p.mkdir(parents=True, exist_ok=True)
                if not p.is_dir():
                    raise RuntimeError("Directory verification failed")
                log("Directory ready: " + str(p))
            elif action == "write_file":
                # Exclusive creation avoids accidental overwrites.
                with p.open("x", encoding="utf-8", newline="") as f:
                    f.write(step["content"])
                if p.read_bytes() != step["content"].encode("utf-8"):
                    raise RuntimeError("File verification failed")
                log("Created and verified: " + str(p))
            elif action == "list_files":
                entries = sorted(x.name for x in p.iterdir())
                log("\n".join(entries[:200]) or "(empty)")
                if len(entries) > 200:
                    log("Listing truncated to 200 entries.")
    return True

def demo_plan():
    return {"summary": "Create a new sample project folder and a verified README. Existing files will not be overwritten.",
            "steps": [{"action": "mkdir", "path": "victor-demo"},
                      {"action": "write_file", "path": "victor-demo/README.md",
                       "content": "# Victor demo\nCreated through an approved VICTOR task.\n"},
                      {"action": "list_files", "path": "victor-demo"}]}
