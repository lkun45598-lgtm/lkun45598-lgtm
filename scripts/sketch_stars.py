"""Reference-led hand-drawn star chart with portable outlined lettering."""
from __future__ import annotations
import datetime as dt
from functools import partial
import html
import json
import math
from pathlib import Path
import update_profile as base

FONT = json.loads((Path(__file__).resolve().parents[1]/"assets/fonts/handdrawn-glyphs.json").read_text(encoding="utf-8"))
PALETTE = {repo: color for repo, _, color in base.STAR_HISTORY_REPOS}


def text_width(label, size):
    return sum(FONT["glyphs"][char]["advance"] for char in label)*size/FONT["unitsPerEm"]


def lettering(glyphs, x, y, label, size=16, anchor="start", bold=False):
    width = text_width(label, size)
    x -= width if anchor=="end" else width/2 if anchor=="middle" else 0
    scale = size/FONT["unitsPerEm"]
    paths=[]
    cursor=0
    for char in label:
        glyph=FONT["glyphs"][char]
        if glyph["path"]:
            glyphs[ord(char)] = glyph["path"]
            paths.append(f'<use href="#glyph-{ord(char)}" x="{cursor}"/>')
        cursor+=glyph["advance"]
    stroke=f' stroke="#111111" stroke-width="{.35/scale:.3f}"' if bold else ''
    return f'<g data-handtext="{html.escape(label,quote=True)}" aria-label="{html.escape(label,quote=True)}" transform="translate({x:.3f} {y:.3f}) scale({scale:.6f})" fill="#111111"{stroke}>{"".join(paths)}</g>'


