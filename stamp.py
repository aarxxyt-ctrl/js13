"""Run before pushing a change to app.js or index.html, so open tabs and caches pick it up."""
import json, re, time
b = str(int(time.time()))
for f, a, z in (('app.js', r"BUILD='\d+'", f"BUILD='{b}'"), ('index.html', r'app\.js(\?v=\d+)?"', f'app.js?v={b}"')):
    t = open(f).read(); t, n = re.subn(a, z, t); assert n == 1, (f, n); open(f, 'w').write(t)
json.dump({'b': b}, open('v.json', 'w')); print(b)
