from pathlib import Path

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def make_pdf(path: Path, pages: int, tag: str = "doc", compress: int = 1, lines: int = 0) -> Path:
    c = canvas.Canvas(str(path), pagesize=A4, pageCompression=compress, invariant=1)
    for p in range(1, pages + 1):
        for i in range(lines):
            c.drawString(72, 700 - 15 * i, f"filler line {i} lorem ipsum dolor sit amet consectetur")
        c.drawString(72, 750, f"{tag} page {p} TOKEN-{tag}-{p}")
        c.showPage()
    c.save()
    return path


@pytest.fixture
def pdfs(tmp_path):
    return {"a": make_pdf(tmp_path / "a.pdf", 3, "alpha"), "b": make_pdf(tmp_path / "b.pdf", 2, "beta"), "dir": tmp_path}
