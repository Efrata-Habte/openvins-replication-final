#!/usr/bin/env python3
"""Turn report/report.md into report/report.html, ready to print to PDF. Requires: pip install markdown"""
import base64
import re
from pathlib import Path

import markdown

R = Path(__file__).resolve().parents[1] / "report"
CSS = """
@page { size: A4; margin: 20mm 20mm 18mm; }
body { font: 10.5pt/1.38 'Times New Roman', 'Liberation Serif', serif; color: #111; }
h1 { font-size: 17pt; text-align: center; margin: 0 0 10pt; }
h2 { font-size: 13pt; margin: 13pt 0 4pt; } h3 { font-size: 11pt; margin: 9pt 0 3pt; }
h2, h3 { break-after: avoid; } p { margin: 0 0 6pt; } ol { margin: 0 0 6pt; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0; font-size: 9.2pt; line-height: 1.25; }
th, td { border: 0.5pt solid #888; padding: 2.5pt 5pt; text-align: left; vertical-align: top; }
th { background: #eee; } table { break-inside: avoid; }
img { display: block; max-width: 100%; max-height: 72mm; margin: 5pt auto; }
p:has(img) { break-after: avoid; }
code { font-size: 9pt; overflow-wrap: anywhere; }
h2[id^=appendix] { break-before: page; }
"""
html = markdown.markdown((R / "report.md").read_text(), extensions=["tables", "toc", "sane_lists"])
html = re.sub(r'src="(figures/[^"]+)"',
              lambda m: 'src="data:image/png;base64,%s"' % base64.b64encode((R / m[1]).read_bytes()).decode(), html)
(R / "report.html").write_text(f"<!DOCTYPE html><html lang='en'><meta charset='utf-8'><title>OpenVINS replication</title>"
                               f"<style>{CSS}</style><body>{html}</body></html>")
print("wrote", R / "report.html")
