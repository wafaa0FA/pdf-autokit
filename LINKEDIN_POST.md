I got tired of uploading contracts to random "free PDF merger" websites. So I built PDF AutoKit: merge, split, rotate, compress and extract text, entirely on your machine.

It is a small Python CLI on top of pypdf. It never modifies the input, refuses to overwrite existing outputs without `--force`, and rejects encrypted or corrupt files with a clear message. An optional MCP server exposes the same operations to AI assistants, limited to folders you allow, with no delete tools.

Measured on my machine (Windows 11, Python 3.13), 1,000 synthetic pages:
- Merge: about 1,040 pages/s. Split to single pages: about 420 pages/s. Rotate: about 1,000 pages/s.
- Text extraction: 103 pages/s, and 1,000/1,000 pages returned their own unique token.
- Lossless compression: 83.8% smaller on uncompressed PDFs, but only 14.5% on PDFs that were already compressed. Savings depend on the source.
- Peak Python heap: 43 MB

Try it: `python -m pdfautokit demo`

Limits: no password support yet, scanned PDFs need OCR, and I did not benchmark image-heavy files.

Repo: [GitHub URL placeholder]

#Python #PDF #Automation #OpenSource #Privacy
