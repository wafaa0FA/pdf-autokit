"""PDF AutoKit engine built on pypdf. Never modifies inputs; refuses to overwrite outputs unless force=True."""
from __future__ import annotations

import inspect
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError


class PdfKitError(Exception):
    pass


def parse_ranges(spec: str, total: int) -> list[int]:
    """'1-3,5,8-' -> zero-based page indices, in the order given. 1-based, inclusive."""
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            if "-" in part:
                a, b = part.split("-", 1)
                lo = int(a) if a else 1
                hi = int(b) if b else total
            else:
                lo = hi = int(part)
        except ValueError:
            raise PdfKitError(f"invalid page range {part!r}") from None
        if lo < 1 or hi > total or lo > hi:
            raise PdfKitError(f"page range {part!r} is outside 1-{total}")
        pages += range(lo - 1, hi)
    if not pages:
        raise PdfKitError("empty page selection")
    return pages


def _open(path) -> PdfReader:
    p = Path(path)
    if not p.is_file():
        raise PdfKitError(f"file not found: {p}")
    try:
        r = PdfReader(str(p))
        if r.is_encrypted:
            if r.decrypt("") == 0:
                raise PdfKitError(f"{p.name} is password protected")
        len(r.pages)  # force parse
        return r
    except PdfKitError:
        raise
    except (PyPdfError, OSError, ValueError, KeyError, AttributeError) as e:
        raise PdfKitError(f"cannot read {p.name}: {e}") from e


def _out(path, force: bool, inputs=()) -> Path:
    o = Path(path)
    if any(o.resolve() == Path(i).resolve() for i in inputs):
        raise PdfKitError("output must not be the same file as an input")
    if o.exists() and not force:
        raise PdfKitError(f"{o} already exists (use --force to overwrite)")
    o.parent.mkdir(parents=True, exist_ok=True)
    return o


def merge(inputs: list, output, force=False) -> dict:
    if len(inputs) < 2:
        raise PdfKitError("merge needs at least two input files")
    out = _out(output, force, inputs)
    w = PdfWriter()
    pages = 0
    for f in inputs:
        r = _open(f)
        for pg in r.pages:
            w.add_page(pg)
        pages += len(r.pages)
    with open(out, "wb") as fh:
        w.write(fh)
    return {"output": str(out), "pages": pages, "inputs": len(inputs)}


def split(inp, outdir, pages: str | None = None, force=False) -> dict:
    """Split into one file per page, or extract a page range into one file when `pages` is given."""
    r = _open(inp)
    n = len(r.pages)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(inp).stem
    written = []
    if pages:
        sel = parse_ranges(pages, n)
        o = _out(outdir / f"{stem}_pages.pdf", force, [inp])
        w = PdfWriter()
        for i in sel:
            w.add_page(r.pages[i])
        with open(o, "wb") as fh:
            w.write(fh)
        written.append(str(o))
    else:
        width = len(str(n))
        for i in range(n):
            o = _out(outdir / f"{stem}_p{str(i + 1).zfill(width)}.pdf", force, [inp])
            w = PdfWriter()
            w.add_page(r.pages[i])
            with open(o, "wb") as fh:
                w.write(fh)
            written.append(str(o))
    return {"source_pages": n, "files": written}


def rotate(inp, output, degrees: int, pages: str | None = None, force=False) -> dict:
    if degrees % 90 != 0:
        raise PdfKitError("degrees must be a multiple of 90")
    r = _open(inp)
    out = _out(output, force, [inp])
    sel = set(parse_ranges(pages, len(r.pages))) if pages else set(range(len(r.pages)))
    w = PdfWriter()
    for i, pg in enumerate(r.pages):
        if i in sel:
            pg.rotate(degrees)
        w.add_page(pg)
    with open(out, "wb") as fh:
        w.write(fh)
    return {"output": str(out), "rotated_pages": len(sel), "degrees": degrees}


def compress(inp, output, force=False, image_quality: int | None = None) -> dict:
    """Lossless by default (content-stream deflate, duplicate-object removal). With image_quality (1-95)
    embedded images are re-encoded as JPEG (lossy). The result is only kept if it is smaller."""
    r = _open(inp)
    out = _out(output, force, [inp])
    w = PdfWriter(clone_from=r)
    for pg in w.pages:
        pg.compress_content_streams()
        if image_quality:
            for img in pg.images:
                try:
                    img.replace(img.image, quality=image_quality)
                except Exception:
                    pass  # unsupported image type: leave as is
    params = inspect.signature(w.compress_identical_objects).parameters
    if "remove_duplicates" in params:  # pypdf >= 7 renamed both flags
        w.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
    else:  # pypdf 4-6
        w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    with open(tmp, "wb") as fh:
        w.write(fh)
    before, after = Path(inp).stat().st_size, tmp.stat().st_size
    kept = after < before
    if kept:
        tmp.replace(out)
    else:
        tmp.unlink()
        out.write_bytes(Path(inp).read_bytes())
    final = out.stat().st_size
    return {"output": str(out), "before_bytes": before, "after_bytes": final,
            "saved_bytes": before - final, "saved_pct": round(100 * (before - final) / before, 2) if before else 0.0,
            "reduced": kept}


def extract_text(inp, output=None, pages: str | None = None, force=False) -> dict:
    r = _open(inp)
    sel = parse_ranges(pages, len(r.pages)) if pages else range(len(r.pages))
    chunks = []
    for i in sel:
        try:
            chunks.append(r.pages[i].extract_text() or "")
        except Exception as e:  # damaged page
            chunks.append(f"[page {i + 1}: extraction failed: {e}]")
    text = "\n\n".join(f"--- page {i + 1} ---\n{c}" for i, c in zip(sel, chunks))
    chars = sum(len(c.strip()) for c in chunks)
    if output:
        o = _out(output, force, [inp])
        o.write_text(text, encoding="utf-8")
    return {"pages": len(chunks), "characters": chars, "text": text, "output": str(output) if output else None,
            "warning": "no extractable text; the PDF may be scanned images (OCR needed)" if chars == 0 else None}


def info(inp) -> dict:
    r = _open(inp)
    return {"file": str(inp), "pages": len(r.pages), "size_bytes": Path(inp).stat().st_size,
            "encrypted": r.is_encrypted, "title": (r.metadata.title if r.metadata else None)}
