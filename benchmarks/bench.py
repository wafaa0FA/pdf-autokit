"""Reproducible benchmark: python benchmarks/bench.py [DOCS] [PAGES] [--write]   (requires reportlab)

Generates DOCS PDFs of PAGES pages, each page carrying a unique token. Measures merge/split/rotate/compress/text
throughput, page-count correctness, text-extraction recall (token found on the right page) and storage savings
for uncompressed and already-compressed inputs.
"""
import platform
import re
import shutil
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pdfautokit import core  # noqa: E402

nums = [int(a) for a in sys.argv[1:] if a.isdigit()]
DOCS, PAGES = (nums + [20, 50])[:2] if len(nums) >= 2 else (20, 50)
tmp = Path(tempfile.mkdtemp(prefix="pdfautokit-bench-"))


def make(path, tag, compress):
    c = canvas.Canvas(str(path), pagesize=A4, pageCompression=compress, invariant=1)
    for p in range(1, PAGES + 1):
        c.setFont("Helvetica", 11)
        for line in range(40):
            c.drawString(60, 800 - 18 * line, f"Row {line}: quarterly figures for region {tag} lorem ipsum dolor sit amet")
        c.drawString(60, 40, f"TOKEN-{tag}-{p}")
        c.showPage()
    c.save()


raw = [tmp / f"raw{i}.pdf" for i in range(DOCS)]
comp = [tmp / f"comp{i}.pdf" for i in range(DOCS)]
for i in range(DOCS):
    make(raw[i], f"d{i}", 0)
    make(comp[i], f"d{i}", 1)
total_pages = DOCS * PAGES

tracemalloc.start()
t0 = time.perf_counter(); m = core.merge(comp, tmp / "merged.pdf"); t_merge = time.perf_counter() - t0
t0 = time.perf_counter(); s = core.split(tmp / "merged.pdf", tmp / "split"); t_split = time.perf_counter() - t0
t0 = time.perf_counter(); core.rotate(tmp / "merged.pdf", tmp / "rot.pdf", 90); t_rot = time.perf_counter() - t0
t0 = time.perf_counter(); tx = core.extract_text(tmp / "merged.pdf"); t_text = time.perf_counter() - t0
sizes = {}
t0 = time.perf_counter()
for kind, files in (("uncompressed inputs", raw), ("already-compressed inputs", comp)):
    b = a = 0
    for f in files:
        r = core.compress(f, tmp / f"out_{f.name}")
        b += r["before_bytes"]; a += r["after_bytes"]
    sizes[kind] = (b, a)
t_comp = time.perf_counter() - t0
peak = tracemalloc.get_traced_memory()[1] / 1e6
tracemalloc.stop()

# accuracy: each page of the merged doc must contain exactly its own token
pages = re.split(r"--- page \d+ ---\n", tx["text"])[1:]
hits = 0
for idx, txt in enumerate(pages):
    d, p = divmod(idx, PAGES)
    hits += f"TOKEN-d{d}-{p + 1}" in txt
rot_ok = all(pg.get("/Rotate", 0) == 90 for pg in PdfReader(str(tmp / "rot.pdf")).pages)
count_ok = len(PdfReader(str(tmp / "merged.pdf")).pages) == total_pages and len(s["files"]) == total_pages
shutil.rmtree(tmp, ignore_errors=True)

rows = "\n".join(f"| Compress, {k} | {b / 1e6:.2f} MB -> {a / 1e6:.2f} MB | {100 * (b - a) / b:.1f}% saved |"
                 for k, (b, a) in sizes.items())
report = f"""# Benchmark results

Run: `python benchmarks/bench.py {DOCS} {PAGES}` on {platform.system()} {platform.release()}, Python {platform.python_version()}, {platform.processor() or platform.machine()}.
Dataset: {DOCS} PDFs x {PAGES} pages = {total_pages} pages (40 text lines per page, generated with reportlab).

| Operation | Result | Notes |
|---|---|---|
| Merge | {total_pages / t_merge:,.0f} pages/s | {t_merge:.2f} s for {total_pages} pages |
| Split (one file per page) | {total_pages / t_split:,.0f} pages/s | {t_split:.2f} s, {len(s['files'])} files |
| Rotate all pages | {total_pages / t_rot:,.0f} pages/s | {t_rot:.2f} s |
| Extract text | {total_pages / t_text:,.0f} pages/s | {t_text:.2f} s |
{rows}
| Compress time | {t_comp:.2f} s | for {2 * DOCS} files |

| Correctness | Result |
|---|---|
| Page counts after merge and split | {'PASS' if count_ok else 'FAIL'} |
| Rotation applied to every page | {'PASS' if rot_ok else 'FAIL'} |
| Text extraction recall (page token found on its own page) | {100 * hits / total_pages:.2f}% ({hits}/{total_pages}) |
| Peak Python heap (all operations) | {peak:.0f} MB |

Methodology: single run; synthetic text-only PDFs. Compression is lossless (stream deflate + duplicate-object removal), so
savings depend heavily on the input: files already deflated by their producer shrink little. Image-heavy PDFs are not
covered by this benchmark. Heap covers Python allocations only.
"""
print(report)
if "--write" in sys.argv:
    (Path(__file__).resolve().parents[1] / "BENCHMARK_RESULTS.md").write_text(report, encoding="utf-8")
