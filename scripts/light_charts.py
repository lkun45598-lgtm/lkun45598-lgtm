"""Light, code-native charts backed by the saved daily and repository data."""
from __future__ import annotations

import datetime as dt
import json
import math
import update_profile as base


def calendar_3d(data):
    days = data["contribution_days"]
    peak = max((d["count"] for d in days), default=0)
    rows = [base.text(28, 39, "3D contributions", 22, "#172033", 600),
            base.text(28, 64, f"{data['contribution_start']} — {data['contribution_end']}", 12, "#64748b")]
    def point(col, row, height=0):
        return 65 + col * 14.7 + row * 17, 414 - col * 4.7 + row * 10.4 - height
    def polygon(points, fill, extra=""):
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        return f'<polygon points="{coords}" fill="{fill}" {extra}/>'
    plate = [point(-.8, -.8), point(53.2, -.8), point(53.2, 7.5), point(-.8, 7.5)]
    rows += [polygon([(x, y+9) for x, y in plate], "#edf2ef"),
             polygon(plate, "#f7faf8", 'stroke="#dfe9e2" stroke-width="1"')]
    offset = (dt.date.fromisoformat(days[0]["date"]).weekday() + 1) % 7
    cells = [(i//7, i%7, day) for i, day in enumerate(days, offset)]
    tops = ["#e6eee8", "#c3e6ce", "#8bd1a5", "#4db87b", "#24935a", "#177747"]
    sides = ["#d7e2d9", "#a6d6b6", "#6cb98a", "#369860", "#1b7949", "#10613a"]
    # Draw the far rows first, using projected depth rather than week/day sums.
    for col, row, day in sorted(cells, key=lambda c: (point(c[0], c[1])[1], c[0])):
        count = day["count"]
        height = 1.5 if not count else 4 + 58 * math.sqrt(count / max(1, peak))
        level = 0 if not count else min(5, 1 + int(4 * math.sqrt(count / max(1, peak))))
        ground = [point(col, row), point(col+.76, row), point(col+.76, row+.76), point(col, row+.76)]
        top = [(x, y-height) for x, y in ground]
        rows.append(f'<g><title>{day["date"]}: {count} contributions</title>')
        rows += [polygon([ground[0], ground[3], top[3], top[0]], sides[level]),
                 polygon([ground[3], ground[2], top[2], top[3]], sides[level]),
                 polygon(top, tops[level], 'stroke="#ffffff" stroke-opacity=".35" stroke-width=".45"'), '</g>']
    for col, row, day in cells:
        date = dt.date.fromisoformat(day["date"])
        if date.day == 1:
            x, y = point(col, 8.7)
            rows.append(base.text(x, y, date.strftime("%b"), 10, "#64748b", anchor="middle"))
    rows.append(base.text(28, 535, "One bar per day · square-root height scale · exact daily values in tooltips", 11, "#64748b"))
    rows.append(base.text(28, 562, "GitHub visible contribution calendar · " + data["updated_at"], 10, "#64748b"))
    rows.append(base.text(786, 558, "Less", 10, "#64748b"))
    for i, color in enumerate(tops):
        rows.append(f'<rect x="{816+i*21}" y="547" width="15" height="13" rx="2" fill="{color}"/>')
    rows.append(base.text(978, 558, "More", 10, "#64748b", anchor="end"))
    return base.svg("3D contributions", "365 daily contributions on a light isometric calendar; height is square-root scaled", 1010, 582, rows)


def history_records(data, stats):
    path = stats / "star-snapshots.json"
    records = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    merged = {row["updated_at"]: dict(row) for row in records}
    snapshots = []
    earlier = stats / "earlier-profile-snapshot.json"
    if earlier.exists():
        snapshots.append(json.loads(earlier.read_text(encoding="utf-8")))
    snapshots.append(data)
    for snapshot in snapshots:
        stamp = snapshot["updated_at"]
        row = merged.setdefault(stamp, {})
        row.update(updated_at=stamp, stars=sum(r["stars"] for r in snapshot["repositories"]))
        # An absent repository has no observation. In particular TokenVane has
        # no invented zero before its creation or before the first snapshot.
        names = {repo for repo, _, _ in base.STAR_REPOS}
        row["projects"] = {r["name"]: r["stars"] for r in snapshot["repositories"] if r["name"] in names}
    result = sorted(merged.values(), key=lambda row: row["updated_at"])
    for row in result:
        dt.datetime.strptime(row["updated_at"], "%Y-%m-%d %H:%M UTC")
        for value in [row["stars"], *row.get("projects", {}).values()]:
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError("Star observations must be nonnegative integers")
    return result


def star_history(events, mobile=False):
    from sketch_stars import star_history as render_handdrawn
    return render_handdrawn(events, mobile)
