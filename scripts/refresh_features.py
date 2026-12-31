"""Build the complete profile feature set from validated public GitHub data."""
from __future__ import annotations
import argparse
import datetime as dt
import html
import json
import re
from pathlib import Path
import update_profile as base
import light_charts

ROOT = Path(__file__).resolve().parents[1]
STATS = ROOT / "stats"


def day_count(count):
    return f"{count} day" if count == 1 else f"{count} days"


def streak_ranges(days):
    """Today can still be empty. Prefer the latest run when lengths tie."""
    start = 0
    current = best = range(0)
    for index, day in enumerate(days):
        if day["count"]:
            current = range(start, index + 1)
            if len(current) >= len(best):
                best = current
        else:
            start = index + 1
    return (current if current.stop >= len(days) - 1 else range(0)), best


def streaks(days):
    return tuple(map(len, streak_ranges(days)))


def trophy(data):
    active = sum(bool(d["count"]) for d in data["contribution_days"])
    values = [(base.repository_count(data), "Repositories"),
              (base.repository_stars(data), "Stars"),
              (data["followers"], "Followers"), (active, "Active days / 365"),
              (len(data["languages"]), "Languages")]
    rows = [base.text(26, 34, "GitHub milestones", 20, "#172033", 600)]
    for i, (value, label) in enumerate(values):
        x = 26 + i * 195
        rows.append(f'<rect x="{x}" y="57" width="178" height="137" rx="17" fill="#f5f8fd"/>')
        rows.append(f'<path d="M{x+72} 75h34v14c0 11-7 19-17 19s-17-8-17-19zm-9 2h9v14c-6 0-9-5-9-14m43 0h9c0 9-3 14-9 14m-17 17v11m-11 0h22" fill="none" stroke="#4971be" stroke-width="2.4"/>')
        rows += [base.text(x+89, 150, value, 30, "#172033", 600, "middle"),
                 base.text(x+89, 176, label, 12, "#52627a", anchor="middle")]
    rows.append(base.text(26, 220, "All owned repositories · calendar activity · " + data["updated_at"], 11, "#64748b"))
    return base.svg("GitHub milestones", "Real activity metrics; no invented ranks or platform awards", 1010, 240, rows)


def streak_card(data, mobile=False):
    days = data["contribution_days"]
    current, longest = streak_ranges(days)
    width, height = (505, 460) if mobile else (1010, 277)
    rows = [base.text(26, 36, "Contribution streak", 22, "#172033", 600)]
    for index, (run, label) in enumerate([(current, "Current streak"), (longest, "Longest / 365 days")]):
        value = len(run)
        span = " — ".join(dt.date.fromisoformat(days[i]["date"]).strftime("%b %d") for i in (run[0], run[-1])) if run else "—"
        x = 26+index*(247 if mobile else 255)
        rows += [f'<g data-streak="{index}">', base.text(x, 114, value, 49, "#2f61ce" if index==0 else "#172033", 600),
                 base.text(x+62, 112, "days", 14, "#52627a"), base.text(x, 143, label, 13, "#52627a"),
                 base.text(x, 169, span, 11, "#64748b"), '</g>']
    gx, gy = (76, 259) if mobile else (604, 83)
    if mobile:
        rows.append('<path d="M26 198H479" stroke="#e4eaf2"/>')
        rows.append(base.text(26, 230, "Recent 12 weeks", 13, "#52627a"))
    else:
        rows.append('<path d="M550 73V220" stroke="#e4eaf2"/>')
        rows.append(base.text(gx, 58, "Recent 12 weeks", 13, "#52627a"))
    end = dt.date.fromisoformat(days[-1]["date"])
    origin = end-dt.timedelta(days=(end.weekday()+1)%7+77)
    peak = max((row["count"] for row in days if row["date"]>=str(origin)),default=0)
    colors = ["#edf1f4", "#c7e4d4", "#8bc5a5", "#4b9d72", "#24784b"]
    for i, day in enumerate(days):
        date = dt.date.fromisoformat(day["date"])
        if date < origin:
            continue
        week, weekday = divmod((date-origin).days,7)
        x, y = gx+week*29, gy+weekday*20
        level = 0 if not day["count"] else min(4,1+int(3*(day["count"]/max(1,peak))**.5))
        fill = '#3b6ddd' if i in current else colors[level]
        rows.append(f'<rect x="{x}" y="{y}" width="15" height="15" rx="3" fill="{fill}"><title>{day["date"]}: {day["count"]} contributions</title></rect>')
    for row,label in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
        rows.append(base.text(gx-14,gy+row*20+11,label,9,'#64748b',anchor='end'))
    legend_y = 423 if mobile else 252
    legend_x = 76 if mobile else 604
    rows += [f'<circle cx="{legend_x+4}" cy="{legend_y-4}" r="4" fill="#3b6ddd"/>',base.text(legend_x+16,legend_y,'Current run',10,'#64748b'),
             f'<circle cx="{legend_x+133}" cy="{legend_y-4}" r="4" fill="#4b9d72"/>',base.text(legend_x+145,legend_y,'Earlier activity',10,'#64748b')]
    if not mobile:
        rows.append(base.text(26,252,f"{sum(d['count']>0 for d in days)} active days in the displayed year",11,'#64748b'))
    return base.svg("Contribution streak", "Current and longest consecutive active-day runs within the 365-day GitHub profile calendar; "+data["updated_at"], width, height, rows)


