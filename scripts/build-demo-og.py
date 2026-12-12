#!/usr/bin/env python3
"""Draw demo/og.png, the /demo link preview, from the numbers in demo/index.html (run refresh-demo.py first)."""
import json, re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
page = (ROOT / "demo" / "index.html").read_text()
d = json.loads(re.search(r'<script type="application/json" id="demo-data">(.*?)</script>', page, re.S).group(1).replace("<\\/", "</"))
st, c = d["states"], d["chart"]
x0, x1, y0, yT, maxR = 60, 520, 430, 40, 30
X = lambda y: x0 + (x1 - x0) * y / 30
Y = lambda r: y0 - (y0 - yT) * r / maxR

def path(r10, r30):
    xs, ys = [0, 10, 30], [0, r10, r30]
    dd = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(2)]
    m = [dd[0] * 0.35, 0 if dd[0] * dd[1] <= 0 else 2 / (1 / dd[0] + 1 / dd[1]), dd[1]]
    out = f"M{X(0)} {Y(0)}"
    for i in range(2):
        h = xs[i + 1] - xs[i]
        out += f" C{X(xs[i] + h / 3)} {Y(ys[i] + m[i] * h / 3)} {X(xs[i + 1] - h / 3)} {Y(ys[i + 1] - m[i + 1] * h / 3)} {X(xs[i + 1])} {Y(ys[i + 1])}"
    return out

now, both = st["none"], st["both"]
html = f"""<!DOCTYPE html><html><head><style>body{{margin:0;width:1200px;height:630px;background:#F8F5F3;font-family:"DejaVu Sans",sans-serif;color:#1D1416;display:flex;position:relative}}
.l{{width:560px;padding:60px 0 0 64px}}.t{{font-size:40px;font-weight:700;line-height:1.15}}.s{{font-size:25px;color:#6F6064;margin-top:18px;line-height:1.35}}
.n{{margin-top:40px;font-size:38px;font-weight:700;color:#1E7148}}.ns{{font-size:21px;color:#6F6064;margin-top:8px;line-height:1.3}}.b{{position:absolute;left:64px;bottom:44px;font-size:19px;letter-spacing:.16em;font-weight:700;color:#861327}}</style></head>
<body><div class="l"><div class="t">57, BP {c['sbp']}/{c['dbp']},<br>LDL-C {c['ldl_c']}, A1c {c['a1c']}%</div><div class="s">What do today&rsquo;s guidelines say? Tap a treatment and watch his risk bend.</div>
<div class="n">About {both['fewer']} fewer in 100</div><div class="ns">men like him over 30 years,<br>with BP to goal and a statin</div></div>
<svg width="640" height="630" viewBox="0 0 640 520"><line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="#DDD0CF" stroke-width="3"/>
<path d="{path(now['r10'], now['r30'])}" fill="none" stroke="#861327" stroke-width="7" stroke-linecap="round"/><path d="{path(both['r10'], both['r30'])}" fill="none" stroke="#1E7148" stroke-width="9" stroke-linecap="round"/>
<text x="{x1 + 14}" y="{Y(now['r30']) + 14}" font-size="40" font-weight="700" fill="#861327">{round(now['r30'])}%</text>
<text x="{x1 + 14}" y="{Y(both['r30']) + 14}" font-size="40" font-weight="700" fill="#1E7148">{round(both['r30'])}%</text>
<text x="{x0}" y="{y0 + 40}" font-size="22" fill="#6F6064">Age 57, today</text><text x="{x1}" y="{y0 + 40}" font-size="22" fill="#6F6064" text-anchor="end">Age 87</text></svg>
<div class="b">RISK CONTINUUM &middot; SYNTHETIC PATIENT</div></body></html>"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1200, "height": 630})
    pg.set_content(html); pg.screenshot(path=str(ROOT / "demo" / "og.png")); b.close()
print("Wrote demo/og.png")
