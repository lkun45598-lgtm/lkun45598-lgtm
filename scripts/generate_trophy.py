"""Generate trophy SVG using GraphQL API (includes private + collab repos)."""
import os
from bisect import bisect_right

from classic_charts import collect, save

OUTPUT = os.environ.get("OUTPUT", "stats/trophy.svg")
metrics = collect()
langs = len(metrics["languages"])

trophies = [
    ("Stars", metrics['stars'], [1, 10, 50, 100, 500, 1000]),
    ("Commits", metrics['commits'], [10, 100, 500, 1000, 2000, 5000]),
    ("Repos", metrics['repos'], [1, 5, 10, 30, 50, 100]),
    ("Followers", metrics['followers'], [1, 10, 50, 100, 500, 1000]),
    ("Forks", metrics['forks'], [1, 5, 10, 30, 50, 100]),
    ("Languages", langs, [1, 3, 5, 8, 10, 15]),
]

rank_colors = {"?": "#1e293b", "C": "#1e3a8a", "B": "#1e3a8a", "A": "#164e63",
               "S": "#155e75", "SS": "#0e7490", "SSS": "#0891b2"}


def get_rank(value, thresholds):
    return ["?", "C", "B", "A", "S", "SS", "SSS"][bisect_right(thresholds, value)]

W, H, cols, pad = 120, 120, 6, 8
total_w = cols * (W + pad) - pad

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{H}" viewBox="0 0 {total_w} {H}">',
    '<style>',
    '  .label { font: bold 11px "Segoe UI", sans-serif; fill: #cdd9e5; }',
    '  .value { font: bold 16px "Segoe UI", sans-serif; fill: #ffffff; }',
    '  .rank  { font: bold 22px "Segoe UI", sans-serif; }',
    '</style>',
]

for i, (label, value, thresholds) in enumerate(trophies):
    rank = get_rank(value, thresholds)
    stroke = rank_colors[rank]
    x = i * (W + pad)
    svg.append(f'<g transform="translate({x}, 0)">')
    svg.append(f'  <rect x="0" y="0" width="{W}" height="{H}" rx="8" fill="#161b22" stroke="{stroke}" stroke-width="1.5" />')
    svg.append(f'  <rect x="{W-32}" y="4" width="28" height="18" rx="4" fill="{stroke}" />')
    svg.append(f'  <text x="{W-18}" y="16" text-anchor="middle" class="rank" style="font-size:11px; fill:#fff;">{rank}</text>')
    svg.append(f'  <text x="{W//2}" y="50" text-anchor="middle" style="font-size:26px;">🏆</text>')
    svg.append(f'  <text x="{W//2}" y="78" text-anchor="middle" class="value">{value}</text>')
    svg.append(f'  <text x="{W//2}" y="100" text-anchor="middle" class="label">{label}</text>')
    svg.append('</g>')

svg.append('</svg>')

save(OUTPUT, "\n".join(svg))
for label, value, thresholds in trophies:
    print(f"  {label}: {value} (Rank {get_rank(value, thresholds)})")
