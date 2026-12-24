import json
import os
from pathlib import Path
import urllib.request
import urllib.error
import ssl

from max_print_bot.config import load_config
from max_print_bot.db import init_db, get_conn

CFG = load_config()
INBOX = Path("inbox")
INBOX.mkdir(exist_ok=True)

MAX_API_BASE = "https://platform-api2.max.ru"
MAX_TOKEN = CFG["max"]["token"]
SSL_CTX = ssl._create_unverified_context()


def max_api_request(path: str, payload=None, method: str = "POST"):
    url = f"{MAX_API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Authorization": MAX_TOKEN, "Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=15, context=SSL_CTX) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"MAX {method} {path} error:", repr(e))
        return None


def send_message(user_id: str, text: str) -> None:
    max_api_request(f"/messages?user_id={user_id}", {"text": text}, method="POST")


def save_job(user_id: str, chat_id: str, file_name: str, file_path: str, file_url: str = "") -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO jobs (user_id, chat_id, file_name, file_path, status) VALUES (?, ?, ?, ?, 'new')",
        (user_id, chat_id, file_name, file_path),
    )
    conn.commit()
    job_id = cur.lastrowid
    conn.close()
    return job_id


def download_file(url: str, dest: Path) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
            dest.write_bytes(resp.read())
        return True
    except Exception as e:
        print("Download error:", repr(e))
        return False


def handle_update(body: dict) -> None:
    update_type = body.get("update_type")

    if update_type in ("message_created", "bot_started", "bot_added"):
        msg = body.get("message", {})
        sender = body.get("user") or msg.get("sender") or {}
        user_id = sender.get("user_id")
        chat_id = body.get("chat_id") or msg.get("recipient", {}).get("chat_id")
        body_msg = msg.get("body") or {}
        text = (body_msg.get("text") or "").strip()
        attachments = body_msg.get("attachments") or []

        if not user_id:
            return

        if text == "/start":
            send_message(user_id, "Привет! Отправь файл — я отправлю его на печать и сообщу, когда будет готово.")
            return

        if not attachments:
            send_message(user_id, "Пришли файл (pdf, docx, xlsx, jpg, png).")
            return

        for att in attachments:
            att_type = att.get("type")
            payload = att.get("payload") or {}

            # В MAX вложения документа/файла могут приходить с url или file_id
            file_url = payload.get("url") or ""
            file_name = payload.get("name") or payload.get("filename") or f"{att_type}_{user_id}"

            if not file_url:
                send_message(user_id, "⚠️ Не удалось получить ссылку на файл. Попробуй ещё раз.")
                continue

            ext = Path(file_name).suffix.lower()
            if ext not in CFG["limits"]["allowed_ext"]:
                send_message(user_id, f"⚠️ Файл «{file_name}» не поддерживается.")
                continue

            dest = INBOX / f"{user_id}_{file_name}"
            if not download_file(file_url, dest):
                send_message(user_id, "⚠️ Ошибка скачивания файла.")
                continue

            save_job(str(user_id), str(chat_id or user_id), file_name, str(dest), file_url)
            send_message(user_id, f"✅ Файл «{file_name}» принят. Отправляю на печать…")


def handler(event, context):
    """Точка входа для Webhook (Yandex Cloud Function / локальный сервер)."""
    try:
        body = json.loads(event.get("body") or "{}")
    except Exception:
        body = {}

    handle_update(body)
    return {"statusCode": 200, "body": "ok"}