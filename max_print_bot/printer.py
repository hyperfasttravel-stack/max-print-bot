from __future__ import annotations

import os
import shutil
import subprocess
import time


from pathlib import Path

from .config import BASE_DIR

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

def print_file(cfg: dict, file_path: Path) -> None:
    prn = cfg.get("printer", {})
    if prn.get("dry_run"):
        time.sleep(0.2)
        return

    target = _prepare_printable(file_path)
    printer_name = (prn.get("name") or "").strip()

    if printer_name == "Microsoft Print to PDF":
        out_dir = target.parent / "printed_pdf"
        out_dir.mkdir(exist_ok=True)
        out_pdf = out_dir / f"{target.stem}.pdf"
        _render_to_virtual_pdf(target, out_pdf)
        if not out_pdf.exists() or out_pdf.stat().st_size == 0:
            raise RuntimeError("Виртуальный PDF не сформирован")
        return

    sumatra_cfg = prn.get("sumatra_path") or ""
    local_sumatra = BASE_DIR / "SumatraPDF.exe"
    sumatra = sumatra_cfg if (sumatra_cfg and Path(sumatra_cfg).exists()) else (str(local_sumatra) if local_sumatra.exists() else "")

    if sumatra and target.suffix.lower() in (".pdf", ".png", ".jpg", ".jpeg", ".xps"):
        cmd = [sumatra, "-silent"]
        if printer_name:
            cmd.extend(["-print-to", printer_name])
        else:
            cmd.append("-print-to-default")
        cmd.append(str(target))
        subprocess.run(cmd, check=True, timeout=60, creationflags=NO_WINDOW)
        return

    if printer_name:
        os.startfile(str(target), "printto", f'"{printer_name}"')
    else:
        os.startfile(str(target), "print")
    time.sleep(4)
