#!/usr/bin/env python3
"""Check a rendered CV PDF before it is mailed: every text span inside the page margins, only black text.
Writes page PNGs next to the PDF for the user's preview. Run with system python (needs pymupdf).

    python check_cv.py output/cv_x.pdf        # exit 1 if anything is cut off or coloured
"""
import sys
import pymupdf

MARGIN = 10  # pt; render_cv.py uses 15 mm side margins, so anything closer to the edge is clipped
pdf = sys.argv[1]
doc = pymupdf.open(pdf)
bad = []
for n, page in enumerate(doc, 1):
    w = page.rect.width
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                x0, _, x1, _ = s["bbox"]
                t = s["text"].strip()
                if t and (x0 < MARGIN or x1 > w - MARGIN):
                    bad.append(f"p{n} cut off at page edge: {t[:50]!r}")
                if t and s["color"] != 0:
                    bad.append(f"p{n} not black ({s['color']:06x}): {t[:50]!r}")
    page.get_pixmap(dpi=80).save(pdf.rsplit('.', 1)[0] + f"_p{n}.png")
print(f"{len(doc)} page(s); " + ("OK: everything fits, all black" if not bad else f"{len(bad)} problem(s)"))
print("\n".join(bad[:10]))
sys.exit(1 if bad else 0)
