"""Exercise Daum priority, saved refresh intervals and Korean TMDB metadata offline."""
from collections import defaultdict
from datetime import datetime
from types import SimpleNamespace
import unittest
from urllib.parse import quote

from test_tv_matching import agent_scope


class ProviderPriority(unittest.TestCase):
    def setUp(self):
        self.agent = agent_scope()
        self.clock = 1800000000
        self.prefs = dict(tmdb_token="test-only", daum_recheck_days="7", use_title_decomposition=False)
        self.calls = []
        self.show = SimpleNamespace(title="미라클", show="미라클", filename=None, year="2022", seasons={})
        self.record = dict(id=123, name="미라클", first_air_date="2022-06-24", overview="한국어 소개")
        self.rows = []
        self.results = SimpleNamespace(Append=self.rows.append)
        self.agent.update(
            Dict=defaultdict(lambda: None), Prefs=self.prefs, urllib=SimpleNamespace(quote=quote),
            Datetime=SimpleNamespace(Now=lambda: self.clock, TimestampFromDatetime=int,
                                     ParseDate=datetime.strptime),
            Log=SimpleNamespace(Debug=lambda msg: None, Warn=lambda msg: None),
            daumTVCandidates=lambda query: [],
            JSON=SimpleNamespace(ObjectFromURL=self.request),
        )

    def request(self, url, **options):
        self.assertNotIn(self.prefs['tmdb_token'], url)
        self.assertEqual(options['headers']['Authorization'], 'Bearer test-only')
        self.assertFalse(options['follow_redirects'])
        self.calls.append(url)
        return dict(results=[self.record])

    def search(self):
        self.agent['searchDaumTV'](self.results, self.show, 'ko')

    def test_title_and_year_match_does_not_query_tmdb(self):
        self.agent['daumTVCandidates'] = lambda q: [dict(id='5', title='미라클', year='2022')]
        self.search()
        self.assertEqual(self.rows[0]['id'], '5')
        self.assertFalse(self.calls)

    def test_older_namesake_falls_back_to_tmdb(self):
        self.agent['daumTVCandidates'] = lambda q: [dict(id='7', title='미라클', year='2004')]
        self.search()
        self.assertEqual([x['id'] for x in self.rows], ['tmdb-123'])
        self.assertIn('first_air_date_year=2022', self.calls[0])

    def test_no_token_or_year_no_external_lookup(self):
        self.prefs['tmdb_token'] = ''
        self.search()
        self.prefs['tmdb_token'] = 'test-only'
        self.show.year = None
        self.search()
        self.assertFalse(self.calls)

    def test_no_ambiguous_or_wrong_year_match(self):
        for hits in [[self.record,dict(self.record,id=124)], [dict(self.record,first_air_date='2004-09-04')]]:
            self.agent['JSON'].ObjectFromURL = lambda url, **options: dict(results=hits)
            self.search()
        self.assertFalse(self.rows)

    def test_recheck_after_seven_days_then_reuse_daum_id(self):
        check = self.agent['daumForTmdbTV']
        self.show.year = None
        def lookup(title, year):
            self.calls.append((title,year))
            return [] if len(self.calls)==1 else [(100, dict(id="789"))]
        self.agent['rankedDaumTV'] = lookup
        self.assertIsNone(check(self.show, '123', self.record))
        self.clock += 7*86400-1
        self.assertIsNone(check(self.show, '123', self.record))
        self.assertEqual(len(self.calls), 1)
        self.clock += 1
        self.assertEqual(check(self.show, '123', self.record), '789')
        self.assertEqual(check(self.show, '123', self.record), '789')
        self.assertEqual(self.calls,[('미라클','2022')]*2)

    def test_interval_is_per_show_and_manual_refresh_bypasses_it(self):
        check = self.agent['daumForTmdbTV']
        self.agent['rankedDaumTV'] = lambda t,y: self.calls.append((t,y)) or []
        check(self.show,'1',self.record)
        check(self.show,'2',self.record)
        self.clock += 86400
        check(self.show,'1',self.record)
        self.assertEqual(len(self.calls),2)
        self.prefs['daum_recheck_days']='1'
        check(self.show,'1',self.record)
        check(self.show,'1',self.record,True)
        self.assertEqual(len(self.calls),4)

    def test_daum_summary_and_episode_title_are_preserved(self):
        ep = SimpleNamespace(summary=None, title='다음 회차 제목', originally_available_at=None)
        self.show.seasons = {'1': SimpleNamespace(episodes={'1':None})}
        data = SimpleNamespace(id='tmdb-123', title='다음 제목', summary='다음 소개',
                               posters={'poster':1},seasons={'1':SimpleNamespace(episodes={'1':ep})})
        self.agent['tmdbRequest'] = lambda p: dict(season_number=1,episodes=[
            dict(season_number=1,episode_number=1,name='다른 제목',overview='회차 줄거리',air_date='2022-06-24'),
            dict(season_number=1,episode_number=2,name='미등록 회차',overview='설명')])
        self.agent['fillTmdbTV'](data,self.show,self.record,True)
        self.assertEqual((data.title,data.summary),('다음 제목','다음 소개'))
        self.assertEqual((ep.title,ep.summary),('다음 회차 제목','회차 줄거리'))
        self.assertEqual(len(data.seasons['1'].episodes),1)


if __name__ == "__main__":
    unittest.main()
