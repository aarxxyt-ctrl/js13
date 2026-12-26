"""Build a conservative, headline-based JSSource edition from the live feed."""
import argparse
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

SIDES = ('left', 'center', 'right')
STOP = set('about after again against also amid and are says said says the this that with from for into over under than have has his her their they will would could should may new news report reports says its was were not but how why what who when where amid more out off all his she him you your now just first last says us world today after before amid live updates update people year years day days one two three says told'.split())
ALIASES = {'US': ['United States', 'U.S.', 'America', 'American'], 'GB': ['UK', 'Britain', 'British', 'London'], 'RU': ['Russia', 'Russian', 'Moscow'], 'UA': ['Ukraine', 'Ukrainian', 'Kyiv'], 'CN': ['China', 'Chinese', 'Beijing'], 'IR': ['Iran', 'Iranian', 'Tehran'], 'IL': ['Israel', 'Israeli'], 'PS': ['Gaza', 'Palestinian', 'Palestine'], 'KP': ['North Korea', 'Pyongyang'], 'KR': ['South Korea', 'Seoul']}
TOPICS = [
    r'warship|warships|navy|naval|carrier|carriers|tanker|tankers',
    r'ceasefire|truce|armistice|cease-fire',
    r'strikes|strike|attacks|attack|bombing|missiles|missile|drones|drone',
    r'invasion|invade|invading|intervention',
    r'tariffs|tariff|trade|exports|imports|sanctions',
    r'election|elections|vote|voting|ballot|ballots',
    r'budget|spending|funding',
    r'earthquake|earthquakes|flood|floods|storm|hurricane']
TOPIC_RX = [re.compile(r'\b(?:' + t + r')\b', re.I) for t in TOPICS]

def read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return default

def save(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

def words(s):
    return {w.lower() for w in re.findall(r"[A-Za-z]{3,}", s) if w.lower() not in STOP}

def date(s):
    try:
        d = datetime.fromisoformat(s.replace('Z', '+00:00'))
        return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d
    except (TypeError, ValueError, AttributeError):
        return None

def locations(countries):
    out = []
    for code, row in countries.items():
        if len(row) < 6 or not isinstance(row[5], list) or len(row[5]) != 2:
            continue
        names = [row[2]] + ALIASES.get(code, [])
        # Avoid short or ambiguous country names when matching headlines.
        names = [n for n in names if len(n) >= 4 or n in ('U.S.', 'UK')]
        if names:
            rx = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(n) for n in names) + r')(?!\w)', re.I)
            out.append((code, row[2], row[3], [row[5][1], row[5][0]], rx))
    return out

