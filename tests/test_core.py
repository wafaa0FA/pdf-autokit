import pytest
from pypdf import PdfReader

from conftest import make_pdf
from pdfautokit import core
from pdfautokit.cli import main


def test_parse_ranges():
    assert core.parse_ranges("1-3,5", 10) == [0, 1, 2, 4]
    assert core.parse_ranges("8-", 10) == [7, 8, 9]
    assert core.parse_ranges("-2", 10) == [0, 1]
    for bad in ("0", "11", "3-1", "x", ""):
        with pytest.raises(core.PdfKitError):
            core.parse_ranges(bad, 10)


def test_merge_preserves_order_and_text(pdfs):
    out = pdfs["dir"] / "m.pdf"
    r = core.merge([pdfs["a"], pdfs["b"]], out)
    assert r["pages"] == 5
    t = core.extract_text(out)["text"]
    assert t.index("TOKEN-alpha-3") < t.index("TOKEN-beta-1")


def test_merge_validation(pdfs):
    with pytest.raises(core.PdfKitError):
        core.merge([pdfs["a"]], pdfs["dir"] / "x.pdf")
    with pytest.raises(core.PdfKitError):
        core.merge([pdfs["a"], pdfs["b"]], pdfs["a"])  # would overwrite input
    out = pdfs["dir"] / "m.pdf"
    core.merge([pdfs["a"], pdfs["b"]], out)
    with pytest.raises(core.PdfKitError, match="already exists"):
        core.merge([pdfs["a"], pdfs["b"]], out)
    core.merge([pdfs["a"], pdfs["b"]], out, force=True)


def test_split_each_and_range(pdfs):
    r = core.split(pdfs["a"], pdfs["dir"] / "s")
    assert len(r["files"]) == 3 and all(len(PdfReader(f).pages) == 1 for f in r["files"])
    assert "TOKEN-alpha-2" in core.extract_text(r["files"][1])["text"]
    r2 = core.split(pdfs["a"], pdfs["dir"] / "s2", "2-3")
    assert len(PdfReader(r2["files"][0]).pages) == 2
    with pytest.raises(core.PdfKitError):
        core.split(pdfs["a"], pdfs["dir"] / "s3", "9")


def test_rotate(pdfs):
    out = pdfs["dir"] / "r.pdf"
    core.rotate(pdfs["a"], out, 90, "2")
    rot = [p.get("/Rotate", 0) for p in PdfReader(str(out)).pages]
    assert rot == [0, 90, 0]
    with pytest.raises(core.PdfKitError):
        core.rotate(pdfs["a"], pdfs["dir"] / "r2.pdf", 45)


def test_compress_reduces_uncompressed_and_never_grows(tmp_path):
    raw = make_pdf(tmp_path / "raw.pdf", 10, "raw", compress=0, lines=40)
    r = core.compress(raw, tmp_path / "c.pdf")
    assert r["reduced"] and r["after_bytes"] < r["before_bytes"]
    assert "TOKEN-raw-10" in core.extract_text(tmp_path / "c.pdf")["text"]
    r2 = core.compress(tmp_path / "c.pdf", tmp_path / "c2.pdf")  # already compressed
    assert r2["after_bytes"] <= r2["before_bytes"]


def test_extract_text_page_selection_and_output(pdfs):
    r = core.extract_text(pdfs["a"], pdfs["dir"] / "t.txt", "2")
    assert "TOKEN-alpha-2" in r["text"] and "TOKEN-alpha-1" not in r["text"]
    assert (pdfs["dir"] / "t.txt").read_text(encoding="utf-8") == r["text"]


def test_blank_pdf_warns(tmp_path):
    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(200, 200)
    with open(tmp_path / "blank.pdf", "wb") as f:
        w.write(f)
    assert core.extract_text(tmp_path / "blank.pdf")["warning"]


def test_corrupt_and_missing_and_encrypted(tmp_path, pdfs):
    (tmp_path / "bad.pdf").write_bytes(b"%PDF-1.4 garbage")
    with pytest.raises(core.PdfKitError):
        core.info(tmp_path / "bad.pdf")
    with pytest.raises(core.PdfKitError):
        core.info(tmp_path / "nope.pdf")
    from pypdf import PdfWriter
    w = PdfWriter(clone_from=str(pdfs["a"]))
    w.encrypt("secret")
    with open(tmp_path / "enc.pdf", "wb") as f:
        w.write(f)
    with pytest.raises(core.PdfKitError, match="password"):
        core.info(tmp_path / "enc.pdf")


def test_inputs_untouched(pdfs):
    before = pdfs["a"].read_bytes()
    core.rotate(pdfs["a"], pdfs["dir"] / "x.pdf", 90)
    core.compress(pdfs["a"], pdfs["dir"] / "y.pdf")
    assert pdfs["a"].read_bytes() == before


def test_cli(pdfs, capsys):
    d = pdfs["dir"]
    assert main(["merge", str(pdfs["a"]), str(pdfs["b"]), "-o", str(d / "m.pdf")]) == 0
    assert main(["merge", str(pdfs["a"]), str(pdfs["b"]), "-o", str(d / "m.pdf")]) == 2
    assert main(["split", str(d / "m.pdf"), "-d", str(d / "sp"), "--pages", "1-2"]) == 0
    assert main(["rotate", str(d / "m.pdf"), "-o", str(d / "r.pdf"), "--pages", "1"]) == 0
    assert main(["compress", str(d / "m.pdf"), "-o", str(d / "c.pdf")]) == 0
    assert main(["text", str(d / "m.pdf"), "-o", str(d / "t.txt")]) == 0
    assert main(["info", str(d / "m.pdf")]) == 0
    assert main(["info", str(d / "nope.pdf")]) == 2


def test_demo(capsys):
    assert main(["demo"]) == 0
    assert "compress" in capsys.readouterr().out
