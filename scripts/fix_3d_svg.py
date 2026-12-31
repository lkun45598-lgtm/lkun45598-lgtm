"""Post-process 3D contribution SVGs: replace pie chart & radar data with real data (incl. private repos)."""
import os
import math
import re
from pathlib import Path
from classic_charts import collect, save, wedges

SVG_DIR = os.environ.get("SVG_DIR", "profile-3d-contrib")
metrics = collect()
langs_sorted = metrics["languages"]
MAX_LANGS = 6
top_langs = langs_sorted[:MAX_LANGS]
other_size = sum(v["size"] for _, v in langs_sorted[MAX_LANGS:])
if other_size > 0:
    top_langs.append(("other", {"size": other_size, "color": "#444444"}))

radar_data = [
    ("Commit", min(metrics['commits'] / 1000, 1)),
    ("PullReq", min(metrics['prs'] / 50, 1)),
    ("Issue", min(metrics['issues'] / 30, 1)),
    ("Fork", min(metrics['forks'] / 20, 1)),
    ("Repo", min(metrics['repos'] / 30, 1)),
]

def animation(index):
    return ";".join(f"{min(1, max(0, (step-index)/5)):g}" for step in range(9))


def make_pie_arcs(langs, cx, cy, outer, inner):
    arcs = []
    for i, name, info, sweep, d in wedges(langs, cx, cy, outer, inner):
        if sweep < .5:
            continue
        count, anim = info["size"], animation(i)
        arc = (f'<path d="{d}" style="fill: {info["color"]};" stroke="#ffffff" stroke-width="2px">'
               f'<title>{name} {count}</title>'
               f'<animate attributeName="fill-opacity" values="{anim}" dur="3s" repeatCount="1"></animate>'
               f'</path>')
        arcs.append(arc)
    return "".join(arcs)

# === Generate new legend ===
def make_legend(langs):
    items = []
    font_size = 21.666666666666668
    for i, (name, info) in enumerate(langs):
        y_rect = 70.41666666666667 + i * 32.5
        y_text = y_rect + 10.833333333333334
        anim = animation(i)
        items.append(
            f'<rect x="0" y="{y_rect}" width="{font_size}" height="{font_size}" '
            f'fill="{info["color"]}" stroke="#ffffff" stroke-width="1px">'
            f'<animate attributeName="fill-opacity" values="{anim}" dur="3s" repeatCount="1"></animate></rect>'
            f'<text dominant-baseline="middle" x="26" y="{y_text}" fill="#00000f" font-size="{font_size}px">{name}'
            f'<animate attributeName="fill-opacity" values="{anim}" dur="3s" repeatCount="1"></animate></text>'
        )
    return "".join(items)

# === Generate radar polygon ===
def make_radar(radar_vals, max_r=156):
    """radar_vals: list of (label, 0-1 normalized value)"""
    n = len(radar_vals)
    def points(scale):
        result = []
        for i, (_, value) in enumerate(radar_vals):
            a = math.radians(-90 + i * 360 / n)
            radius = max_r * scale * value
            result.append(f"{radius*math.cos(a):.2f},{radius*math.sin(a):.2f}")
        return " ".join(result)
    start_str, end_str = points(.2), points(1)
    return (f'<polygon style="stroke-width: 4px; stroke: #47a042; fill: #47a042; fill-opacity: 0.5;" '
            f'points="{end_str}">'
            f'<animate attributeName="points" values="{start_str};{end_str}" dur="3s" repeatCount="1" fill="freeze"></animate>'
            f'</polygon>')

for svg_path in Path(SVG_DIR).glob("*.svg"):
    original = svg = svg_path.read_text(encoding="utf-8")
    # Replace only the contents of matching groups. Keep unrelated SVGs untouched.
    svg = re.sub(r'(<g transform="translate\(130, 130\)">).*?(</g></g>)',
                 lambda m: m[1] + make_pie_arcs(top_langs, 0, 0, 117, 65) + m[2], svg, flags=re.S)
    svg = re.sub(r'(<g transform="translate\(273, 0\)">).*?(</g><g transform="translate\(130, 130\)">)',
                 lambda m: m[1] + make_legend(top_langs) + m[2], svg, flags=re.S)
    svg = re.sub(r'<polygon style="stroke-width: 4px; stroke: #47a042[^>]*>.*?</polygon>',
                 lambda m: make_radar(radar_data), svg, flags=re.S)
    # Replace stars count at bottom (color may be #00000f or #cdd9e5)
    stars_pattern = r'(font-weight: bold;" x="650" y="830" text-anchor="start" fill="#[0-9a-fA-F]+">)\d+(<title>)\d+(</title>)'
    svg = re.sub(stars_pattern, rf'\g<1>{metrics["stars"]}\g<2>{metrics["stars"]}\g<3>', svg)

    if svg != original:
        save(svg_path, svg)
    else:
        print(f"No changes in {svg_path.name}")
