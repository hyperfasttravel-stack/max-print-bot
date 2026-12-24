import os
import subprocess
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

sys.path.insert(0, str(BASE_DIR))

from max_print_bot.agent import run_agent
from max_print_bot.config import load_config

def ensure_assistant_running() -> None:
    assistant_exe = BASE_DIR / "Assistant.exe"
    if not assistant_exe.exists():
        return
    try:
        res = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Assistant.exe"],
            capture_output=True,
            encoding="cp866",
            errors="ignore",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
        )
        if "Assistant.exe" not in (res.stdout or ""):
            os.startfile(str(assistant_exe))
    except Exception:
        pass

if __name__ == "__main__":
    ensure_assistant_running()
    cfg = load_config(BASE_DIR / "config.yaml")
    run_agent(cfg)
