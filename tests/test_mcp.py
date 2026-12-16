import asyncio
import sys

import pytest

from pdfautokit import mcp_server as m


@pytest.fixture
def allowed(pdfs):
    m.ALLOWED[:] = [pdfs["dir"].resolve()]
    yield pdfs
    m.ALLOWED.clear()


def test_scope(allowed, tmp_path_factory):
    other = tmp_path_factory.mktemp("elsewhere") / "x.pdf"
    with pytest.raises(PermissionError):
        m.pdf_info(str(other))
    with pytest.raises(PermissionError):
        m.pdf_merge([str(allowed["a"]), str(allowed["b"])], str(other))


def test_tools(allowed):
    d = allowed["dir"]
    assert m.pdf_info(str(allowed["a"]))["pages"] == 3
    t = m.pdf_extract_text(str(allowed["a"]), "1", max_chars=10)
    assert t["truncated"] and len(t["text"]) == 10
    assert m.pdf_merge([str(allowed["a"]), str(allowed["b"])], str(d / "m.pdf"))["pages"] == 5
    assert m.pdf_rotate(str(d / "m.pdf"), str(d / "r.pdf"), 180)["rotated_pages"] == 5
    assert m.pdf_split(str(d / "m.pdf"), str(d / "sp"))["files"]
    assert "saved_pct" in m.pdf_compress(str(d / "m.pdf"), str(d / "c.pdf"))


def test_stdio_handshake(tmp_path):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def run():
        params = StdioServerParameters(command=sys.executable,
                                       args=["-m", "pdfautokit.mcp_server", "--allow", str(tmp_path)])
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                return {t.name for t in (await s.list_tools()).tools}

    assert asyncio.run(run()) == {"pdf_info", "pdf_extract_text", "pdf_merge", "pdf_split", "pdf_rotate", "pdf_compress"}


def test_tool_errors_carry_the_reason():
    """mcp 2.x reports only 'Error executing tool X' unless the failure is a ToolError; _safe keeps the real reason visible to clients."""
    import pytest
    from pdfautokit.mcp_server import _safe

    def boom():
        raise PermissionError("/data is outside the authorized directories")
    with pytest.raises(Exception, match="PermissionError: /data is outside the authorized directories"):
        _safe(boom)()
    assert _safe(lambda: 5)() == 5
