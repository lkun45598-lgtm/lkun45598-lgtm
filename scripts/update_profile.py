"""Refresh profile SVGs from GitHub. Python 3.10+, standard library only.

Fetch and validate the complete snapshot before replacing existing charts.
All-repository refresh requires private-repository access. Use GH_TOKEN or run
refresh_features.py --git-credentials with an existing local GitHub login.
"""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
import subprocess
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
USERNAME = os.environ.get("GITHUB_PROFILE_USER", "lkun45598-lgtm")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
STAR_REPOS = [
    ("SST_Reconstruction_Diffusion", "SST Diffusion", "#087e8b"),
    ("TokenVane", "TokenVane", "#3662ea"),
    ("Wave_movie", "Wave_movie", "#8b5acf"),
    ("Reconstruction-Diffusion-Assimilation-", "Assimilation", "#b87518"),
]
# Chart selection is independent of the five featured work descriptions.
STAR_HISTORY_REPOS = [
    ("TokenVane", "TokenVane", "#f04728"),
    ("SST_Data_Imputation", "SST_Data_Imputation", "#24a8dc"),
    ("SST_FTM", "SST_FTM", "#e8c83c"),
    ("SST_Data_Imputation_2.0", "SST_Data_Imputation_2.0", "#ee83b5"),
    ("Ifactformer-Earthquake-Prediction", "Ifactformer", "#49a66b"),
]
LANG_COLORS = {"Python": "#3572a5", "Jupyter Notebook": "#da5b0b", "Rust": "#b6784e",
               "TypeScript": "#3178c6", "TeX": "#3d6117", "Shell": "#5d9a35", "C": "#7c8490",
               "C++": "#b24c7c", "JavaScript": "#b59d22", "HTML": "#db5632", "CSS": "#7353aa"}



def request(url: str, payload: dict | None = None, accept: str = "application/vnd.github+json") -> bytes:
    headers = {"User-Agent": "github-profile-refresh", "Accept": accept}
    if TOKEN and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, headers=headers, data=data)
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        # Do not print request headers or credentials.
        raise RuntimeError(f"GitHub request failed: HTTP {exc.code}; no snapshot was replaced") from None


def api(path: str, **kwargs):
    return json.loads(request("https://api.github.com" + path, **kwargs))


def pages(path: str, **kwargs) -> list:
    result = []
    for page in range(1, 1001):
        batch = api(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}", **kwargs)
        if not isinstance(batch, list):
            raise ValueError(f"Expected a GitHub list at {path}")
        result.extend(batch)
        if len(batch) < 100:
            return result
    raise ValueError(f"Pagination did not finish at {path}")


class ContributionParser(HTMLParser):
    """Read dates and exact counts from GitHub's accessible calendar tooltips."""

    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.target = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-date" in attrs and "id" in attrs:
            self.cells[attrs["id"]] = attrs["data-date"]
            if "data-count" in attrs:
                self.counts[attrs["id"]] = int(attrs["data-count"])
        if tag == "tool-tip" and attrs.get("for"):
            self.target, self.parts = attrs["for"], []

    def handle_data(self, data):
        if self.target:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.target:
            match = re.search(r"\b([\d,]+|No) contributions?\b", " ".join(self.parts), flags=re.I)
            if match:
                value = match.group(1)
                self.counts[self.target] = 0 if value.lower() == "no" else int(value.replace(",", ""))
            self.target = None

    def days(self):
        return {date: self.counts[key] for key, date in self.cells.items() if key in self.counts}


def contributions(start: dt.date, end: dt.date) -> tuple[list, str]:
    # Use the same public visibility locally and in Actions. GitHub selects one
    # year per HTML calendar, even when a request's date range spans two years.
    days = {}
    for year in range(start.year, end.year + 1):
        url = f"https://github.com/users/{USERNAME}/contributions?from={year}-01-01&to={year}-12-31"
        parser = ContributionParser()
        parser.feed(request(url, accept="text/html").decode("utf-8"))
        days.update(parser.days())
    source = "GitHub public profile contribution calendar"
    dates = [start + dt.timedelta(days=i) for i in range((end - start).days + 1)]
    if any(str(day) not in days for day in dates):
        raise ValueError("Contribution calendar is incomplete; existing charts were preserved")
    return [{"date": str(day), "count": days[str(day)]} for day in dates], source


