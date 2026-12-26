"""Refresh recently active local outlets between the full local-news scans."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
from local import one, lead

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def latest(outlet):
    dates = []
    for item in outlet.get('i', []):
        try:
            d = datetime.fromisoformat(item['d'].replace('Z', '+00:00'))
            if d.tzinfo:
                dates.append(d)
        except (KeyError, ValueError, TypeError):
            pass
    return max(dates, default=datetime.min.replace(tzinfo=timezone.utc))

def main(root):
    root = Path(root)
    feeds = read(Path('feeds.json'))
    now = datetime.now(timezone.utc)
    docs, jobs, targets = {}, {}, []
    for path in sorted((root / 'local').glob('*.json')):
        cc = path.stem
        doc = read(path)
        docs[cc] = (path, doc)
        urls = {row[0]: row[2] for row in feeds.get(cc, []) if len(row) >= 3}
        ranked = sorted(enumerate(doc.get('out', [])), key=lambda x: latest(x[1]), reverse=True)
        count = 0
        for i, outlet in ranked:
            domain = outlet.get('d')
            if domain not in urls or now - latest(outlet) > timedelta(hours=6):
                continue
            key = (domain, outlet.get('tag', ''), urls[domain])
            jobs.setdefault(key, (cc, *key))
            targets.append((cc, i, key))
            count += 1
            if count == 2:
                break
    with ThreadPoolExecutor(16) as pool:
        results = dict(zip(jobs, pool.map(one, jobs.values())))
    changed = set()
    for cc, i, key in targets:
        _, fresh = results[key]
        if not fresh or not fresh.get('i'):
            continue
        doc = docs[cc][1]
        old = doc['out'][i]
        if latest(fresh) < latest(old):
            continue
        merged, seen = [], set()
        for item in fresh['i'] + old['i']:
            if item['u'] not in seen:
                merged.append(item)
                seen.add(item['u'])
        merged.sort(key=lambda x: x['d'], reverse=True)
        merged = merged[:8]
        signature = lambda rows: [(x['t'], x['u'], x['d']) for x in rows]
        if signature(merged) != signature(old['i']):
            doc['out'][i] = dict(old, i=merged)
            changed.add(cc)
    for cc in changed:
        path, doc = docs[cc]
        doc['at'] = now.isoformat(timespec='seconds')
        doc['lead'] = lead(doc['out'])
        path.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'Checked {len(jobs)} distinct feeds; updated {len(changed)} places')

if __name__ == '__main__':
    main(sys.argv[1])
