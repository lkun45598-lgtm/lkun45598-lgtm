"""Generate Language Donut Chart & Skills Radar Chart SVGs."""
import os
import math
from classic_charts import collect, save, wedges

DONUT_OUTPUT = os.environ.get("DONUT_OUTPUT", "stats/lang-donut.svg")
RADAR_OUTPUT = os.environ.get("RADAR_OUTPUT", "stats/skills-radar.svg")
metrics = collect()
langs_sorted = [(k, v) for k, v in metrics['languages'] if k != "Jupyter Notebook"][:6]
total_size = sum(v["size"] for _, v in langs_sorted)

# === Generate Donut Chart ===
W, H = 400, 300
cx, cy, R, r = 140, 150, 100, 55  # outer/inner radius

svg = f'''<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">
<rect width="{W}" height="{H}" rx="4.5" fill="#0d1117" />
<text x="{W//2}" y="30" text-anchor="middle" fill="#0891b2" font-family="'Segoe UI', Ubuntu, sans-serif" font-weight="600" font-size="16">Language Distribution</text>
'''

for _, _, info, _, d in wedges(langs_sorted, cx, cy, R, r):
    svg += f'<path d="{d}" fill="{info["color"]}" stroke="#0d1117" stroke-width="2" />\n'

# Center text
svg += f'<circle cx="{cx}" cy="{cy}" r="{r-2}" fill="#0d1117" />\n'
svg += f'<text x="{cx}" y="{cy-5}" text-anchor="middle" fill="#ffffff" font-family="\'Segoe UI\', sans-serif" font-weight="700" font-size="20">{len(metrics["languages"])}</text>\n'
svg += f'<text x="{cx}" y="{cy+15}" text-anchor="middle" fill="#64748b" font-family="\'Segoe UI\', sans-serif" font-size="11">Languages</text>\n'

# Legend (right side)
for i, (name, info) in enumerate(langs_sorted):
    lx, ly = 265, 65 + i * 35
    pct = info["size"] / total_size * 100
    svg += f'<circle cx="{lx}" cy="{ly}" r="6" fill="{info["color"]}" />\n'
    svg += f'<text x="{lx+14}" y="{ly+4}" fill="#ffffff" font-family="\'Segoe UI\', sans-serif" font-size="13" font-weight="600">{name}</text>\n'
    svg += f'<text x="{lx+14}" y="{ly+18}" fill="#64748b" font-family="\'Segoe UI\', sans-serif" font-size="11">{pct:.1f}%</text>\n'

svg += '</svg>'

save(DONUT_OUTPUT, svg)

caps = [("Commits", "commits", 2000), ("Stars", "stars", 200), ("PRs", "prs", 100),
        ("Repos", "repos", 50), ("Followers", "followers", 100), ("Contrib", "contributed", 20)]
skills = [(label, min(metrics[key]/cap, 1)) for label, key, cap in caps]

RW, RH = 400, 350
rcx, rcy, rR = 200, 190, 120
n = len(skills)

rsvg = f'''<svg width="{RW}" height="{RH}" viewBox="0 0 {RW} {RH}" xmlns="http://www.w3.org/2000/svg">
<rect width="{RW}" height="{RH}" rx="4.5" fill="#0d1117" />
<text x="{RW//2}" y="30" text-anchor="middle" fill="#0891b2" font-family="'Segoe UI', Ubuntu, sans-serif" font-weight="600" font-size="16">Skills Radar</text>
'''

def vertices(levels):
    for i, level in enumerate(levels):
        angle = math.radians(-90 + i * 360 / n)
        yield rcx + rR * level * math.cos(angle), rcy + rR * level * math.sin(angle)


def coords(points):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


for level in [0.25, 0.5, 0.75, 1.0]:
    ring = coords(vertices([level] * n))
    rsvg += f'<polygon points="{ring}" fill="none" stroke="#1e293b" stroke-width="1" />\n'
for px, py in vertices([1] * n):
    rsvg += f'<line x1="{rcx}" y1="{rcy}" x2="{px:.1f}" y2="{py:.1f}" stroke="#1e293b" stroke-width="1" />\n'

points = list(vertices(val for _, val in skills))
rsvg += f'<polygon points="{coords(points)}" fill="#0891b2" fill-opacity="0.25" stroke="#06b6d4" stroke-width="2.5" />\n'
labels = vertices([1 + 25/rR] * n)
for (label, val), (px, py), (lx, ly) in zip(skills, points, labels):
    rsvg += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="#06b6d4" stroke="#0d1117" stroke-width="2" />\n'
    anchor = "middle" if abs(lx-rcx) < 1 else "start" if lx > rcx else "end"
    rsvg += f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" fill="#cdd9e5" font-family="\'Segoe UI\', sans-serif" font-size="13" font-weight="600">{label}</text>\n'
    # Value below label
    rsvg += f'<text x="{lx:.1f}" y="{ly+14:.1f}" text-anchor="{anchor}" fill="#64748b" font-family="\'Segoe UI\', sans-serif" font-size="10">{int(val*100)}%</text>\n'

rsvg += '</svg>'

save(RADAR_OUTPUT, rsvg)
for label, val in skills:
    print(f"  {label}: {int(val*100)}%")