def git_credential_token() -> str:
    environment = os.environ.copy()
    environment.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    result = subprocess.run(["git", "credential", "fill"],
                            input=f"protocol=https\nhost=github.com\nusername={USERNAME}\n\n",
                            text=True, capture_output=True, timeout=25, env=environment)
    fields = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    token = fields.get("password", "")
    if not token:
        raise RuntimeError("No saved GitHub login is available for the requested account")
    return token


def aggregate_repository_rows(rows, account):
    expected_public = account["public_repos"]
    expected_private = account.get("owned_private_repos")
    if expected_private is None:
        raise ValueError("Authenticated account must report its owned private-repository count")
    public = [row for row in rows if not row["private"]]
    private = [row for row in rows if row["private"]]
    if len(public) != expected_public or len(private) != expected_private:
        raise ValueError("Repository coverage is incomplete; full-account statistics were not written")
    languages = {}
    for row in rows:
        for name, size in row["languages"].items():
            if not isinstance(size, int) or isinstance(size, bool) or size < 0:
                raise ValueError("Language byte counts must be nonnegative integers")
            languages[name] = languages.get(name, 0) + size
    # Private names and per-repository metadata stay in memory, never in the
    # publishable snapshot. Only their aggregate contribution is retained.
    return {"repositories": public, "languages": languages,
            "repository_totals": {"count": len(rows), "stars": sum(row["stars"] for row in rows)},
            "repository_coverage": {"expected_public": expected_public, "expected_private": expected_private,
                                    "public": len(public), "private": len(private), "total": len(rows),
                                    "forks": sum(row["fork"] for row in rows),
                                    "language_responses": len(rows), "complete": True,
                                    "includes_forks": True, "includes_notebooks": True}}


def collect() -> dict:
    if not TOKEN:
        raise RuntimeError("All-repository statistics require a GitHub token with access to private repositories")
    now = dt.datetime.now(dt.timezone.utc)
    end = now.date()
    start = end - dt.timedelta(days=364)
    account = api("/user")
    if account.get("login", "").lower() != USERNAME.lower():
        raise ValueError("The authenticated GitHub account does not match this profile")
    repos = pages("/user/repos?affiliation=owner&visibility=all&sort=full_name")
    if any(repo["owner"]["login"].lower() != USERNAME.lower() for repo in repos):
        raise ValueError("Repository owner mismatch")
    def repo_data(repo):
        return {"name": repo["name"], "url": repo["html_url"], "private": repo["private"], "fork": repo["fork"],
                "stars": repo["stargazers_count"], "forks": repo["forks_count"],
                "created_at": repo["created_at"], "pushed_at": repo["pushed_at"],
                "languages": api(f"/repos/{USERNAME}/{repo['name']}/languages")}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(repo_data, repos))
    aggregates = aggregate_repository_rows(rows, account)
    days, source = contributions(start, end)
    return {"schema_version": 2, "login": USERNAME, "updated_at": now.strftime("%Y-%m-%d %H:%M UTC"),
            "repository_scope": "All owned repositories: public, private and forks; Jupyter notebooks included",
            "language_source": "GitHub repository language bytes", "contribution_source": source,
            "contribution_start": str(start), "contribution_end": str(end), "followers": account["followers"],
            **aggregates, "contribution_days": days}


def collect_star_events():
    def series(item):
        repo, title, color = item
        stars = pages(f"/repos/{USERNAME}/{repo}/stargazers", accept="application/vnd.github.star+json")
        meta = api(f"/repos/{USERNAME}/{repo}")
        dates = sorted(row["starred_at"] for row in stars)
        if len(dates) != meta["stargazers_count"]:
            raise ValueError("Star count changed during collection; retry the refresh")
        return {"repo": repo, "title": title, "color": color, "created_at": meta["created_at"],
                "stars": len(dates), "starred_at": dates}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(series, STAR_HISTORY_REPOS))
    return {"schema_version": 1, "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": "GitHub REST current stargazers with starred_at timestamps", "series": values}


