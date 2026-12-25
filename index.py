import base64
import json
import re
import smtplib
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import unquote

from max_print_bot.config import load_config
from max_print_bot.logger import get_logger

try:
    CFG = load_config()
except Exception:
    CFG = {}
LOG = get_logger("cloud_webhook", to_file=False)
MAX_API_BASE = "https://platform-" + "api2.max.ru"
SSL_CTX = ssl._create_unverified_context()

EXT_BY_MIME = {
    "application/pdf": ".pdf",
    "application/msword": ".doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.ms-excel": ".xls",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "text/plain": ".txt",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "application/zip": ".zip",
    "application/x-zip-compressed": ".zip",
}

def max_api_request(path: str, payload=None, method: str = "POST", cid: str = "-"):
    url = f"{MAX_API_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    delays = [1, 3, 7]
    token = (CFG.get("max") or {}).get("token", "")

    for attempt in range(1, 4):
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Authorization": token, "Content-Type": "application/json"},
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=15, context=SSL_CTX) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500:
                LOG.error(f"MAX API 4xx ({e.code}) on {path}", extra={"correlation_id": cid})
                return None
            LOG.warning(f"MAX API 5xx ({e.code}) attempt {attempt}/3", extra={"correlation_id": cid})
        except Exception as e:
            LOG.warning(f"MAX API network error attempt {attempt}/3: {type(e).__name__}", extra={"correlation_id": cid})

        if attempt < 3:
            time.sleep(delays[attempt - 1])
    LOG.error(f"MAX API failed after 3 attempts on {path}", extra={"correlation_id": cid})
    return None

def send_message(user_id: str, text: str, cid: str = "-") -> None:
    max_api_request(f"/messages?user_id={user_id}", {"text": text}, method="POST", cid=cid)

def resolve_target_email(cfg: dict, user_id: str) -> str:
    routes = cfg.get("routes") or {}
    return routes.get(str(user_id)) or routes.get("default") or (cfg.get("mail") or {}).get("to_addr", "")

def detect_ext_by_bytes(data: bytes) -> str:
    if data.startswith(b"%PDF"):
        return ".pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return ".gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith(b"PK\x03\x04"):
        if b"word/" in data[:2000]:
            return ".docx"
        if b"xl/" in data[:2000]:
            return ".xlsx"
        return ".zip"
    try:
        data[:1024].decode("utf-8")
        return ".txt"
    except UnicodeDecodeError:
        return ".bin"

def extract_filename(att: dict, cd_header: str, ct: str, fallback_base: str, data: bytes = b"") -> str:
    payload = att.get("payload") or {}
    raw_name = att.get("filename") or payload.get("filename") or payload.get("name") or ""
    if not raw_name and cd_header:
        m = re.search(r"filename\*=UTF-8''([^;]+)|filename=\"?([^\";]+)\"?", cd_header, re.I)
        if m:
            raw_name = unquote(m.group(1) or m.group(2) or "")

    clean_name = Path(raw_name).name if raw_name else ""
    ext = Path(clean_name).suffix.lower() if clean_name else ""
    if not ext or ext == ".bin":
        ext = EXT_BY_MIME.get(ct) or (detect_ext_by_bytes(data) if data else ".bin")
        stem = Path(clean_name).stem if clean_name else fallback_base
        return f"{stem}{ext}"
    return clean_name

def download_file_with_retry(url: str, cid: str = "-") -> tuple[bytes, str, str]:
    delays = [1, 3, 7]
    last_err = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
                data = resp.read()
                ct = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
                cd = resp.headers.get("Content-Disposition", "")
                return data, ct, cd
        except Exception as e:
            last_err = e
            LOG.warning(f"Download attempt {attempt}/3 failed: {e}", extra={"correlation_id": cid})
            if attempt < 3:
                time.sleep(delays[attempt - 1])
    raise RuntimeError(f"Не удалось скачать файл после 3 попыток: {last_err}")

def build_email_subject(prefix: str, sender_name: str, user_id: str, file_name: str, date_str: str) -> str:
    ext = Path(file_name).suffix.lower()
    return f"{prefix} {sender_name} ({user_id}) | {ext} | {date_str} | {file_name}"

def send_email_with_retry(
    cfg: dict,
    file_name: str,
    file_bytes: bytes,
    user_id: str,
    sender_name: str,
    cid: str = "-",
    target_email: str | None = None,
) -> None:
    m = cfg["mail"]
    to_addr = target_email or resolve_target_email(cfg, user_id)
    date_str = datetime.now().strftime("%Y-%m-%d")
    ext = Path(file_name).suffix.lower()

    msg = EmailMessage()
    msg["Subject"] = build_email_subject(m["subject_prefix"], sender_name, user_id, file_name, date_str)
    msg["From"] = m["from_addr"]
    msg["To"] = to_addr
    msg.set_content(
        f"Дата: {date_str}\n"
        f"Отправитель: {sender_name}\n"
        f"MAX user_id: {user_id}\n"
        f"Формат: {ext}\n"
        f"Файл: {file_name}\n"
        f"Message-ID: {cid}"
    )
    msg.add_attachment(
        file_bytes,
        maintype="application",
        subtype="octet-stream",
        filename=file_name,
    )

    delays = [1, 5, 15]
    last_err = None
    for attempt in range(1, 4):
        try:
            with smtplib.SMTP_SSL(m["smtp_host"], m["smtp_port"], timeout=30) as s:
                s.login(m["smtp_user"], m["smtp_password"])
                s.send_message(msg)
            LOG.info(f"Email sent to {to_addr}: {file_name}", extra={"correlation_id": cid})
            return
        except Exception as e:
            last_err = e
            LOG.warning(f"SMTP attempt {attempt}/3 failed: {type(e).__name__}", extra={"correlation_id": cid})
            if attempt < 3:
                time.sleep(delays[attempt - 1])
    raise RuntimeError(f"SMTP недоступен после 3 попыток: {last_err}")

