#!/usr/bin/env python3
"""Turn report/report.md into report/report.html, ready to print to PDF. Requires: pip install markdown"""
import base64
import re
from pathlib import Path

import markdown

R = Path(__file__).resolve().parents[1] / "report"
TITLE = "Replicating OpenVINS on EuRoC V1_01_easy and Comparing It with cuVSLAM"
CSS = """
@page { size: A4; margin: 22mm 22mm 20mm;
        @bottom-center { content: "Page " counter(page) " of " counter(pages);
                         font: 8.5pt 'Times New Roman', serif; color: #555; } }
@page { @top-left { content: "Replicating OpenVINS on EuRoC V1_01_easy";
                    font: italic 8.5pt 'Times New Roman', serif; color: #555; }
        @top-right { content: "Efrata Melese, UGR/6776/16";
                     font: italic 8.5pt 'Times New Roman', serif; color: #555; } }
@page :first { @top-left { content: ""; } @top-right { content: ""; } }
body { font: 10.5pt/1.36 'Times New Roman', 'Liberation Serif', serif; color: #111; }
h1 { font-size: 18pt; line-height: 1.2; text-align: center; margin: 0 0 7pt; }
h1 + p { text-align: center; margin: 0 0 9pt; }
h2 { font-size: 13pt; margin: 14pt 0 5pt; } h3 { font-size: 11pt; margin: 10pt 0 4pt; }
h2, h3 { break-after: avoid; } ol, ul { margin: 0 0 6pt; } li { margin-bottom: 2pt; }
p { margin: 0 0 6pt; text-align: justify; hyphens: auto; orphans: 2; widows: 2; }
table { border-collapse: collapse; width: 100%; margin: 3pt 0 9pt; font-size: 9pt; line-height: 1.25;
        border-top: 1pt solid #222; border-bottom: 1pt solid #222; break-inside: avoid; }
th, td { border-bottom: 0.4pt solid #bbb; padding: 1.8pt 5pt; text-align: left; vertical-align: top; }
th { border-bottom: 0.8pt solid #222; background: #f3f3f3; }
h1 + p + table thead { display: none; } h1 + p + table td:first-child { width: 24mm; }
img { display: block; max-width: 100%; max-height: 68mm; margin: 5pt auto 3pt; }
p:has(img) { break-after: avoid; }
p.caption { font-size: 9pt; line-height: 1.25; text-align: center; hyphens: manual; margin: 2pt 0 9pt; }
p.table { break-after: avoid; margin: 7pt 0 3pt; }
a { color: #1a3f7a; text-decoration: none; }
code { font-size: 8.8pt; overflow-wrap: anywhere; }
h2[id^=appendix], h2#references { break-before: page; }
"""
html = markdown.markdown((R / "report.md").read_text(), extensions=["tables", "toc", "sane_lists", "smarty"])
html = re.sub(r'src="(figures/[^"]+)"',
              lambda m: 'src="data:image/png;base64,%s"' % base64.b64encode((R / m[1]).read_bytes()).decode(), html)
html = re.sub(r"<p>((Figure|Table) [AB]?\d+\.)", lambda m: '<p class="caption %s"><b>%s</b>' % (m[2].lower(), m[1]), html)
html = re.sub(r"(\d) (m|s|ms|deg|Hz|px|GiB)\b", "\\1\u00a0\\2", html)  # keep units with their numbers
(R / "report.html").write_text(f"<!DOCTYPE html><html lang='en'><meta charset='utf-8'><title>{TITLE}</title>"
                               f"<style>{CSS}</style><body>{html}</body></html>")
print("wrote", R / "report.html")
