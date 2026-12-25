from __future__ import annotations

import os
import sys
from pathlib import Path
import yaml

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent

def load_config(config_path: Path | None = None) -> dict:
    path = config_path or (BASE_DIR / "config.yaml")
    cfg = {}
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}

    cfg.setdefault("max", {})
    cfg.setdefault("mail", {})
    cfg.setdefault("printer", {})
    cfg.setdefault("limits", {})
    cfg.setdefault("storage", {})
    cfg.setdefault("users", {})

    if os.getenv("MAX_TOKEN"):
        cfg["max"]["token"] = os.getenv("MAX_TOKEN")
    if os.getenv("SMTP_PASSWORD"):
        cfg["mail"]["smtp_password"] = os.getenv("SMTP_PASSWORD")

    validate_config(cfg)
    return cfg

def validate_config(cfg: dict) -> None:
    if not (cfg.get("max") or {}).get("token"):
        raise ValueError("Ошибка конфигурации: не задан max.token (или env MAX_TOKEN)")
    mail = cfg.get("mail") or {}
    for key in ("smtp_host", "smtp_port", "smtp_user", "smtp_password", "from_addr", "to_addr"):
        if not mail.get(key):
            raise ValueError(f"Ошибка конфигурации: не задан mail.{key}")