def handle_update(body: dict, cfg: dict | None = None) -> None:
    active_cfg = cfg or CFG
    update_type = body.get("update_type")
    if update_type not in ("message_created", "bot_started", "bot_added"):
        return

    msg = body.get("message", {})
    msg_id = str(msg.get("id") or int(time.time()))
    sender = body.get("user") or msg.get("sender") or {}
    user_id = str(sender.get("user_id") or "")
    sender_name = sender.get("name") or sender.get("username") or user_id
    body_msg = msg.get("body") or {}
    text = (body_msg.get("text") or "").strip()
    attachments = body_msg.get("attachments") or []

    if not user_id:
        return

    allowed = [str(x) for x in (active_cfg.get("users", {}).get("allowed_ids") or [])]
    if allowed and user_id not in allowed:
        send_message(user_id, f"⛔ Нет доступа к печати. Твой ID: {user_id}", cid=msg_id)
        return

    target_email = resolve_target_email(active_cfg, user_id)

    if text == "/start":
        send_message(
            user_id,
            f"Привет! Твой ID: {user_id}\nНазначенный ящик печати: {target_email}\nОтправь файл — я перешлю его на печать.",
            cid=msg_id,
        )
        return

    if text in ("/status", "/retry", "/clear_errors"):
        cmd_tag = text.lstrip("/").upper()
        try:
            m = active_cfg["mail"]
            msg_st = EmailMessage()
            msg_st["Subject"] = f"[{cmd_tag}] {sender_name} ({user_id})"
            msg_st["From"] = m["from_addr"]
            msg_st["To"] = target_email
            msg_st.set_content(f"command {text}")
            with smtplib.SMTP_SSL(m["smtp_host"], m["smtp_port"], timeout=30) as s:
                s.login(m["smtp_user"], m["smtp_password"])
                s.send_message(msg_st)
            send_message(user_id, f"⏳ Команда {text} отправлена ({target_email})...", cid=msg_id)
        except Exception as e:
            send_message(user_id, f"⚠️ Не удалось отправить команду: {e}", cid=msg_id)
        return

    if not attachments:
        send_message(user_id, "Пришли файл (pdf, docx, xlsx, png, jpg, zip) или команду /status.", cid=msg_id)
        return

    limits = active_cfg.get("limits") or {}
    raw_allowed = limits.get("allowed_ext")
    allowed_ext = [e.lower() for e in raw_allowed] if raw_allowed else []
    blocked_ext = {".exe", ".bat", ".cmd", ".scr", ".ps1", ".vbs", ".msi"}
    max_mb = limits.get("max_file_mb") or 50
    max_bytes = max_mb * 1024 * 1024

    for idx, att in enumerate(attachments):
        try:
            file_url = (att.get("payload") or {}).get("url") or ""
            if not file_url:
                send_message(user_id, "⚠️ Нет ссылки на файл.", cid=msg_id)
                continue

            data, ct, cd = download_file_with_retry(file_url, cid=msg_id)
            if len(data) > max_bytes:
                send_message(user_id, f"⚠️ Файл слишком большой (максимум {max_mb} МБ).", cid=msg_id)
                continue

            orig_name = extract_filename(att, cd, ct, f"file_{idx}", data)
            ext = Path(orig_name).suffix.lower()
            if ext in blocked_ext or (allowed_ext and ext not in allowed_ext):
                send_message(user_id, f"⚠️ Формат «{ext}» запрещён для печати.", cid=msg_id)
                continue

            final_name = f"{user_id}_{msg_id}_{orig_name}"
            send_email_with_retry(active_cfg, final_name, data, user_id, sender_name, cid=msg_id, target_email=target_email)
            send_message(user_id, f"📥 Файл «{orig_name}» принят и передан на принтер ({target_email}).", cid=msg_id)
        except Exception as e:
            LOG.error(f"Attachment processing failed: {e}", extra={"correlation_id": msg_id})
            send_message(user_id, f"⚠️ Ошибка обработки файла: {e}", cid=msg_id)

def handler(event, context):
    body = (event or {}).get("body")
    if isinstance(body, str):
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body).decode("utf-8")
        try:
            body = json.loads(body)
        except Exception:
            body = {}
    elif not isinstance(body, dict):
        body = {}

    handle_update(body)
    return {"statusCode": 200, "body": "ok"}
