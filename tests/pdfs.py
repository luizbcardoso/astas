"""PDFs drawn for the extraction tests with reportlab (BSD); no real thesis enters the repository."""
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

INK = "ink"  # a page with a black box and no text


def draw(path: Path, pages: list[list[str] | str], outline: list[tuple[int, str, int]] = (), size: int = 10) -> Path:
    """One page per item: a list of lines, INK, or "" (empty). `outline` holds (level, title, 1-based page)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(path), pagesize=A4)
    width, height = A4
    for number, content in enumerate(pages, start=1):
        canvas.bookmarkPage(f"p{number}")
        if content == INK:
            canvas.rect(50, 50, width - 100, height - 100, stroke=1, fill=1)
        elif content:
            lines = [content] if isinstance(content, str) else content
            for row, line in enumerate(lines):
                canvas.setFont("Helvetica", size)
                canvas.drawString(50, height - 60 - (size + 4) * row, line)
        canvas.showPage()
    for level, title, number in outline:
        canvas.addOutlineEntry(title, f"p{number}", level=level - 1)
    canvas.save()
    return path


def encrypt(path: Path) -> Path:
    """The same file, AES-256 encrypted with an empty user password (as some TEDE files are)."""
    writer = PdfWriter(clone_from=PdfReader(path))
    writer.encrypt(user_password="", owner_password="owner", algorithm="AES-256")
    target = path.with_name(f"encrypted-{path.name}")
    with target.open("wb") as handle:
        writer.write(handle)
    return target
