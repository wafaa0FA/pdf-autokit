# Benchmark results

Run: `python benchmarks/bench.py 20 50` on Windows 11, Python 3.13.17, Intel64 Family 6 Model 183 Stepping 1, GenuineIntel.
Dataset: 20 PDFs x 50 pages = 1000 pages (40 text lines per page, generated with reportlab).

| Operation | Result | Notes |
|---|---|---|
| Merge | 1,038 pages/s | 0.96 s for 1000 pages |
| Split (one file per page) | 417 pages/s | 2.40 s, 1000 files |
| Rotate all pages | 1,006 pages/s | 0.99 s |
| Extract text | 103 pages/s | 9.68 s |
| Compress, uncompressed inputs | 4.40 MB -> 0.71 MB | 83.8% saved |
| Compress, already-compressed inputs | 0.83 MB -> 0.71 MB | 14.5% saved |
| Compress time | 2.92 s | for 40 files |

| Correctness | Result |
|---|---|
| Page counts after merge and split | PASS |
| Rotation applied to every page | PASS |
| Text extraction recall (page token found on its own page) | 100.00% (1000/1000) |
| Peak Python heap (all operations) | 43 MB |

Methodology: single run; synthetic text-only PDFs. Compression is lossless (stream deflate + duplicate-object removal), so
savings depend heavily on the input: files already deflated by their producer shrink little. Image-heavy PDFs are not
covered by this benchmark. Heap covers Python allocations only.
