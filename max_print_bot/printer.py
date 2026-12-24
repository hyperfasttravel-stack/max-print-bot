import os
import shutil
import subprocess
import time
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def _prepare_printable(file_path: Path) -> Path:
    if file_path.suffix.lower() in (".webp", ".bmp", ".gif", ".tiff"):
        from PIL import Image
        png_path = file_path.with_suffix(".png")
        with Image.open(file_path) as img:
            img.convert("RGB").save(png_path, "PNG")
        return png_path
    return file_path


def _render_to_virtual_pdf(target: Path, out_pdf: Path) -> None:
    ext = target.suffix.lower()
    if ext == ".pdf":
        shutil.copy2(target, out_pdf)
        return

    if ext in (".png", ".jpg", ".jpeg"):
        from PIL import Image
        with Image.open(target) as img:
            img.convert("RGB").save(out_pdf, "PDF")
        return

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    font_name = "Helvetica"
    arial_path = Path("C:/Windows/Fonts/arial.ttf")
    if arial_path.exists():
        pdfmetrics.registerFont(TTFont("ArialCyr", str(arial_path)))
        font_name = "ArialCyr"

    c = canvas.Canvas(str(out_pdf))
    c.setFont(font_name, 11)
    y = 800

    if ext in (".txt", ".log", ".csv", ".json", ".xml", ".md"):
        text = target.read_text(encoding="utf-8", errors="replace")
    else:
        text = f"Файл принят на виртуальную печать: {target.name} ({target.stat().st_size} байт)"

    for raw_line in text.splitlines():
        for chunk in [raw_line[i:i + 90] for i in range(0, max(len(raw_line), 1), 90)]:
            if y < 40:
                c.showPage()
                c.setFont(font_name, 11)
                y = 800
            c.drawString(40, y, chunk)
            y -= 16
    c.save()


def _wait_spooler_completion(printer_name: str, timeout_sec: int = 45) -> None:
    if not printer_name:
        time.sleep(3)
        return

    ps_cmd = (
        f"$jobs = Get-PrintJob -PrinterName '{printer_name}' -ErrorAction SilentlyContinue; "
        "$jobs | ForEach-Object { \"$($_.Id)|$($_.JobStatus)\" }"
    )
    deadline = time.time() + timeout_sec
    saw_job = False

    while time.time() < deadline:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
            capture_output=True,
            encoding="cp866",
            errors="ignore",
            timeout=10,
            creationflags=NO_WINDOW,
        )
        lines = [ln.strip() for ln in (res.stdout or "").splitlines() if ln.strip()]
        if lines:
            saw_job = True
            for ln in lines:
                status = ln.split("|", 1)[-1]
                if any(err in status for err in ("Error", "Offline", "PaperOut", "Blocked")):
                    raise RuntimeError(f"Ошибка спулера Windows: {status}")
        elif saw_job:
            return
        time.sleep(1.5)


def print_file(cfg: dict, file_path: Path) -> None:
    prn = cfg.get("printer", {})
    if prn.get("dry_run"):
        time.sleep(0.2)
        return

    target = _prepare_printable(file_path)
    sumatra = prn.get("sumatra_path") or ""
    printer_name = prn.get("name") or ""

    if printer_name == "Microsoft Print to PDF":
        out_dir = target.parent / "printed_pdf"
        out_dir.mkdir(exist_ok=True)
        out_pdf = out_dir / f"{target.stem}.pdf"
        _render_to_virtual_pdf(target, out_pdf)
        if not out_pdf.exists() or out_pdf.stat().st_size == 0:
            raise RuntimeError("Виртуальный PDF не сформирован")
        return

    if target.suffix.lower() == ".pdf" and sumatra and Path(sumatra).exists():
        cmd = [sumatra, "-silent"]
        if printer_name:
            cmd.extend(["-print-to", printer_name])
        else:
            cmd.append("-print-to-default")
        cmd.append(str(target))
        subprocess.run(cmd, check=True, timeout=60, creationflags=NO_WINDOW)
        _wait_spooler_completion(printer_name)
        return

    if target.suffix.lower() in (".png", ".jpg", ".jpeg"):
        if printer_name:
            subprocess.run(["mspaint.exe", "/pt", str(target), printer_name], check=True, timeout=60, creationflags=NO_WINDOW)
        else:
            subprocess.run(["mspaint.exe", "/p", str(target)], check=True, timeout=60, creationflags=NO_WINDOW)
        _wait_spooler_completion(printer_name)
        return

    if printer_name:
        os.startfile(str(target), "printto", f'"{printer_name}"')
    else:
        os.startfile(str(target), "print")
    _wait_spooler_completion(printer_name)