def build(old, live, countries, translations, now):
    at = date(live.get('at'))
    if not at or not timedelta(hours=-1) <= now - at <= timedelta(hours=3):
        raise ValueError('Live feed is missing or more than three hours old')
    side = {s['n']: s['s'] for s in old['sources']}
    locs = locations(countries)
    items = []
    for n, rows in live.get('more', {}).items():
        if n not in side:
            continue
        for rank, x in enumerate(rows):
            d = date(x.get('d'))
            t, u = x.get('t', ''), x.get('u', '')
            if not d or not timedelta(hours=-1) <= now - d <= timedelta(hours=48):
                continue
            if not t or ';' in t or not u.startswith('https://') or re.search(r'/opinions?/|/opinion/|^opinion\b', u + ' ' + t, re.I):
                continue
            matched = [l for l in locs if l[4].search(t)]
            matched.sort(key=lambda l: l[4].search(t).start())
            codes = {l[0] for l in matched}
            if 'US' in codes and len(codes) > 1:
                matched.sort(key=lambda l: l[0] == 'US')
            if {'RU', 'UA'} <= codes:
                matched.sort(key=lambda l: l[0] == 'RU')
            items.append(dict(n=n, s=side[n], t=t, u=u, d=d, rank=rank, w=words(t), loc=matched))
    def related(a, b):
        if not a['loc'] or not b['loc'] or a['loc'][0][0] != b['loc'][0][0]:
            return False
        shared = a['w'] & b['w']
        # Require specific shared terms or a matching event category within the same country.
        names = set().union(*(words(l[1]) for l in a['loc'] + b['loc']))
        shared -= names | {'russian', 'ukrainian', 'chinese', 'iranian', 'israeli', 'trump', 'biden', 'president', 'government', 'military', 'action', 'warning', 'fears', 'claims', 'says', 'again'}
        same_topic = any(rx.search(a['t']) and rx.search(b['t']) for rx in TOPIC_RX)
        return (same_topic and len(shared) >= 1) or len(shared) >= 3
    def translated(t):
        v = translations.get(t)
        return v if isinstance(v, str) and v else t
    candidates = []
    for a in items:
        if not a['loc'] or ';' in a['t']:
            continue
        group = [a]
        for b in sorted(items, key=lambda x: (x['rank'], -x['d'].timestamp())):
            if b['n'] not in {x['n'] for x in group} and related(a, b):
                group.append(b)
        sides = len({x['s'] for x in group})
        if len(group) < 2 or sides < 2:
            continue
        score = 4 * sides + len(group) - a['rank'] / 5 - (now - a['d']).total_seconds() / 86400
        candidates.append((score, a, group))
    candidates.sort(key=lambda x: x[0], reverse=True)
    blend, used, used_words, used_places = [], set(), [], set()
    for _, a, group in candidates:
        if a['loc'][0][0] in used_places or any(len(a['w'] & w) >= 3 for w in used_words) or a['u'] in used:
            continue
        loc = a['loc'][0]
        code, place, place_es, coords, _ = loc
        slug = re.sub(r'[^a-z0-9]+', '-', a['t'].lower()).strip('-')[:55].rstrip('-')
        b = dict(id=slug, photo=None, h=f"{a['n']}: {a['t']}", at=coords, place=place,
                 cov=[x['n'] for x in group], es=dict(h=f"{a['n']}: {translated(a['t'])}", place=place_es))
        others = group[1:3]
        b['p'] = 'Related headlines: ' + ' '.join(f"{x['n']}: “{x['t']}”." for x in others)
        b['es']['p'] = 'Titulares relacionados: ' + ' '.join(f"{x['n']}: “{translated(x['t'])}”." for x in others)
        b['agree'] = f"{len(group)} outlets have related headlines in this feed sample. Open the reports to check the details."
        b['es']['agree'] = f"{len(group)} medios tienen titulares relacionados en esta muestra. Consulta los artículos para comprobar los detalles."
        for s in SIDES:
            rows = [x for x in group if x['s'] == s][:2]
            if not rows:
                b[s] = None
                b['es'][s] = None
                continue
            b[s] = ('Headlines: ' + ' '.join(f"{x['n']}: “{x['t']}”." for x in rows), [[x['n'], x['u']] for x in rows])
            b['es'][s] = 'Titulares: ' + ' '.join(f"{x['n']}: “{translated(x['t'])}”." for x in rows)
        blend.append(b)
        used_places.add(code)
        if code in ('RU', 'UA'):
            used_places.update(('RU', 'UA'))
        used.update(x['u'] for x in group)
        used_words.append(a['w'])
        if len(blend) == 6:
            break
    if len(blend) < 2:
        raise ValueError('Too few cross-outlet stories; keeping the previous edition')
    news = dict(old)
    news['updated'] = now.isoformat(timespec='seconds')
    news['blend'] = blend
    news['sources'] = [dict(s, i=live.get('sources', {}).get(s['n']) or s['i']) for s in old['sources']]
    # The alert and war fields require independent confirmation and are never inferred here.
    news['watch'] = [x for x in old.get('watch', []) if (date(x.get('at')) or date(x.get('on'))) and (date(x.get('at')) or date(x.get('on'))) >= now - timedelta(days=1)]
    # Add only explicitly dated future events reported in a headline.
    for x in sorted(items, key=lambda x: (x['rank'], -x['d'].timestamp())):
        if len(news['watch']) >= 6:
            break
        if not re.search(r'\b(election|vote|hearing|summit|meeting|deadline|scheduled|begins|starts|set for)\b', x['t'], re.I):
            continue
        m = re.search(r'\b(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (20\d{2})\b', x['t'], re.I)
        if not m:
            continue
        try:
            event = datetime.strptime(m[0].title(), '%B %d, %Y').date()
        except ValueError:
            continue
        if not now.date() < event <= (now + timedelta(days=60)).date():
            continue
        if any(y.get('on') == event.isoformat() for y in news['watch']):
            continue
        news['watch'].append(dict(t=f"{x['n']}: {x['t']}", es=f"{x['n']}: {translated(x['t'])}", on=event.isoformat(), u=x['u']))
    spots = []
    for a in sorted(items, key=lambda x: (x['rank'], -x['d'].timestamp())):
        if a['u'] in used or not a['loc'] or any(related(a, b) for b in items if b['s'] != a['s']):
            continue
        if any(related(a, b) for b in spots):
            continue
        spots.append(a)
        if len(spots) == 4:
            break
    news['spots'] = [dict(s=x['s'], n=x['n'], t=x['t'], es=translated(x['t']), u=x['u']) for x in spots]
    return news

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', required=True)
    parser.add_argument('--translations', default='')
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    old = read('news.json')
    live = read(args.live, {})
    editions = read('editions.json', [])
    if live.get('at') and old.get('feedAt') == live['at']:
        print('Live feed unchanged; keeping the current edition')
        return
    news = build(old, live, read('countries.json', {}), read(args.translations, {}) if args.translations else {}, now)
    news['feedAt'] = live['at']
    ident = now.strftime('%Y-%m-%d-%H%M')
    new_editions = [dict(id=ident, at=news['updated'])] + [x for x in editions if x['id'] != ident]
    save('news.json', news)
    save('ed/' + ident + '.json', news)
    save('editions.json', new_editions[:20])
    for x in new_editions[20:]:
        if re.fullmatch(r'\d{4}-\d\d-\d\d-\d{4}', x['id']):
            Path('ed/' + x['id'] + '.json').unlink(missing_ok=True)
    print('Published', ident, 'with', len(news['blend']), 'stories and', len(news['spots']), 'blind spots')

if __name__ == '__main__':
    main()

