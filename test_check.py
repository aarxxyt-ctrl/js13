from datetime import datetime, timezone
from check import spot, parse
N = datetime.now(timezone.utc); at = N.isoformat()
def h(**k): return {a.replace('_', ' '): [dict(t=t, u='https://x/', at=at)] for a, t in k.items()}
yes = [h(NBC_News='U.S. launches massive strikes across Iran', UPI='Waves of airstrikes hit Iran as U.S. attacks', Fox_News='US begins major strikes on Iran'),
       h(CBS_News='U.S. troops land in Cuba', The_Hill='US invades Cuba', Newsmax='US Launches Invasion of Cuba')]
no = [h(NBC_News='Trump says a decision on whether to invade Cuba is weeks away', UPI='Cuba warns U.S. invasion would be met with force', Fox_News='Could the US invade Cuba?'),
      h(NBC_News='U.S. invades Cuba', HuffPost='U.S. troops land in Cuba', CBS_News='US launches invasion of Cuba'),
      h(NBC_News='U.S. invades Cuba', Fox_News='US invades Cuba'),
      h(NBC_News='Iran claims tankers hit mines', UPI='Strike hits Iran port', Fox_News='Trump threatens massive strikes on Iran')]
assert all(spot(x, N) for x in yes), [spot(x, N) for x in yes]
assert not any(spot(x, N) for x in no), [spot(x, N) for x in no]
rss = f'<rss><channel><item><title>A &amp;amp; B</title><link>http://www.upi.com/a?x=1</link><pubDate>{N.strftime("%a, %d %b %Y %H:%M:%S +0000")}</pubDate></item><item><title>Bad</title><link>https://evil.com/</link><pubDate>{N.strftime("%a, %d %b %Y %H:%M:%S +0000")}</pubDate></item></channel></rss>'.encode()
assert [(x['t'], x['u']) for x in parse(rss, 'upi.com', N)] == [('A & B', 'https://www.upi.com/a')]
print('Checks passed')