def local_badge(label, value, filename, color="#235dde"):
    left, right = max(60,len(label)*7+20), max(40,len(value)*7+20)
    w = left + right
    content = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="28" role="img" aria-label="{html.escape(label+": "+value)}"><rect width="{w}" height="28" rx="6" fill="{color}"/><path d="M6 0h{left-6}v28H6a6 6 0 0 1-6-6V6a6 6 0 0 1 6-6" fill="#1f2838"/><g fill="white" font-family="Arial,sans-serif" font-size="12" text-anchor="middle"><text x="{left/2}" y="18">{html.escape(label)}</text><text x="{left+right/2}" y="18">{html.escape(value)}</text></g></svg>'
    return filename, content


def repository_activity(data):
    scope=json.loads((ROOT/'project-scope.json').read_text(encoding='utf-8'))
    labels={p['repo']:p['title'] for p in scope if p['repo']}
    repos=sorted([r for r in data['repositories'] if r['name'] in labels],key=lambda r:r.get('pushed_at',''),reverse=True)
    rows=[base.text(28,36,'Recent public updates',22,'#172033',600),base.text(28,60,'The four linked public projects · last push timestamp, UTC',12,'#52627a')]
    for i,repo in enumerate(repos):
        y=100+i*54
        language=max(repo['languages'],key=repo['languages'].get) if repo['languages'] else 'Code'
        updated=repo.get('pushed_at','')[:10] or 'Not available'
        rows.extend([base.text(30,y,labels[repo['name']],17,'#172033',600),base.text(515,y,language,13,'#52627a'),base.text(710,y,str(repo['stars'])+' stars',13,'#52627a'),base.text(958,y,updated,13,'#52627a',anchor='end'),f'<path d="M28 {y+20}H982" stroke="#e4eaf2"/>'])
    rows.append(base.text(28,332,'Public repository metadata · '+data['updated_at'],11,'#64748b'))
    return base.svg('Recent public project updates','Last push dates for the linked public repositories',1010,355,rows)


def typing(animated=True):
    lines = ["Scientific AI agents and evaluation.", "Diffusion models and data assimilation.", "Scientific computing and developer tools."]
    style = '<style>.line{opacity:0;animation:line 12s infinite}.line:nth-child(2){animation-delay:4s}.line:nth-child(3){animation-delay:8s}.clip{animation:type 4s steps(40,end) infinite}@keyframes type{0%{width:0}45%,80%{width:600px}100%{width:0}}@keyframes line{0%,31%{opacity:1}34%,100%{opacity:0}}@media(prefers-reduced-motion:reduce){.clip{animation:none;width:600px}.line{animation:none}.line:first-child{opacity:1}}</style>' if animated else ''
    texts=[]
    for i,line in enumerate(lines if animated else lines[:1]):
        opacity=' opacity="0"' if i else ''
        texts.append(f'<text class="line" x="215" y="39" fill="#6e9dff" font-family="Consolas,monospace" font-size="23"{opacity}>{html.escape(line)}</text>')
    clip='<defs><clipPath id="typeclip"><rect class="clip" x="210" y="9" width="600" height="42"/></clipPath></defs>' if animated else ''
    group='<g clip-path="url(#typeclip)">' if animated else '<g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1010" height="62" viewBox="0 0 1010 62" role="img" aria-label="Scientific agents, diffusion and developer tools">{style}{clip}{group}{"".join(texts)}</g></svg>'


def validate_calendar(data):
    days=data['contribution_days']
    if len(days)!=365 or any(type(row['count']) is not int or row['count']<0 for row in days):
        raise ValueError('Expected a complete nonnegative 365-day calendar')
    if days[0]['date']!=data['contribution_start'] or days[-1]['date']!=data['contribution_end']:
        raise ValueError('Contribution date range does not match the calendar')
    for left,right in zip(days,days[1:]):
        if dt.date.fromisoformat(right['date'])-dt.date.fromisoformat(left['date'])!=dt.timedelta(days=1):
            raise ValueError('Contribution dates must be consecutive')


