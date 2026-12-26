"""Reads the outlets' public news feeds. Refreshes headlines about every 30 minutes, and
flags possible major war news for a second check by Claude. It never turns the bar red itself."""
import json, re, sys, html, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

UA = 'JS13 news reader (+https://github.com/aarxxyt-ctrl/js13)'
FEEDS = {
 'MS NOW': ('left', 'ms.now', ['https://www.ms.now/feed']),
 'HuffPost': ('left', 'huffpost.com', ['https://chaski.huffpost.com/us/auto/vertical/world-news', 'https://chaski.huffpost.com/us/auto/vertical/politics']),
 'NBC News': ('left', 'nbcnews.com', ['https://feeds.nbcnews.com/nbcnews/public/world', 'https://feeds.nbcnews.com/nbcnews/public/politics']),
 'CBS News': ('left', 'cbsnews.com', ['https://www.cbsnews.com/latest/rss/world', 'https://www.cbsnews.com/latest/rss/politics']),
 'The Hill': ('center', 'thehill.com', ['https://thehill.com/policy/international/feed/', 'https://thehill.com/homenews/feed/']),
 'UPI': ('center', 'upi.com', ['https://rss.upi.com/news/world_news.rss', 'https://rss.upi.com/news/top_news.rss']),
 'NewsNation': ('center', 'newsnationnow.com', ['https://www.newsnationnow.com/world/feed/', 'https://www.newsnationnow.com/feed/']),
 'Euronews': ('center', 'euronews.com', ['https://www.euronews.com/rss?level=theme&name=news']),
 'Fox News': ('right', 'foxnews.com', ['https://moxie.foxnews.com/google-publisher/world.xml', 'https://moxie.foxnews.com/google-publisher/politics.xml']),
 'Daily Wire': ('right', 'dailywire.com', ['https://www.dailywire.com/feeds/rss.xml']),
 'Newsmax': ('right', 'newsmax.com', ['https://www.newsmax.com/rss/GlobalTalk/4/', 'https://www.newsmax.com/rss/Politics/1/']),
 'Daily Caller': ('right', 'dailycaller.com', ['https://dailycaller.com/feed/']),
}
PLACE = {'Iran': r'iran\w*|tehran', 'Cuba': r'cuba\w*|havana', 'Taiwan': r'taiwan\w*|taipei', 'Ukraine': r'ukrain\w*|kyiv',
 'Russia': r'russia\w*|moscow|kremlin', 'China': r'chin(?:a|ese)|beijing', 'NATO': r'nato|poland|polish|estonia\w*|latvia\w*|lithuania\w*|finland|baltic',
 'Korea': r'(?:north|south) korea\w*|pyongyang|seoul', 'India and Pakistan': r'india\w*|pakistan\w*', 'Israel': r'israel\w*', 'Venezuela': r'venezuela\w*|caracas',
 'Saudi Arabia': r'saudi\w*|riyadh', 'Turkey': r'turk(?:ey|ish)|ankara', 'United States': r'pentagon|u\.?s\.? (?:forces|troops|base)'}
GEO = re.compile(r'\b(?:' + '|'.join(PLACE.values()) + r'|war|wars|truce|cease-?fire|military|troops|missiles?|drones?|strikes?|airstrikes?|sanctions?|tariffs?|nuclear|gaza\w*|hamas|hezbollah|houthis?|yemen\w*|leban\w*|syria\w*|sudan\w*|venezuel\w*|greenland|panama\w*|hormuz|tankers?|navy|army|hegseth|putin|zelensk\w*|xi|netanyahu|u\.?n\.?|european union|e\.?u\.?|foreign|embassy|ambassador|diplomat\w*|treaty|summit|invasion|coup|rebels?|terror\w*|border)\b', re.I)
EVENT = re.compile(r"\b(invades?|invaded|invading|invasion (?:begins|began|starts|started|under ?way|launched)|(?:launch\w*|begin\w*|start\w*) (?:an? |its |the )?(?:\w+ )?invasion"
 r"|declares? war|declared war|war (?:begins|breaks out|erupts)|state of war|world war (?:3|iii|three) (?:begins|starts)"
 r"|troops (?:land|storm|cross|pour|enter)\w*|(?:massive|major|widespread|sweeping|large-scale|nationwide|waves? of|hundreds of) (?:\w+ ){0,2}(?:air ?)?(?:strikes?|attacks?|missiles?|bombing)"
 r"|nuclear (?:strike|attack|detonation|explosion|bomb dropped))\b", re.I)
SOFT = re.compile(r"\?|\b(could|would|may|might|if|should|threat\w*|warn\w*|fear\w*|vow\w*|weigh\w*|plan\w*|consider\w*|urge\w*|prepar\w*|risk\w*|avoid\w*|prevent\w*|rule\w* out|oppos\w*|den(?:y|ies|ied)|resolution|vote\w*|poll|drill\w*|exercise\w*|simulat\w*|anniversary|years? ago|histor\w*|movie|film|game|book|opinion|mock\w*|joke\w*|cyber ?attacks?|heart|shark)\b", re.I)