def text(x, y, value, size=13, fill="#e6edf3", weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{html.escape(str(value))}</text>')


def svg(title, description, width, height, body, framed=False, background="#ffffff"):
    # One palette for all statistics cards, independent of the viewer's theme.
    palette = {
        "#e6edf3": "#172033", "#fff": "#172033", "#f2f6fc": "#172033",
        "#67d8dc": "#172033", "#81acff": "#172033", "#8cb4ff": "#4971be",
        "#a7b6c7": "#52627a", "#9aabbd": "#64748b", "#a9b6c9": "#52627a",
        "#9aaac0": "#64748b", "#abb9cd": "#52627a", "#b5c2d6": "#52627a",
        "#acb9cc": "#52627a", "#8e9fb6": "#64748b", "#b4c8e7": "#52627a",
        "#151d2a": "#f5f8fd", "#1c2938": "#edf2f8", "#243243": "#edf2f8",
        "#263245": "#e4eaf2", "#253246": "#e4eaf2",
    }
    content = re.sub(r"#[0-9a-fA-F]{3,8}\b", lambda m: palette.get(m[0].lower(), m[0]), "".join(body))
    frame = 'rx="12" stroke="#dfe6ef"' if framed else 'rx="0" stroke="none"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">'
            f'<title id="title">{html.escape(title)}</title><desc id="desc">{html.escape(description)}</desc>'
            '<g font-family="Segoe UI, Helvetica, Arial, sans-serif">'
            f'<rect x=".5" y=".5" width="{width-1}" height="{height-1}" {frame} '
            f'fill="{background}"/>' + content + '</g></svg>\n')


def repository_count(data):
    return data.get("repository_totals", {}).get("count", len(data["repositories"]))


def repository_stars(data):
    return data.get("repository_totals", {}).get("stars", sum(r["stars"] for r in data["repositories"]))


