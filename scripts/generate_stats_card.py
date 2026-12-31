"""Generate GitHub Stats & Languages SVG cards using GraphQL API (includes private + contributed repos)."""
import os
import math
from bisect import bisect_left
from classic_charts import collect, save

STATS_OUTPUT = os.environ.get("STATS_OUTPUT", "stats/github-stats.svg")
LANGS_OUTPUT = os.environ.get("LANGS_OUTPUT", "stats/languages.svg")
metrics = collect()
langs_sorted = [(k, v) for k, v in metrics['languages'] if k != "Jupyter Notebook"][:8]
total_size = sum(v["size"] for _, v in langs_sorted)

def calc_rank(commits, prs, issues, stars, followers):
    score = (commits * 0.25 + prs * 0.5 + issues * 0.25 + stars * 0.25 + followers * 0.5)
    level = 1 - (1 / (1 + math.exp(-((score - 50) / 25))))
    bands = [0.01, 0.05, 0.15, 0.25, 0.45, 0.65]
    return ["S+", "S", "A++", "A+", "A", "B+", "B"][bisect_left(bands, level)], level

rank, rank_pct = calc_rank(metrics['commits'], metrics['prs'], metrics['issues'], metrics['stars'], metrics['followers'])

stats_items = [
    ("Total Stars Earned", str(metrics['stars']), "⭐"),
    ("Total Commits", str(metrics['commits']), "📝"),
    ("Total PRs", str(metrics['prs']), "🔀"),
    ("Total Issues", str(metrics['issues']), "❗"),
    ("Contributed to", str(metrics['contributed']), "📦"),
]

# === Generate Stats SVG ===
def card(title):
    return f'''<svg width="495" height="195" viewBox="0 0 495 195" xmlns="http://www.w3.org/2000/svg">
<rect width="495" height="195" rx="4.5" fill="#0d1117" />
<text x="25" y="35" fill="#0891b2" font-family="'Segoe UI', Ubuntu, sans-serif" font-weight="600" font-size="18">{title}</text>
'''


svg = card("My GitHub Statistics")

# Stats list
for i, (label, value, icon) in enumerate(stats_items):
    y = 65 + i * 25
    svg += f'<text x="25" y="{y}" fill="#ffffff" font-family="\'Segoe UI\', sans-serif" font-size="14" font-weight="600">{icon} {label}:</text>\n'
    svg += f'<text x="240" y="{y}" fill="#ffffff" font-family="\'Segoe UI\', sans-serif" font-size="14" font-weight="700">{value}</text>\n'

# Rank circle
cx, cy, r = 400, 110, 40
circumference = 2 * 3.14159 * r
offset = circumference * rank_pct
svg += f'''
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#0891b2" stroke-width="6" opacity="0.2" />
<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#0891b2" stroke-width="6" stroke-dasharray="{circumference:.1f}" stroke-dashoffset="{offset:.1f}" stroke-linecap="round" transform="rotate(-90 {cx} {cy})" opacity="0.8" />
<text x="{cx}" y="{cy + 8}" text-anchor="middle" fill="#ffffff" font-family="\'Segoe UI\', sans-serif" font-weight="800" font-size="24">{rank}</text>
'''

svg += '</svg>'

save(STATS_OUTPUT, svg)

# === Generate Languages SVG (same width as stats for equal height in table) ===
lsvg = card("Most Used Languages")

# Progress bar
bar_x, bar_y, bar_w, bar_h = 25, 50, 435, 8
lsvg += f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="#161b22" />\n'
offset_x = bar_x
for name, info in langs_sorted:
    pct = info["size"] / total_size
    w = pct * bar_w
    lsvg += f'<rect x="{offset_x:.1f}" y="{bar_y}" width="{w:.1f}" height="{bar_h}" fill="{info["color"]}" />\n'
    offset_x += w

# Round corners
lsvg += f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="none" stroke="#0d1117" stroke-width="0.5" />\n'

# Language list (2 columns)
per_col = (len(langs_sorted) + 1) // 2
for i, (name, info) in enumerate(langs_sorted):
    col, row = divmod(i, per_col)
    x = 25 + col * 220
    y = 80 + row * 25
    pct = info["size"] / total_size * 100
    lsvg += f'<circle cx="{x}" cy="{y - 4}" r="5" fill="{info["color"]}" />\n'
    lsvg += f'<text x="{x + 12}" y="{y}" fill="#ffffff" font-family="\'Segoe UI\', sans-serif" font-size="12">{name} <tspan fill="#64748b">{pct:.1f}%</tspan></text>\n'

lsvg += '</svg>'

save(LANGS_OUTPUT, lsvg)
for name, info in langs_sorted:
    print(f"  {name}: {info['size']/total_size*100:.1f}%")