def sketch_line(points, width=1.8, seed=0):
    # Only axes and legend borders receive pencil-like contour variation.
    result=[]
    for a,b in zip(points,points[1:]):
        distance=math.dist(a,b)
        count=max(2,int(distance/18))
        for i in range(count):
            t=i/count
            dx,dy=b[0]-a[0],b[1]-a[1]
            jitter=.52*math.sin((len(result)+seed)*2.19)
            result.append((a[0]+dx*t+(jitter if abs(dy)>abs(dx) else 0),a[1]+dy*t+(jitter if abs(dx)>=abs(dy) else 0)))
    result.append(points[-1])
    path='M'+' L'.join(f'{x:.2f} {y:.2f}' for x,y in result)
    return f'<path d="{path}" fill="none" stroke="#111111" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def star_history(events, mobile=False):
    repos = [series['repo'] for series in events['series']]
    if len(repos) != len(PALETTE) or set(repos) != PALETTE.keys():
        raise ValueError("Missing or duplicate Star History series")
    parse=lambda stamp:dt.datetime.fromisoformat(stamp.replace('Z','+00:00'))
    end=parse(events['captured_at'])
    start=min(parse(series['created_at']) for series in events['series']).replace(hour=0,minute=0,second=0,microsecond=0)
    duration=(end-start).total_seconds()
    if duration <= 0:
        raise ValueError("Star history needs a positive time interval")
    width,height=(505,465) if mobile else (1010,610)
    left,right,top,bottom=(61,484,69,400) if mobile else (96,973,77,544)
    ceiling=max(5,math.ceil(max(series['stars'] for series in events['series'])/5)*5)
    xpos=lambda stamp:left+(right-left)*(stamp-start).total_seconds()/duration
    ypos=lambda value:bottom-(bottom-top)*value/ceiling
    glyphs = {}
    write = partial(lettering, glyphs)
    rows=[write(width/2+10,36,'Star History',24 if mobile else 25,'middle',True)]
    starx=width/2-text_width('Star History',24 if mobile else 25)/2-21
    points=[]
    for i in range(10):
        angle=-math.pi/2+i*math.pi/5
        radius=9 if i%2==0 else 4.2
        points.append((starx+math.cos(angle)*radius,26+math.sin(angle)*radius))
    coords=' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    rows.append(f'<polygon points="{coords}" fill="#f6d34a" stroke="#111111" stroke-width="1"/>')
    rows += [sketch_line([(left,top),(left,bottom),(right,bottom)],2,7),
             write((left+right)/2,height-10,'Date',17 if mobile else 19,'middle'),
             f'<g transform="translate({19 if mobile else 43} {(top+bottom)/2}) rotate(-90)">{write(0,0,"GitHub Stars",17 if mobile else 19,"middle")}</g>']
    for value in [0,ceiling/4,ceiling/2,ceiling*.75,ceiling]:
        py=ypos(value)
        rows += [sketch_line([(left-3,py),(left+1,py)],1.3,int(value)+2),write(left-11,py+5,f'{value:g}',14 if mobile else 16,'end')]
    duration_days=(end-start).days
    if duration_days>=120:
        ticks=[]
        for year in range(start.year,end.year+1):
            for month in [1,4,7,10]:
                stamp=dt.datetime(year,month,1,tzinfo=dt.timezone.utc)
                if start<stamp<end:
                    ticks.append(stamp)
        if len(ticks)>4:
            ticks=ticks[::math.ceil(len(ticks)/4)]
    else:
        ticks=[start,start+(end-start)/2,end]
    for index,stamp in enumerate(ticks):
        px=xpos(stamp)
        label=stamp.strftime('%b') if duration_days>=120 else stamp.strftime('%b %d')
        rows += [sketch_line([(px,bottom-1),(px,bottom+4)],1.2,index),write(px,bottom+25,label,14 if mobile else 17,'middle')]
    ordered=sorted(events['series'],key=lambda row:-row['stars'])
    for series in ordered:
        color=PALETTE[series['repo']]
        dates=[parse(stamp) for stamp in series['starred_at']]
        created=parse(series['created_at'])
        if created > end or dates!=sorted(dates) or len(dates)!=series['stars'] or any(stamp<created or stamp>end for stamp in dates):
            raise ValueError('Invalid stargazer timestamps')
        samples=[(created,0,False)]
        samples.extend((stamp,i,True) for i,stamp in enumerate(dates,1))
        samples.append((end,len(dates),False))
        rows.append(f'<g data-project="{series["repo"]}" data-star-events="{len(dates)}">')
        coords=' '.join(f'{xpos(stamp):.3f},{ypos(value):.3f}' for stamp,value,_ in samples)
        rows.append(f'<polyline data-series="true" points="{coords}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
        for stamp,value,actual in samples:
            radius=3.4
            rows.append(f'<circle cx="{xpos(stamp):.3f}" cy="{ypos(value):.3f}" r="{radius}" fill="{color}" data-star-count="{value}" data-event="{str(actual).lower()}"><title>{html.escape(series["title"])}: {value} stars at {stamp.isoformat()}</title></circle>')
        rows.append('</g>')
    # The white legend sits on top of the empty upper-left plot area, as in the reference.
    legend_labels=[row['title'] if mobile else f"{base.USERNAME}/{row['repo']}" for row in ordered]
    legend_size=14 if mobile else 15
    lx,ly=left+9,top+7
    lw=min(right-lx-12,max(text_width(label,legend_size) for label in legend_labels)+31)
    lineheight=22 if mobile else 23
    lh=lineheight*len(ordered)+13
    rows.append(f'<rect x="{lx}" y="{ly}" width="{lw:.3f}" height="{lh}" rx="4" fill="#ffffff"/>')
    rows.append(sketch_line([(lx+3,ly),(lx+lw,ly),(lx+lw,ly+lh),(lx,ly+lh),(lx,ly+3),(lx+3,ly)],1.55,31))
    for index,(label,series) in enumerate(zip(legend_labels,ordered)):
        cy=ly+19+index*lineheight
        rows += [f'<rect x="{lx+8}" y="{cy-8}" width="7" height="7" rx="1" fill="{PALETTE[series["repo"]]}"/>',write(lx+21,cy,label,legend_size)]
    # Reuse outlines in the same SVG so repeated labels need no font download.
    outlines = ''.join(f'<path id="glyph-{key}" d="{path}"/>' for key, path in glyphs.items())
    rows.insert(0, f'<defs>{outlines}</defs>')
    return base.svg('Star History','Hand-drawn style; current stargazers accumulated by starred_at timestamps; '+events['captured_at'],width,height,rows)