def refresh(data, star_events=None):
    if data['login'].lower()!=base.USERNAME.lower():
        raise ValueError('Snapshot account does not match the profile')
    validate_calendar(data)
    days = data['contribution_days']
    repos = data['repositories']
    coverage = data['repository_coverage']
    if (not coverage['complete'] or len(repos) != coverage['expected_public']
            or len({r['name'].casefold() for r in repos}) != len(repos)
            or any(repo.get('private') is not False for repo in repos)):
        raise ValueError('The snapshot must contain unique public repositories only')
    records = light_charts.history_records(data, STATS)
    if star_events is None:
        star_events = json.loads((STATS/"star-events.json").read_text(encoding="utf-8"))
    chart = light_charts.star_history(star_events)
    chart_mobile = light_charts.star_history(star_events, mobile=True)
    outputs = {
        "stats/github-stats.svg":base.stats_card(data), "stats/github-stats-mobile.svg":base.stats_card(data, mobile=True), "stats/languages.svg":base.languages_card(data), "stats/languages-mobile.svg":base.languages_card(data,mobile=True),
        "stats/activity-graph.svg":base.activity_card(data), "stats/project-stars.svg":base.star_card(data),
        "stats/trophy.svg":trophy(data), "stats/streak.svg":streak_card(data), "stats/streak-mobile.svg":streak_card(data,mobile=True),
        "stats/star-history.svg":chart, "stats/star-history-mobile.svg":chart_mobile,
        "profile-3d-contrib/profile-green-animate.svg":light_charts.calendar_3d(data),
        "stats/typing.svg":typing(), "stats/typing-static.svg":typing(False),
        "stats/repo-activity.svg":repository_activity(data),
    }
    for filename,label,value in [('badge-status.svg','Focus','Scientific ML'),('badge-stars.svg','Stars',str(base.repository_stars(data))),('badge-followers.svg','Followers',str(data['followers']))]:
        name,content=local_badge(label,value,filename);outputs['stats/'+name]=content
    outputs['stats/profile-data.json']=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    outputs['stats/star-events.json']=json.dumps(star_events,ensure_ascii=False,indent=2)+'\n'
    outputs['stats/star-snapshots.json']=json.dumps(records,ensure_ascii=False,indent=2)+'\n'
    readme = ROOT/"README.md"
    if readme.exists():
        current, longest = streaks(days)
        active = sum(row["count"] > 0 for row in days)
        active_label = "active day" if active == 1 else "active days"
        summary = (f'<p align="center" class="contribution-summary">Current streak <b>{day_count(current)}</b>'
                   f' &nbsp; / &nbsp; Longest <b>{day_count(longest)}</b>'
                   f' &nbsp; / &nbsp; <b>{active} {active_label}</b></p>')
        updated, count = re.subn(r'<p align="center" class="contribution-summary">[\s\S]*?</p>', summary, readme.read_text(encoding="utf-8"))
        if count != 1:
            raise ValueError("Expected one contribution summary in README")
        outputs["README.md"] = updated
    base.write_files(ROOT, outputs)
    print(json.dumps({'updated_at':data['updated_at'],'svg_assets':sum(name.endswith('.svg') for name in outputs),'history_snapshots':len(records),'calendar_days':len(data['contribution_days'])}))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--from-snapshot', action='store_true')
    parser.add_argument('--calendar-only', action='store_true')
    parser.add_argument('--git-credentials', action='store_true')
    args = parser.parse_args()
    if args.git_credentials and not args.from_snapshot:
        base.TOKEN=base.git_credential_token()
    if args.from_snapshot:
        data = json.loads((STATS/'profile-data.json').read_text(encoding='utf-8'))
    elif args.calendar_only:
        end=dt.datetime.now(dt.timezone.utc).date();start=end-dt.timedelta(days=364)
        days,source=base.contributions(start,end)
        data={'contribution_days':days,'contribution_start':str(start),'contribution_end':str(end),'updated_at':dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}
    else:
        data = base.collect()
    if args.calendar_only:
        validate_calendar(data)
        if args.from_snapshot and data['login'].lower() != base.USERNAME.lower():
            raise ValueError('Snapshot account does not match the profile')
        base.write_files(ROOT, {'profile-3d-contrib/profile-green-animate.svg': light_charts.calendar_3d(data)})
    else:
        refresh(data, None if args.from_snapshot else base.collect_star_events())
