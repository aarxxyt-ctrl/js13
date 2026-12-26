import unittest
from datetime import datetime, timezone, timedelta
from jssource import build, date, words

class EditionTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 26, 20, tzinfo=timezone.utc)
        self.old = dict(sources=[dict(n=n, s=s, i=[]) for n, s in [('A', 'left'), ('B', 'center'), ('C', 'right')]],
                        blend=[], watch=[], spots=[], alert=None, war=[], photos={})
        self.countries = {'JP': ['JPN', '392', 'Japan', 'Japón', 'Tokyo', [36, 138], []],
                          'UA': ['UKR', '804', 'Ukraine', 'Ucrania', 'Kyiv', [49, 32], []]}
        titles = ['Japan approves record defense budget', 'Japan approves record defense budget today',
                  'Ukraine launches new missile tests', 'Ukraine launches missile tests today']
        def row(t, n):
            return dict(t=t, u='https://example.com/' + str(n), d=self.now.isoformat())
        self.live = dict(at=self.now.isoformat(), sources={}, more={
            'A': [row(titles[0], 0), row(titles[2], 2)],
            'B': [row(titles[1], 1)], 'C': [row(titles[3], 3)]})

    def test_build(self):
        d = build(self.old, self.live, self.countries, {}, self.now)
        self.assertEqual(len(d['blend']), 2)
        self.assertEqual(d['war'], [])
        self.assertEqual(d['blend'][0]['at'][0] in (138, 32), True)
        for b in d['blend']:
            self.assertEqual(len(b['cov']), 2)
            self.assertTrue(b['es']['h'])
            self.assertTrue(b['p'])

    def test_stale_feed(self):
        self.live['at'] = (self.now - timedelta(hours=4)).isoformat()
        with self.assertRaises(ValueError):
            build(self.old, self.live, self.countries, {}, self.now)

    def test_no_invented_coverage(self):
        self.live['more'] = {'A': self.live['more']['A']}
        with self.assertRaises(ValueError):
            build(self.old, self.live, self.countries, {}, self.now)

if __name__ == '__main__':
    unittest.main()

