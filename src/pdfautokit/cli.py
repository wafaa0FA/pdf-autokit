from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from . import core

SAMPLES = Path(__file__).resolve().parents[2] / "examples"


def _show(res, a):
    if getattr(a, "json", False):
        res = {k: v for k, v in res.items() if k != "text"} if isinstance(res, dict) else res
        print(json.dumps(res, indent=2))


def cmd_merge(a) -> int:
    r = core.merge(a.inputs, a.output, a.force)
    print(f"Merged {r['inputs']} files, {r['pages']} pages -> {r['output']}")
    return 0


def cmd_split(a) -> int:
    r = core.split(a.input, a.outdir, a.pages, a.force)
    print(f"Wrote {len(r['files'])} file(s) from a {r['source_pages']}-page PDF into {a.outdir}")
    return 0


def cmd_rotate(a) -> int:
    r = core.rotate(a.input, a.output, a.degrees, a.pages, a.force)
    print(f"Rotated {r['rotated_pages']} page(s) by {r['degrees']} degrees -> {r['output']}")
    return 0


def cmd_compress(a) -> int:
    r = core.compress(a.input, a.output, a.force, a.image_quality)
    note = "" if r["reduced"] else " (no reduction possible; original copied)"
    print(f"{r['before_bytes']:,} -> {r['after_bytes']:,} bytes  (saved {r['saved_pct']}%){note}")
    return 0


def cmd_text(a) -> int:
    r = core.extract_text(a.input, a.output, a.pages, a.force)
    if a.output:
        print(f"Extracted {r['characters']:,} characters from {r['pages']} page(s) -> {a.output}")
    else:
        print(r["text"])
    if r["warning"]:
        print(f"warning: {r['warning']}", file=sys.stderr)
    return 0


def cmd_info(a) -> int:
    print(json.dumps(core.info(a.input), indent=2))
    return 0


def cmd_demo(a) -> int:
    ex = [SAMPLES / n for n in ("invoice_a.pdf", "invoice_b.pdf", "report.pdf")]
    if not all(p.is_file() for p in ex):
        print("sample PDFs not found in examples/ (run from a source checkout)", file=sys.stderr)
        return 2
    d = Path(tempfile.mkdtemp(prefix="pdfautokit-demo-"))
    print("1) merge")
    print("  ", core.merge(ex, d / "merged.pdf"))
    print("2) split pages 2-3")
    print("  ", core.split(d / "merged.pdf", d / "split", "2-3")["files"])
    print("3) rotate first page 90 degrees")
    print("  ", core.rotate(d / "merged.pdf", d / "rotated.pdf", 90, "1"))
    print("4) compress")
    c = core.compress(d / "merged.pdf", d / "small.pdf")
    print(f"   {c['before_bytes']:,} -> {c['after_bytes']:,} bytes ({c['saved_pct']}%)")
    print("5) extract text (first 3 lines)")
    t = core.extract_text(d / "merged.pdf", d / "text.txt")
    print("  ", " | ".join(t["text"].splitlines()[:3]))
    shutil.rmtree(d, ignore_errors=True)
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="pdfautokit", description="Merge, split, rotate, compress and extract text from PDFs.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_):
        sp = sub.add_parser(name, help=help_)
        sp.set_defaults(fn=fn)
        sp.add_argument("--force", action="store_true", help="overwrite existing output")
        return sp

    m = add("merge", cmd_merge, "merge PDFs in the given order")
    m.add_argument("inputs", nargs="+")
    m.add_argument("-o", "--output", required=True)
    s = add("split", cmd_split, "one file per page, or extract --pages")
    s.add_argument("input")
    s.add_argument("-d", "--outdir", required=True)
    s.add_argument("--pages", help='e.g. "1-3,5,8-"')
    r = add("rotate", cmd_rotate, "rotate pages")
    r.add_argument("input")
    r.add_argument("-o", "--output", required=True)
    r.add_argument("--degrees", type=int, choices=[90, 180, 270, -90], default=90)
    r.add_argument("--pages")
    c = add("compress", cmd_compress, "shrink a PDF (lossless by default)")
    c.add_argument("input")
    c.add_argument("-o", "--output", required=True)
    c.add_argument("--image-quality", type=int, help="1-95: re-encode images as JPEG (lossy)")
    t = add("text", cmd_text, "extract text")
    t.add_argument("input")
    t.add_argument("-o", "--output")
    t.add_argument("--pages")
    i = sub.add_parser("info", help="show page count and size")
    i.add_argument("input")
    i.set_defaults(fn=cmd_info)
    d = sub.add_parser("demo", help="run all operations on bundled sample PDFs")
    d.set_defaults(fn=cmd_demo)
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except core.PdfKitError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
