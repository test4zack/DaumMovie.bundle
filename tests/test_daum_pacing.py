"""Keep all request-rate tests local and independent of the Daum website."""
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, call
import re
import traceback
import unicodedata
import json


class DaumPacing(TestCase):
    def setUp(self):
        contents = Path(__file__).parents[1] / "Contents"
        config = json.loads((contents / "DefaultPrefs.json").read_text())
        self.rate = next(p for p in config if p["id"] == "daum_requests_per_second")
        source = (contents / "Code/__init__.py").read_text()
        self.now = 10000.0
        self.starts = []
        self.thread = Mock()
        self.thread.Sleep.side_effect = self.sleep
        self.scope = dict(
            Dict=defaultdict(int),
            Prefs={self.rate["id"]: self.rate["default"]},
            time=SimpleNamespace(time=lambda: self.now),
            Thread=self.thread,
            HTTP=SimpleNamespace(Request=self.fetch, ClearCookies=Mock()),
            Ex=SimpleNamespace(HTTPError=IOError),
            Log=Mock(),
        )
        exec(source[source.index("def withTransientCookies("):source.index("def daumHTML(")], self.scope)
        self.request = self.scope["daumRequest"]

    def sleep(self, delay):
        self.now += delay

    def fetch(self, url, **options):
        self.starts.append(self.now)
        return SimpleNamespace(content="Test")

    def test_rate_labels_match_the_default(self):
        strings = Path(__file__).parents[1] / 'Contents/Strings/ko.json'
        label = self.rate['label']
        default = self.rate['default']
        self.assertIn('0 = unlimited, default ' + default + ')', label)
        self.assertIn('0 = 무제한, 기본값 ' + default + ')', json.loads(strings.read_text())[label])

    def test_default_and_updated_rate_use_same_clock(self):
        self.assertEqual(self.rate['default'], '10')
        self.assertEqual(self.scope['daumRequestInterval'](), 0.1)
        self.request('search')
        self.now += .025
        self.request('details')
        self.scope['Prefs'][self.rate['id']] = '2'
        self.request('casting')
        self.assertEqual(self.starts, [10000, 10000.1, 10000.6])

    def test_positive_rates_have_no_cap(self):
        for value in ('0.5', '10', '10.5', '25', '1000'):
            self.scope['Prefs'][self.rate['id']] = value
            self.assertEqual(self.scope['daumRequestInterval'](), 1.0 / float(value))

    def test_missing_preference_uses_ten(self):
        del self.scope['Prefs'][self.rate['id']]
        self.assertEqual(self.scope['daumRequestInterval'](), 0.1)

    def test_zero_has_no_pacing_or_lock(self):
        self.scope['Prefs'][self.rate['id']] = '0'
        self.request('search')
        self.request('details')
        self.assertEqual(self.starts, [10000, 10000])
        self.thread.Sleep.assert_not_called()
        self.assertNotIn(call("daum-request"), self.thread.AcquireLock.call_args_list)

    def test_server_backoff_takes_precedence_over_zero(self):
        error = IOError()
        error.code = 429
        error.headers = {'Retry-After': '1800'}
        self.scope['HTTP'].Request = Mock(side_effect=error)
        with self.assertRaises(IOError):
            self.request('search')
        self.assertIn(call("daum-request"), self.thread.ReleaseLock.call_args_list)
        self.scope['Prefs'][self.rate['id']] = '0'
        self.now += 1200
        with self.assertRaisesRegex(Exception, 'paused'):
            self.request('details')
        self.scope['HTTP'].Request.assert_called_once()

    def test_empty_or_invalid_rate_keeps_default(self):
        for value in ['', 'nan', 'inf', '-inf', '-1', 'invalid', None]:
            self.scope['Prefs'][self.rate['id']] = value
            self.assertEqual(self.scope['daumRequestInterval'](), 0.1)


class TVCard(TestCase):
    def test_missing_date_or_station_does_not_skip_summary_and_poster(self):
        source = (Path(__file__).parents[1] / 'Contents/Code/__init__.py').read_text()
        start = source.index('def updateDaumTV(')
        stop = source.index('  # (2)', start)
        uri = "https://example.com/poster.jpg"

        def xpath(query):
            if '[@id=' in query:
                return [object()]
            if '소개' in query:
                return [SimpleNamespace(text="  줄거리  ")]
            if 'img/@' in query:
                return [uri]
            return []

        env = dict(Regex=re.compile, Prefs={'use_title_decomposition':False},
                   urllib=SimpleNamespace(quote=lambda name:name.decode('utf-8')),
                   unicodedata=unicodedata, traceback=traceback,
                   Log=Mock(), daumHTML=lambda url:SimpleNamespace(xpath=xpath),
                   daumImage=lambda url:url, DAUM_TV_DETAIL='%s/%s',
                   Proxy=SimpleNamespace(Preview=lambda url,**opts:url))
        env['originalImageUrlFromCdnUrl'] = lambda x:x
        exec(source[start:stop],env)
        meta = SimpleNamespace(id='1', posters={})
        env['updateDaumTV'](meta,SimpleNamespace(title='검은 태양'))
        self.assertEqual(meta.summary, '줄거리')
        self.assertIn(uri,meta.posters)
