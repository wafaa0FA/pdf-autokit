# PDF AutoKit — PDF Automation Toolkit

[![CI](https://github.com/wafaa0FA/pdf-autokit/actions/workflows/ci.yml/badge.svg)](https://github.com/wafaa0FA/pdf-autokit/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

Merge, split, rotate, compress and extract text from PDFs from one small CLI. Built on [`pypdf`](https://pypi.org/project/pypdf/) (pure Python, offline). Inputs are never modified and outputs never silently overwrite existing files.

![demo](docs/demo.png)
*Screenshot rendered from the real captured output of `python -m pdfautokit demo`.*

## Install and run

```bash
git clone https://github.com/wafaa0FA/pdf-autokit.git && cd pdf-autokit
python -m pip install -e .
python -m pdfautokit demo
```
```bash
pdfautokit merge a.pdf b.pdf c.pdf -o all.pdf
pdfautokit split all.pdf -d pages/                 # one file per page
pdfautokit split all.pdf -d out/ --pages "2-4,9-" # extract a range into one file
pdfautokit rotate scan.pdf -o fixed.pdf --degrees 90 --pages 1-3
pdfautokit compress big.pdf -o small.pdf           # lossless
pdfautokit compress big.pdf -o small.pdf --image-quality 60   # lossy image re-encode
pdfautokit text report.pdf -o report.txt
pdfautokit info report.pdf
```
Page ranges are 1-based and inclusive. Use `--force` to overwrite an existing output.

## Architecture

```mermaid
flowchart LR
  CLI[cli.py] --> Core[core.py - pypdf]
  MCP[mcp_server.py optional] --> Core
  Core --> V[validate: exists, readable, not encrypted]
  V --> Op[merge / split / rotate / compress / text]
  Op --> Out[(new files; inputs untouched)]
```

## Optional MCP server (stdio)
```bash
pip install -e ".[mcp]"
pdfautokit-mcp --allow ~/Documents/pdfs
```
Tools: `pdf_info`, `pdf_extract_text`, `pdf_merge`, `pdf_split`, `pdf_rotate`, `pdf_compress`. Every input and output path must be inside an `--allow` directory; there are no delete or overwrite tools, so nothing destructive is exposed. The CLI works without MCP.

### MCP client configuration
Install the package with its MCP extra into the Python your client will use (`python -m pip install -e ".[mcp]"`), then register the server. `python -m pdfautokit.mcp_server` works on Windows, macOS and Linux without relying on PATH.

**Claude Desktop** (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "pdfautokit": {
      "command": "python",
      "args": ["-m", "pdfautokit.mcp_server", "--allow", "/path/to/folder"]
    }
  }
}
```
**Claude Code:** `claude mcp add pdfautokit -- python -m pdfautokit.mcp_server --allow /path/to/folder`

Any other stdio MCP client takes the same command and arguments. Use an absolute path to the right interpreter (for example your virtual environment's `python`) if `python` is not the one with PDFAutoKit installed. `--allow` may be repeated; `PDFAUTOKIT_ALLOWED_DIRS` (path-separator list) is an alternative. With no allowed directory the server refuses every path.

**What was verified** (real stdio sessions, see `tests/test_mcp.py`): the server starts, tools are discovered, tools return structured results on the bundled sample data, paths outside the allowed directories are refused with a readable reason and no side effect. Tools only create new output files and refuse to overwrite existing ones; input PDFs are never modified.

## Supported formats and limitations
- PDF only. Password-protected PDFs are rejected with a clear error (no password option yet).
- Compression is **lossless by default** (deflate of content streams + duplicate-object removal). Gains depend on the input: uncompressed producers shrink a lot, already-compressed files only a little, and image-heavy scans barely at all unless you opt in to `--image-quality` (lossy). If the result is not smaller, the original bytes are copied.
- Text extraction needs real text; scanned image PDFs return a warning (use OCR, see the ScanToText project in this portfolio).
- Bookmarks/forms may not survive merge or split perfectly (pypdf behavior).
- `--image-quality` (lossy) is not covered by tests or benchmarks; treat it as experimental.

## Platform support
GitHub Actions installs the package, runs the test suite and runs the demo on **Ubuntu, Windows and macOS** with **Python 3.10, 3.12 and 3.13** (9 jobs) on every push; all 9 jobs passed on the commit that added this section (Ubuntu 16 passed, Windows 16 passed, macOS 16 passed). The CI badge at the top shows the current status. Other Python versions and operating-system releases were not tested.

## Tests and benchmark
```bash
python -m pip install -e ".[dev]"     # test dependencies (pytest, mcp)
python -m pytest -q          # 15 tests; needs reportlab (installed via .[dev]) to generate PDFs
python benchmarks/bench.py 20 50 --write
```
See [BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md).

License: MIT

