"""Optional MCP server (stdio): pip install "pdfautokit[mcp]"; run `pdfautokit-mcp --allow DIR`.

All inputs and outputs must be inside allowed directories. Outputs never overwrite existing files and inputs are never modified.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

from . import core

ALLOWED: list[Path] = []


def _check(path: str) -> str:
    p = Path(path).resolve()
    if not ALLOWED:
        raise ValueError("no allowed directories configured (use --allow)")
    if not any(p == r or r in p.parents for r in ALLOWED):
        raise PermissionError(f"{p} is outside the authorized directories")
    return str(p)


def pdf_info(path: str) -> dict:
    """Page count, size and encryption status of a PDF."""
    return core.info(_check(path))


def pdf_extract_text(path: str, pages: str | None = None, max_chars: int = 20000) -> dict:
    """Extract text (optionally a page range like '1-3,5'). Output is truncated to max_chars."""
    r = core.extract_text(_check(path), None, pages)
    text = r["text"]
    return {"pages": r["pages"], "characters": r["characters"], "truncated": len(text) > max_chars,
            "text": text[:max_chars], "warning": r["warning"]}


def pdf_merge(inputs: list[str], output: str) -> dict:
    """Merge PDFs into a new file (fails if output exists)."""
    return core.merge([_check(i) for i in inputs], _check(output))


def pdf_split(path: str, outdir: str, pages: str | None = None) -> dict:
    """Split into single pages, or extract a page range, into a directory."""
    return core.split(_check(path), _check(outdir), pages)


def pdf_rotate(path: str, output: str, degrees: int = 90, pages: str | None = None) -> dict:
    """Rotate pages by a multiple of 90 degrees into a new file."""
    return core.rotate(_check(path), _check(output), degrees, pages)


def pdf_compress(path: str, output: str) -> dict:
    """Lossless compression into a new file; reports bytes saved."""
    return core.compress(_check(path), _check(output))


def _safe(fn):
    """Report the real reason a tool failed (e.g. 'outside the authorized directories') instead of a generic error."""
    import functools
    try:
        from mcp.server.fastmcp.exceptions import ToolError
    except ImportError:
        from mcp.server.mcpserver.exceptions import ToolError

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ToolError:
            raise
        except Exception as e:  # noqa: BLE001 - deliberately broad: every failure becomes a readable tool error
            raise ToolError(f"{type(e).__name__}: {e}") from None
    return wrapper


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError:
        from mcp.server.mcpserver import MCPServer as FastMCP
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow", action="append", default=[])
    a = ap.parse_args()
    env = [x for x in os.environ.get("PDFAUTOKIT_ALLOWED_DIRS", "").split(os.pathsep) if x]
    ALLOWED[:] = [Path(x).resolve() for x in a.allow + env]
    mcp = FastMCP("pdfautokit")
    for fn in (pdf_info, pdf_extract_text, pdf_merge, pdf_split, pdf_rotate, pdf_compress):
        mcp.tool()(_safe(fn))
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
