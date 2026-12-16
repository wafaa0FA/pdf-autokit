"""Regenerates sample PDFs (requires reportlab: pip install reportlab)."""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

out = Path(__file__).parent


def make(name, title, pages, lines):
    c = canvas.Canvas(str(out / name), pagesize=A4, invariant=1)
    c.setTitle(title)
    for p in range(1, pages + 1):
        c.setFont("Helvetica-Bold", 18)
        c.drawString(72, 780, f"{title} - page {p}")
        c.setFont("Helvetica", 11)
        for i, line in enumerate(lines):
            c.drawString(72, 740 - 18 * i, line)
        c.showPage()
    c.save()


make("invoice_a.pdf", "Invoice A", 1, ["Invoice number: INV-1001", "Total due: 1,250.00 USD", "Thank you for your business."])
make("invoice_b.pdf", "Invoice B", 1, ["Invoice number: INV-1002", "Total due: 980.50 USD", "Payment terms: 30 days."])
make("report.pdf", "Quarterly Report", 3, ["Revenue grew 12 percent quarter over quarter.", "Customer churn fell to 2.1 percent.", "Next steps: expand to two new regions."])
print("sample PDFs written to", out)