def stats_card(data, mobile=False):
    width, height = (505, 358) if mobile else (1010, 196)
    accent, ink, subtle = "#11654e", "#202b26", "#505c54"
    serif = '<g font-family="Georgia, Times New Roman, serif">'
    rows = [
        serif, text(28, 42, "GitHub overview", 28, ink), "</g>",
        text(width - 28, 40, data["updated_at"], 14 if mobile else 13, subtle, anchor="end"),
        f'<path d="M28 61H{width-28}" stroke="#b9c7be"/>',
    ]
    metrics = [(repository_count(data), "Repositories"),
               (repository_stars(data), "Repository stars"),
               (data["followers"], "Followers"),
               (sum(day["count"] for day in data["contribution_days"]), "Contributions / 365 days")]
    for index, (value, label) in enumerate(metrics):
        x = 28 + (index % 2) * 230 if mobile else (28, 272, 516, 760)[index]
        y = 126 + (index // 2) * 134 if mobile else 121
        rows += [f'<g data-metric="{index}" font-family="Georgia, Times New Roman, serif">',
                 text(x, y, f"{value:,}", 52 if mobile else 48, accent), "</g>",
                 text(x, y + 30, label, 18 if mobile else 17, ink)]
        if index == 0 and data.get("repository_coverage"):
            c = data["repository_coverage"]
            rows.append(text(x, y + 52, f"{c['public']} public / {c['private']} private", 15 if mobile else 14, subtle))
    return svg("GitHub overview", data["repository_scope"] + "; profile-visible contributions within 365 days", width, height, rows, background="#faf9f4")


def languages_card(data, mobile=False):
    languages = sorted(((name, size) for name, size in data["languages"].items() if size > 0), key=lambda item: (-item[1], item[0]))
    total = sum(size for _, size in languages)
    shown = languages[:7]
    if len(languages) > 7:
        shown.append((f"Other ({len(languages)-7})", sum(size for _, size in languages[7:])))
    width, height, columns = (505, 320, 2) if mobile else (1010, 260, 3)
    rows = [text(26, 36, "Repository languages", 22, "#172033", 600)]
    c = data.get("repository_coverage", {})
    scope = f"{repository_count(data)} repositories · {len(languages)} language categories"
    rows.append(text(26, 61, scope, 11, "#64748b"))
    barx, bary, barw = 26, 83, width-52
    rows.append(f'<rect x="{barx}" y="{bary}" width="{barw}" height="8" rx="4" fill="#edf1f5"/>')
    rows.append(f'<defs><clipPath id="language-bar"><rect x="{barx}" y="{bary}" width="{barw}" height="8" rx="4"/></clipPath></defs><g clip-path="url(#language-bar)">')
    cursor = barx
    for name, size in shown:
        length = barw*size/total if total else 0
        color = LANG_COLORS.get(name, "#8897a9")
        rows.append(f'<rect x="{cursor:.4f}" y="{bary}" width="{length:.4f}" height="8" fill="{color}"/>')
        cursor += length
    rows.append('</g>')
    colwidth = (width-52)/columns
    for index, (name, size) in enumerate(shown):
        x, y = 26+(index%columns)*colwidth, 132+(index//columns)*43
        color = LANG_COLORS.get(name, "#8897a9")
        share = size/total if total else 0
        label = '<0.01%' if 0 < share < .0001 else f"{share*100:.2f}%"
        rows += [f'<g data-language="{html.escape(name)}" data-bytes="{size}">',
                 f'<circle cx="{x+4}" cy="{y-4}" r="4" fill="{color}"/>', text(x+17, y, name, 12, "#172033", 500),
                 text(x+colwidth-25, y+18 if mobile and len(name)>13 else y, label, 11, "#64748b", anchor="end"), '</g>']
    rows.append(text(26, height-15, "GitHub Linguist · bytes · notebooks and forks included", 10, "#64748b"))
    return svg("Repository language composition", data["repository_scope"] + "; GitHub language bytes; " + data["updated_at"], width, height, rows)


def activity_card(data):
    days = data["contribution_days"]
    first = dt.date.fromisoformat(days[0]["date"])
    origin = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    rows = [text(24, 34, "Contribution calendar", 22, "#67d8dc", 600),
            text(24, 55, f"{data['contribution_start']} — {data['contribution_end']} · GitHub profile-visible activity", 12, "#a7b6c7"),
            text(982, 34, f"{sum(d['count'] for d in days):,} contributions", 14, anchor="end")]
    peak = max(day["count"] for day in days)
    colors = ["#edf2ee", "#bfe5cb", "#76c995", "#36a66b", "#177b4a"]
    for day in days:
        date = dt.date.fromisoformat(day["date"])
        offset = (date - origin).days
        x, y = 56 + (offset // 7) * 17, 91 + (offset % 7) * 17
        level = 0 if day["count"] == 0 else min(4, 1 + int(3 * (day["count"] / peak) ** .5))
        rows.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="2" fill="{colors[level]}"><title>{date}: {day["count"]} contributions</title></rect>')
        if date.day == 1:
            rows.append(text(x, 80, date.strftime("%b"), 10, "#a7b6c7"))
    for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        rows.append(text(24, 101 + row * 17, label, 9, "#9aabbd"))
    rows.append(text(24, 233, "Updated " + data["updated_at"], 10, "#9aabbd"))
    rows.append(text(824, 233, "Less", 10, "#9aabbd"))
    for i, color in enumerate(colors):
        rows.append(f'<rect x="{855+i*17}" y="222" width="13" height="13" rx="2" fill="{color}"/>')
    rows.append(text(944, 233, "More", 10, "#9aabbd"))
    return svg("GitHub contribution calendar", "365 calendar days from GitHub's profile contribution calendar", 1010, 252, rows)


def star_card(data):
    repos = {repo["name"]: repo for repo in data["repositories"]}
    selected = [(label, color, repos[name]["stars"]) for name, label, color in STAR_REPOS if name in repos]
    ceiling = max(1, max((count for _, _, count in selected), default=0))
    rows = [text(24, 34, "Selected project stars", 22, "#67d8dc", 600),
            text(24, 55, "Current counts · selected public repositories", 12, "#a7b6c7")]
    for i, (label, color, count) in enumerate(selected):
        y = 88 + i * 32
        rows += [text(24, y, label, 13),
                 f'<rect x="220" y="{y-11}" width="700" height="13" rx="3" fill="#1c2938"/>',
                 f'<rect x="220" y="{y-11}" width="{700*count/ceiling:.2f}" height="13" rx="3" fill="{color}"/>',
                 text(978, y, count, 13, anchor="end")]
    rows.append(text(24, 266, "Updated " + data["updated_at"] + " · GitHub public repository data", 10, "#9aabbd"))
    return svg("Selected project stars", "Current star counts from the same public repository snapshot as the overview", 1010, 284, rows)


def write_snapshot(data):
    outputs = {"github-stats.svg": stats_card(data), "languages.svg": languages_card(data),
               "activity-graph.svg": activity_card(data), "project-stars.svg": star_card(data)}
    for name, content in outputs.items():
        if ET.fromstring(content).tag != "{http://www.w3.org/2000/svg}svg":
            raise ValueError(f"Invalid SVG: {name}")
    outputs["profile-data.json"] = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    target = ROOT / "stats"
    target.mkdir(exist_ok=True)
    for name, content in outputs.items():
        temp = target / (name + ".tmp")
        temp.write_bytes(content.encode("utf-8"))
        temp.replace(target / name)


def main():
    data = collect()
    write_snapshot(data)
    print(f"Refreshed {repository_count(data)} public and private repositories; "
          f"{sum(d['count'] for d in data['contribution_days'])} calendar contributions; {data['updated_at']}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Profile refresh failed: {exc}", file=sys.stderr)
        sys.exit(1)
