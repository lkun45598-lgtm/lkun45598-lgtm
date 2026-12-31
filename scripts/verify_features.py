"""Verify calendar semantics and generated asset integrity without network calls."""
import ast
import copy
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET
import refresh_features as features
import light_charts

root=Path(__file__).resolve().parents[1]
data=json.loads((root/'stats/profile-data.json').read_text(encoding='utf-8'))
days=data['contribution_days']
assert len(days)==365
assert all(dt.date.fromisoformat(b['date'])-dt.date.fromisoformat(a['date'])==dt.timedelta(days=1) for a,b in zip(days,days[1:]))
for values,expected in [([1,1,0],(2,2)),([1,0,0],(0,1)),([0,1,1],(2,2)),([1,1,0,1],(1,2)),([0,0],(0,0))]:
    assert features.streaks([{'count':n} for n in values])==expected
for script in (root/'scripts').glob('*.py'):
    ast.parse(script.read_text(encoding='utf-8'),feature_version=(3,10))
for p in list((root/'stats').glob('*.svg'))+list((root/'profile-3d-contrib').glob('*.svg')):
    ET.parse(p)
terrain=ET.parse(root/'profile-3d-contrib/profile-green-animate.svg')
labels=[e.text for e in terrain.iter() if e.tag.endswith('title')]
daily_labels={label for label in labels if re.fullmatch(r'\d{4}-\d{2}-\d{2}: \d+ contributions',label or '')}
assert daily_labels=={f"{row['date']}: {row['count']} contributions" for row in days}
history=json.loads((root/'stats/star-snapshots.json').read_text(encoding='utf-8'))
assert len(history)==len({row['updated_at'] for row in history})
assert history[-1]['stars']==sum(r['stars'] for r in data['repositories'])
assert history[-1]['updated_at']==data['updated_at']
assert 'TokenVane' not in history[0]['projects']
assert history[-1]['projects']=={r['name']:r['stars'] for r in data['repositories'] if r['name'] in {name for name,_,_ in features.base.STAR_REPOS}}
assert light_charts.history_records(data,root/'stats')==history, 'Snapshot rebuild must not add observations'
ns={'s':'http://www.w3.org/2000/svg'}
events=json.loads((root/'stats/star-events.json').read_text(encoding='utf-8'))
assert len(events['series'])==len(features.base.STAR_HISTORY_REPOS)
assert {row['repo'] for row in events['series']}=={name for name,_,_ in features.base.STAR_HISTORY_REPOS}
for series in events['series']:
    assert len(series['starred_at'])==series['stars']
    assert series['starred_at']==sorted(series['starred_at'])
    assert all(stamp>=series['created_at'] for stamp in series['starred_at'])
for filename in ['star-history.svg','star-history-mobile.svg']:
    chart=ET.parse(root/'stats'/filename)
    groups=chart.findall('.//s:g[@data-project]',ns)
    assert len(groups)==len(features.base.STAR_HISTORY_REPOS)
    assert sum(int(group.get('data-star-events')) for group in groups)==sum(series['stars'] for series in events['series'])
    assert all(group.find('*[@data-series]',ns) is not None for group in groups)
    for group in groups:
        series=next(row for row in events['series'] if row['repo']==group.get('data-project'))
        points=group.findall('s:circle',ns)
        assert int(points[-1].get('data-star-count'))==series['stars']
    labels={node.get('data-handtext') for node in chart.findall('.//s:g[@data-handtext]',ns)}
    assert {'Star History','GitHub Stars','Date'}<=labels
    glyphs = {'#'+path.get('id') for path in chart.findall('.//s:defs/s:path', ns)}
    assert glyphs and glyphs == {use.get('href') for use in chart.findall('.//s:use', ns)}
    assert not chart.findall('.//s:text',ns), 'Lettering is outlined for portable SVG rendering'
for filename in ['github-stats.svg','github-stats-mobile.svg']:
    overview=ET.parse(root/'stats'/filename)
    assert overview.find('s:g/s:rect',ns).get('fill')=='#08222e', filename
    metrics=overview.findall('.//s:g[@data-metric]',ns)
    assert len(metrics)==4
    values=[group.find('s:text',ns).text for group in metrics]
    assert values[0]==f"{features.base.repository_count(data):,}"
    assert values[1]==f"{features.base.repository_stars(data):,}"
    assert values[2]==f"{data['followers']:,}"
    assert values[3]==f"{sum(day['count'] for day in days):,}"
coverage=data['repository_coverage']
assert coverage['complete'] and coverage['total']==coverage['public']+coverage['private']
assert coverage['public']==coverage['expected_public']==len(data['repositories'])
assert coverage['private']==coverage['expected_private']
assert coverage['language_responses']==coverage['total']
assert all(not row['private'] for row in data['repositories'])
fixture=[{'name':'public-fixture','private':False,'fork':False,'stars':1,'languages':{'Python':10}},
         {'name':'PRIVATE_SENTINEL_NAME','url':'PRIVATE_SENTINEL_PATH','private':True,'fork':True,'stars':0,'languages':{'Python':20,'Jupyter Notebook':5}}]
