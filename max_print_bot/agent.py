from __future__ import annotations

import email
import imaplib
import json
import re
import socket
import ssl
import subprocess
import time
import urllib.error
import urllib.request
from email.header import decode_header
from pathlib import Path

from .config import BASE_DIR, load_config
from .db import cleanup_old_jobs, get_conn, get_db_path, init_db
from .logger import get_logger
from .printer import print_file

socket.setdefaulttimeout(60)

INBOX_DIR = BASE_DIR / "inbox"
INBOX_DIR.mkdir(exist_ok=True)
SSL_CTX = ssl._create_unverified_context()
LOG = get_logger("print_agent", to_file=True)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def decode_mime(value: str) -> str:
    if not value:
        return ""
    res = []
    for text, enc in decode_header(value):
        if isinstance(text, bytes):
            res.append(text.decode(enc or "utf-8", errors="ignore"))
        else:
            res.append(text)
    return "".join(res)


def notify_user(cfg: dict, user_id: str, text: str, cid: str = "-") -> bool:
    if not user_id:
        return False
    base = "https://platform-" + "api.max.ru"
    url = f"{base}/messages?user_id={user_id}"
    data = json.dumps({"text": text}).encode("utf-8")
    delays = [1, 3, 7]

    for attempt in range(1, 4):
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Authorization": cfg["max"]["token"], "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15, context=SSL_CTX):
                return True
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500:
                LOG.error(f"MAX notify 4xx ({e.code})", extra={"correlation_id": cid})
                return False
            LOG.warning(f"MAX notify 5xx ({e.code}) attempt {attempt}/3", extra={"correlation_id": cid})
        except Exception as e:
            LOG.warning(f"MAX notify error attempt {attempt}/3: {type(e).__name__}", extra={"correlation_id": cid})
        if attempt < 3:
            time.sleep(delays[attempt - 1])
    return False


def get_windows_printers() -> list[str]:
    try:
        import winreg
        printers = []
        key_path = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Print\Printers"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            count = winreg.QueryInfoKey(key)[0]
            for i in range(count):
                printers.append(winreg.EnumKey(key, i))
        if printers:
            return printers
    except Exception:
        pass
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", "Get-Printer | Select-Object -ExpandProperty Name"],
            capture_output=True,
            encoding="cp866",
            errors="ignore",
            timeout=10,
            creationflags=NO_WINDOW,
        )
        return [ln.strip() for ln in (res.stdout or "").splitlines() if ln.strip()]
    except Exception:
        return []


def _reply_status(cfg: dict, user_id: str, db_path: Path | None = None) -> None:
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status")
    stats = dict(cur.fetchall())
    cur.execute("SELECT file_name, last_error FROM jobs WHERE status='failed' ORDER BY id DESC LIMIT 3")
    fails = cur.fetchall()
    conn.close()

    printers = get_windows_printers()
    active_prn = (cfg.get("printer") or {}).get("name") or "По умолчанию"
    lines = [
        "🟢 Агент печати в сети",
        f"🖨️ Выбранный принтер: {active_prn}",
        f"📋 Принтеры в системе: {', '.join(printers) if printers else 'не найдены'}",
        f"📊 Очередь: в работе={stats.get('downloaded', 0)}, напечатано={stats.get('notified', 0) + stats.get('printed', 0)}, ошибок={stats.get('failed', 0)}",
    ]
    if fails:
        lines.append("⚠️ Последние ошибки:")
        for f in fails:
            lines.append(f"• {f['file_name']}: {f['last_error']}")

    notify_user(cfg, user_id, "\n".join(lines), cid="status")


