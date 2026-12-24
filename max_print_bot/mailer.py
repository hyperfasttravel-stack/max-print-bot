import smtplib
from email.message import EmailMessage
from pathlib import Path

def send_mail(cfg: dict, file_path: Path, subject: str) -> None:
    m = cfg["mail"]
    msg = EmailMessage()
    msg["Subject"] = f"{m['subject_prefix']} {subject}"
    msg["From"] = m["from_addr"]
    msg["To"] = m["to_addr"]
    msg.set_content(f"Файл: {file_path.name}")
    msg.add_attachment(
        file_path.read_bytes(),
        maintype="application",
        subtype="octet-stream",
        filename=file_path.name,
    )
    with smtplib.SMTP_SSL(m["smtp_host"], m["smtp_port"], timeout=30) as s:
        s.login(m["smtp_user"], m["smtp_password"])
        s.send_message(msg)