"""Reads each country's and state's local outlets. Writes local/<place>.json."""
import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from check import parse, UA
def one(j):
    cc, d, tag, u = j; now = datetime.now(timezone.utc)
    try:
        base = '.'.join(d.split('.')[-3:] if len(d.split('.')) > 2 and len(d.split('.')[-2]) <= 3 else d.split('.')[-2:])
        x = parse(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=15).read(3_000_000), base, now, 10)
        seen, o = set(), []
        for i in x:
            if i['t'] not in seen: seen.add(i['t']); o.append(dict(t=i['t'], u=i['u'], d=i['at'], r=i['r']))
        return cc, dict(d=d, tag=tag, i=o[:8])
    except Exception as e: print(cc, d, type(e).__name__); return cc, None
def words(t): return {w for w in re.findall(r"[^\W\d_]{4,}", t.lower())} | {t[i:i+3] for i in range(len(t) - 2) if re.match(r'[\u3040-\u9fff\uac00-\ud7af]{3}', t[i:i+3])}
def lead(out):
    """The story several outlets share, else the one an outlet puts first. Independent outlets go before state-run ones."""
    now, best = datetime.now(timezone.utc), (-99, 0, 0); indep = any(o['tag'] != 's' for o in out)
    for a, o in enumerate(out):
        if indep and o['tag'] == 's': continue
        for b, x in enumerate(o['i']):
            w = words(x['t']); share = sum(max((len(w & words(y['t'])) for y in p['i']), default=0) >= 2 for c, p in enumerate(out) if c != a)
            age = (now - datetime.fromisoformat(x['d'])).total_seconds() / 3600
            soft = bool(re.search(r'sport|deport|futbol|football|soccer|cultur|entret|entertain|lifestyle|celeb|opini|column|horosc|cinema|cine/|music|recipe|receta|travel|viaj|blog|cienc|science|tech|estilo|people/|foto|gallery|video|podcast', x['u'], re.I))
            s = share * 3 - 4 * soft - age / 12 - min(x['r'], 20) / 8 - a / 4
            if s > best[0]: best = (s, a, b)
    return best[1:]
def pick(v, most=None):
    """3 per place. Where the press is censored: at least one state-run and at least two independent, when they can be read."""
    s = [x for x in v if x[1] == 's']; i = [x for x in v if x[1] == 'x']; n = [x for x in v if x[1] == '']; o = [x for x in v if x[1] == 'o']
    if most: return (s[:1] + i + n)[:most]
    if i: return (s[:1] + i[:2] + n[:1] + s[1:2])[:4] if len(i) > 1 else (s[:1] + i + n + o + s[1:])[:4]
    return (n + s + o)[:3] if len(n) >= 2 else (n + o + s)[:3]
if __name__ == '__main__':
    F = json.load(open('feeds.json')); J = [(cc, *x) for cc, v in F.items() for x in pick(v, {'NI': 6, 'SL': 6}.get(cc))]; os.makedirs(sys.argv[1] + '/local', exist_ok=True); R = {}
    with ThreadPoolExecutor(20) as p:
        for cc, r in p.map(one, J):
            if r and r['i']: R.setdefault(cc, []).append(r)
    at = datetime.now(timezone.utc).isoformat(timespec='seconds')
    EN = {'GB', 'IE', 'CA', 'AU', 'NZ', 'NG', 'GH', 'KE', 'ZA', 'SG', 'PH', 'IN', 'PK', 'JM', 'TT', 'SL'}
    for cc, o in R.items(): json.dump(dict(at=at, en=cc.startswith('US') or cc in EN, lead=lead(o), out=o), open(f'{sys.argv[1]}/local/{cc}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump({cc: len(o) for cc, o in R.items()}, open(sys.argv[1] + '/index.json', 'w')); print(len(R), 'places', sum(len(o) for o in R.values()), 'outlets')