def fetch_mail_to_db(cfg: dict, db_path: Path | None = None) -> int:
    m = cfg["mail"]
    prefix = m.get("subject_prefix", "[Печать]")
    raw_allowed = (cfg.get("limits") or {}).get("allowed_ext")
    allowed_ext = [e.lower() for e in raw_allowed] if raw_allowed else []
    blocked_ext = {".exe", ".bat", ".cmd", ".scr", ".ps1", ".vbs", ".msi"}

    mail = imaplib.IMAP4_SSL(m["imap_host"], m.get("imap_port", 993), ssl_context=SSL_CTX)
    try:
        mail.login(m["smtp_user"], m["smtp_password"])

        status, folders = mail.list()
        folder_names = ["INBOX"]
        skip_words = ("spam", "trash", "sent", "drafts", "archive", "спам", "корзина", "отправленные", "черновики", "архив")
        if status == "OK" and folders:
            for f in folders:
                decoded = f.decode("utf-8", errors="ignore")
                match = re.search(r'"([^"]+)"$', decoded)
                if match:
                    fname = match.group(1)
                    if fname not in folder_names and not any(w in fname.lower() for w in skip_words):
                        folder_names.append(fname)

        conn = get_conn(db_path)
        cur = conn.cursor()
        added = 0

        for folder in folder_names:
            try:
                st, _ = mail.select(f'"{folder}"')
                if st != "OK":
                    continue
                st, data = mail.search(None, "UNSEEN")
                if st != "OK" or not data[0]:
                    continue

                for num in data[0].split():
                    st, msg_data = mail.fetch(num, "(RFC822)")
                    if st != "OK":
                        continue
                    msg = email.message_from_bytes(msg_data[0][1])
                    subject = decode_mime(msg.get("Subject", ""))
                    msg_id = msg.get("Message-ID") or f"{folder}_{num.decode()}"

                    if "[STATUS]" in subject:
                        uid_match = re.search(r"\((\d+)\)", subject)
                        user_id = uid_match.group(1) if uid_match else ""
                        _reply_status(cfg, user_id, db_path)
                        mail.store(num, "+FLAGS", "\\Seen")
                        continue

                    if "[RETRY]" in subject:
                        uid_match = re.search(r"\((\d+)\)", subject)
                        user_id = uid_match.group(1) if uid_match else ""
                        cur.execute("UPDATE jobs SET status='downloaded', attempts=0, last_error=NULL WHERE status='failed'")
                        cnt = cur.rowcount
                        conn.commit()
                        notify_user(cfg, user_id, f"🔄 Возвращено в очередь печати: {cnt} файл(ов).", cid="retry")
                        mail.store(num, "+FLAGS", "\\Seen")
                        continue

                    if "[CLEAR_ERRORS]" in subject:
                        uid_match = re.search(r"\((\d+)\)", subject)
                        user_id = uid_match.group(1) if uid_match else ""
                        cur.execute("DELETE FROM jobs WHERE status='failed'")
                        cnt = cur.rowcount
                        conn.commit()
                        notify_user(cfg, user_id, f"🧹 Удалено ошибочных задач: {cnt}.", cid="clear_errors")
                        mail.store(num, "+FLAGS", "\\Seen")
                        continue

                    if prefix not in subject:
                        continue

                    uid_match = re.search(r"\((\d+)\)", subject)
                    user_id = uid_match.group(1) if uid_match else ""

                    for part in msg.walk():
                        if part.get_content_maintype() == "multipart" or part.get("Content-Disposition") is None:
                            continue
                        filename = decode_mime(part.get_filename())
                        if not filename:
                            continue

                        ext = Path(filename).suffix.lower()
                        if ext in blocked_ext or (allowed_ext and ext not in allowed_ext):
                            continue

                        dedup_key = f"{user_id}:{msg_id}:{filename}"
                        cur.execute("SELECT status FROM jobs WHERE dedup_key=?", (dedup_key,))
                        if cur.fetchone():
                            continue

                        dest = INBOX_DIR / filename
                        dest.write_bytes(part.get_payload(decode=True))

                        cur.execute(
                            """
                            INSERT INTO jobs (dedup_key, user_id, file_name, file_path, status)
                            VALUES (?, ?, ?, ?, 'downloaded')
                            """,
                            (dedup_key, user_id, filename, str(dest)),
                        )
                        conn.commit()
                        added += 1
                        LOG.info(f"Queued file {filename}", extra={"correlation_id": dedup_key})

                    mail.store(num, "+FLAGS", "\\Seen")
            except Exception as e:
                LOG.error(f"IMAP error in {folder}: {e}", extra={"correlation_id": folder})

        conn.close()
        return added
    finally:
        try:
            mail.logout()
        except Exception:
            pass


def process_print_queue(cfg: dict, db_path: Path | None = None) -> bool:
    max_retries = cfg.get("printer", {}).get("max_retries", 3)
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM jobs WHERE status IN ('downloaded', 'failed') AND attempts < ? ORDER BY id LIMIT 1",
        (max_retries,),
    )
    job = cur.fetchone()
    if not job:
        conn.close()
        return False

    cid = job["dedup_key"]
    file_path = Path(job["file_path"])
    attempts = job["attempts"] + 1

    try:
        if not file_path.exists():
            raise FileNotFoundError(f"Файл не найден: {file_path.name}")

        print_file(cfg, file_path)
        cur.execute(
            "UPDATE jobs SET status='printed', attempts=?, last_error=NULL, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (attempts, job["id"]),
        )
        conn.commit()
        LOG.info(f"Printed {job['file_name']}", extra={"correlation_id": cid})

        if notify_user(cfg, job["user_id"], f"✅ Файл «{job['file_name']}» напечатан.", cid=cid):
            cur.execute("UPDATE jobs SET status='notified', updated_at=CURRENT_TIMESTAMP WHERE id=?", (job["id"],))
            conn.commit()
        return True
    except Exception as e:
        cur.execute(
            "UPDATE jobs SET status='failed', attempts=?, last_error=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (attempts, str(e), job["id"]),
        )
        conn.commit()
        if attempts < max_retries:
            LOG.warning(f"Print failed attempt {attempts}/{max_retries}: {e}", extra={"correlation_id": cid})
            notify_user(cfg, job["user_id"], f"⚠️ Ошибка печати «{job['file_name']}», попробуем снова ({attempts}/{max_retries}).", cid=cid)
        else:
            LOG.error(f"Print permanently failed: {e}", extra={"correlation_id": cid})
            notify_user(cfg, job["user_id"], f"❌ Не удалось распечатать «{job['file_name']}»: {e}", cid=cid)
        return False
    finally:
        conn.close()


def run_agent(cfg: dict) -> None:
    db_path = get_db_path(cfg)
    init_db(db_path)
    retention_days = (cfg.get("storage") or {}).get("retention_days", 7)
    last_cleanup = 0.0
    printers = get_windows_printers()
    LOG.info(f"Agent started. Printers: {printers}")

    while True:
        if time.time() - last_cleanup > 86400:
            cleanup_old_jobs(db_path, retention_days)
            last_cleanup = time.time()
        try:
            added = fetch_mail_to_db(cfg, db_path)
            if added:
                LOG.info(f"Fetched {added} new job(s) from mail")
        except Exception as e:
            LOG.warning(f"IMAP poll warning: {e}")

        try:
            process_print_queue(cfg, db_path)
        except Exception as e:
            LOG.error(f"Queue process error: {e}")

        time.sleep(10)


if __name__ == "__main__":
    run_agent(load_config())
