import smtplib
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import index
from max_print_bot.agent import process_print_queue
from max_print_bot.config import validate_config
from max_print_bot.db import get_conn, init_db
from max_print_bot.printer import print_file


@pytest.fixture
def sample_cfg(tmp_path):
    return {
        "max": {"token": "test_token"},
        "mail": {
            "smtp_host": "smtp.mail.ru",
            "smtp_port": 465,
            "smtp_user": "bot@bk.ru",
            "smtp_password": "secret",
            "from_addr": "bot@bk.ru",
            "to_addr": "bot@bk.ru",
            "subject_prefix": "[Печать]",
        },
        "printer": {"name": "Microsoft Print to PDF", "dry_run": True, "max_retries": 3},
        "limits": {"max_file_mb": 10, "allowed_ext": [".pdf", ".docx", ".xlsx", ".png"]},
        "storage": {"db_path": str(tmp_path / "test.sqlite3")},
        "users": {"allowed_ids": []},
    }


def test_validate_config_fails_without_token(sample_cfg):
    sample_cfg["max"]["token"] = ""
    with pytest.raises(ValueError, match="max.token"):
        validate_config(sample_cfg)


def test_extract_filename_by_content_type():
    name = index.extract_filename({}, "", "application/pdf", "doc_1")
    assert name == "doc_1.pdf"


def test_extract_filename_from_attachment():
    name = index.extract_filename({"filename": "Отчет.xlsx"}, "", "application/octet-stream", "doc_1")
    assert name == "Отчет.xlsx"


def test_build_email_subject():
    subj = index.build_email_subject("[Печать]", "Иван", "12345", "12345_1_doc.pdf", "2026-12-23")
    assert subj == "[Печать] Иван (12345) | .pdf | 2026-12-23 | 12345_1_doc.pdf"


def test_webhook_integration_smtp_and_max(sample_cfg):
    event_body = {
        "update_type": "message_created",
        "message": {
            "id": "msg_99",
            "sender": {"user_id": 777, "name": "Тест"},
            "body": {
                "attachments": [{"filename": "plan.pdf", "payload": {"url": "https://example.com"}}]
            },
        },
    }
    with patch.object(index, "download_file_with_retry", return_value=(b"%PDF-1.4", "application/pdf", "")), \
         patch("smtplib.SMTP_SSL") as mock_smtp, \
         patch.object(index, "send_message") as mock_send:
        index.handle_update(event_body, cfg=sample_cfg)
        assert mock_smtp.return_value.__enter__.return_value.send_message.called
        assert "принят и передан" in mock_send.call_args[0][1]


def test_reject_oversized_file(sample_cfg):
    sample_cfg["limits"]["max_file_mb"] = 1
    big_bytes = b"0" * (2 * 1024 * 1024)
    event_body = {
        "update_type": "message_created",
        "message": {
            "id": "msg_100",
            "sender": {"user_id": 777},
            "body": {"attachments": [{"filename": "big.pdf", "payload": {"url": "https://example.com"}}]},
        },
    }
    with patch.object(index, "download_file_with_retry", return_value=(big_bytes, "application/pdf", "")), \
         patch.object(index, "send_message") as mock_send:
        index.handle_update(event_body, cfg=sample_cfg)
        assert "слишком большой" in mock_send.call_args[0][1]


def test_agent_idempotency_and_retries(sample_cfg, tmp_path):
    db_path = Path(sample_cfg["storage"]["db_path"])
    init_db(db_path)
    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_bytes(b"%PDF-1.4")

    conn = get_conn(db_path)
    conn.execute(
        "INSERT INTO jobs (dedup_key, user_id, file_name, file_path, status) VALUES (?, ?, ?, ?, 'downloaded')",
        ("777:m1:sample.pdf", "777", "sample.pdf", str(pdf_file)),
    )
    conn.commit()
    conn.close()

    with patch("max_print_bot.agent.notify_user", return_value=True) as mock_notify:
        assert process_print_queue(sample_cfg, db_path) is True
        assert mock_notify.called
        assert "напечатан" in mock_notify.call_args[0][2]
        # Повторный вызов не печатает уже напечатанную задачу
        assert process_print_queue(sample_cfg, db_path) is False


def test_e2e_virtual_printer_call(sample_cfg, tmp_path):
    sample_cfg["printer"]["dry_run"] = False
    pdf_file = tmp_path / "e2e.pdf"
    pdf_file.write_bytes(b"%PDF-1.4\n%Test")
    print_file(sample_cfg, pdf_file)
    out_pdf = tmp_path / "printed_pdf" / "e2e.pdf"
    assert out_pdf.exists()
    assert out_pdf.read_bytes().startswith(b"%PDF-1.4")