def norm(d):
    if not d: return None
    try: t = parsedate_to_datetime(d.strip())
    except Exception:
        try: t = datetime.fromisoformat(d.strip().replace('Z', '+00:00'))
        except Exception: return None
    return (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)

def parse(raw, domain, now, days=3):
    out = []
    if b'<!ENTITY' in raw[:5000]: return out
    for it in ET.fromstring(raw).iter():
        if it.tag.split('}')[-1] not in ('item', 'entry'): continue
        f = {}
        for c in it:
            k = c.tag.split('}')[-1]
            f.setdefault(k, (c.text or '').strip() or c.get('href', ''))
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', f.get('title', '')))).strip()
        u = f.get('link', '').split('?')[0].replace('http://', 'https://', 1)
        d = norm(f.get('pubDate') or f.get('published') or f.get('date') or f.get('updated'))
        host = re.match(r'https://([^/:@]+)/', u)
        if not (t and d and host and (host[1] == domain or host[1].endswith('.' + domain))): continue
        if now - d > timedelta(days=days) or d - now > timedelta(hours=1) or len(t) > 220: continue
        x = dict(t=t, u=u, at=d.isoformat(timespec='seconds'))
        if re.search(r'/opinions?/|^opinion\b', u + ' ' + t, re.I) or re.match(r'opinion\b', t, re.I): x['k'] = 'Opinion'
        x['r'] = len(out); out.append(x)
    return sorted(out, key=lambda x: x['at'], reverse=True)

def read(n):
    side, dom, urls = FEEDS[n]; lists, err = [], []
    for u in urls:
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=15)
            lists.append(parse(r.read(4_000_000), dom, datetime.now(timezone.utc)))
        except Exception as e: err.append(f'{type(e).__name__} {str(e)[:60]}')
    seen, mix = set(), []
    for i in range(40):
        for l in lists:
            if i < len(l) and l[i]['u'] not in seen: seen.add(l[i]['u']); mix.append(l[i])
    return n, mix, err

def spot(heads, now):
    """heads: {outlet: [items]}. Needs 3 outlets from 2 sides, on one place, inside 4 hours."""
    best = None
    for place, rx in PLACE.items():
        hit = {}
        for n, items in heads.items():
            for x in items:
                if x.get('k') or now - datetime.fromisoformat(x['at']) > timedelta(hours=4): continue
                if EVENT.search(x['t']) and not SOFT.search(x['t']) and re.search(rf'\b(?:{rx})\b', x['t'], re.I):
                    hit.setdefault(n, x)
        if len(hit) >= 3 and len({FEEDS[n][0] for n in hit}) >= 2 and (not best or len(hit) > len(best[1])): best = (place, hit)
    return best and dict(place=best[0], items=[dict(n=n, t=x['t'], u=x['u']) for n, x in best[1].items()][:6])

def main(old, new):
    now = datetime.now(timezone.utc)
    try: o = json.load(open(old))
    except Exception: o = {}
    with ThreadPoolExecutor(6) as p: res = list(p.map(read, FEEDS))
    heads = {n: m for n, m, _ in res}
    for n, m, e in res: print(f'{n}: {len(m)} headlines', '; '.join(e))
    c = spot(heads, now)
    if c: c['since'] = (o.get('check') or {}).get('since') or now.isoformat(timespec='seconds')
    print('Possible major event:', c)
    stale = not o.get('at') or now - datetime.fromisoformat(o['at']) > timedelta(minutes=25)
    if not stale and bool(c) == bool(o.get('check')) and (not c or c['place'] == o['check']['place']): return
    if not any(heads.values()): return
    def pick(m):
        m = [x for x in m if not re.match(r'on this day|watch:|photos?:|quiz', x['t'], re.I)]
        m.sort(key=lambda x: x['at'], reverse=True)
        new = lambda x: now - datetime.fromisoformat(x['at']) < timedelta(hours=36)
        return sorted(m, key=lambda x: (not (GEO.search(x['t']) and new(x) and not x.get('k')), not GEO.search(x['t']), bool(x.get('k'))))[:3]
    src = {n: [dict(t=x['t'], u=x['u'], d=x['at'], **({'k': x['k']} if 'k' in x else {})) for x in pick(m)] for n, m in heads.items() if m}
    more = {n: [dict(t=x['t'], u=x['u'], d=x['at']) for x in sorted(m, key=lambda x: x['at'], reverse=True)[:12]] for n, m in heads.items()}
    json.dump(dict(at=now.isoformat(timespec='seconds'), sources=src, check=c, more=more), open(new, 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__': main(*sys.argv[1:3])

