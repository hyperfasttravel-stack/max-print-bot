import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

sys.path.insert(0, str(BASE_DIR))

from max_print_bot.agent import run_agent
from max_print_bot.config import load_config

if __name__ == "__main__":
    cfg = load_config(BASE_DIR / "config.yaml")
    run_agent(cfg)