aggregate=features.base.aggregate_repository_rows(fixture,{'public_repos':1,'owned_private_repos':1})
assert aggregate['languages']=={'Python':30,'Jupyter Notebook':5}
assert aggregate['repository_coverage']['forks']==1
assert 'PRIVATE_SENTINEL' not in json.dumps(aggregate)
try:
    features.base.aggregate_repository_rows(fixture[:1],{'public_repos':1,'owned_private_repos':1})
except ValueError:
    pass
else:
    raise AssertionError('An incomplete private inventory must not pass as full-account statistics')
for filename in ['languages.svg','languages-mobile.svg']:
    language_chart=ET.parse(root/'stats'/filename)
    categories=language_chart.findall('.//s:g[@data-language]',ns)
    assert sum(int(row.get('data-bytes')) for row in categories)==sum(data['languages'].values())
    assert any(row.get('data-language')=='Jupyter Notebook' for row in categories)
for filename in ['streak.svg','streak-mobile.svg']:
    chart=ET.parse(root/'stats'/filename)
    groups=chart.findall('.//s:g[@data-streak]',ns)
    assert [int(g.find('s:text',ns).text) for g in groups]==list(features.streaks(days))
for filename in ['languages.svg','activity-graph.svg','project-stars.svg','trophy.svg','streak.svg','star-history.svg','repo-activity.svg']:
    chart=ET.parse(root/'stats'/filename)
    assert chart.find('s:g/s:rect',ns).get('fill')=='#ffffff', filename
assert terrain.find('s:g/s:rect',ns).get('fill')=='#ffffff'
def luminance(color):
    channels=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    linear=[v/12.92 if v<=.03928 else ((v+.055)/1.055)**2.4 for v in channels]
    return sum(a*b for a,b in zip(linear,[.2126,.7152,.0722]))
colors=set()
for badge in (root/'assets/badges').glob('*.svg'):
    chart=ET.parse(badge)
    bg=chart.find('s:rect',ns).get('fill')
    fg=chart.find('s:text',ns).get('fill')
    light,dark=sorted([luminance(bg),luminance(fg)],reverse=True)
    assert (light+.05)/(dark+.05)>=4.5, badge.name
    colors.add(bg)
assert len(colors)>=20
scope=json.loads((root/'project-scope.json').read_text(encoding='utf-8'))
assert len(scope)==5 and scope[0]['repo'] is None
image=root/'stats/activity-graph.svg';before=hashlib.sha256(image.read_bytes()).hexdigest()
bad=copy.deepcopy(data);bad['contribution_days']=bad['contribution_days'][:-1]
try:
    features.refresh(bad)
except ValueError:
    pass
else:
    raise AssertionError('Incomplete calendar should be rejected')
assert hashlib.sha256(image.read_bytes()).hexdigest()==before
readme=(root/'README.md').read_text(encoding='utf-8')
assert 'flagcounter.com/count2/abc' not in readme
assert 'repo-activity.svg' in readme and 'profile-green-animate.svg' in readme and 'star-history.svg' in readme
assert 'star-history-mobile.svg' in readme
assert 'github-stats-mobile.svg' in readme
assert 'trophy.svg' not in readme, 'Repeated metrics are consolidated into the overview'
assert './stats/activity-graph.svg' not in readme
assert './stats/streak.svg' not in readme and './stats/streak-mobile.svg' not in readme
assert readme.count('class="contribution-summary"')==1
assert 'github-contribution-grid-snake.svg' in readme
assert 'assets/snake-static.svg' in readme
current,longest=features.streaks(days)
assert [features.day_count(n) for n in (0, 1, 2)] == ['0 days', '1 day', '2 days']
assert f'Current streak <b>{features.day_count(current)}</b>' in readme
assert f'Longest <b>{features.day_count(longest)}</b>' in readme
visible = readme.split('<details>', 1)[0]
assert 'github-contribution-grid-snake.svg' in visible and 'stats/star-history.svg' in visible
for phrase in ['not future forecasting','no invented ranks','is shown without a repository link','No unpublished research figures','These media are separate']:
    assert phrase not in readme
for image in re.findall(r'\./(assets/[^"\s]+)', readme):
    assert (root/image).is_file(), image
print(json.dumps({'calendar_days':365,'streak_cases':5,'svg_integrity':'valid','history_observations':len(history),'python_310_syntax':'valid','invalid_calendar_preserves_assets':True,'repository_coverage':coverage,'private_fixture_redaction':True}))
