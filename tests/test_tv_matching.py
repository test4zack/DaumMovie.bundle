"""Run the bundle's TV helpers under Python 3 with Plex's Python 2 API stubbed."""
import os
import re
import traceback
import unicodedata
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote, unquote_to_bytes


def agent_scope():
    source = (Path(__file__).parents[1] / "Contents/Code/__init__.py").read_text()
    start = source.index("TV_NAME =")
    stop = source.index("def updateDaumMovie", start)
    scope = dict(
        Prefs={'tmdb_token': ''}, os=os, Regex=re.compile, unicode=str, traceback=traceback,
        unicodedata=unicodedata, urllib=SimpleNamespace(unquote=unquote_to_bytes),
        Log=SimpleNamespace(Debug=lambda message: None),
        MetadataSearchResult=lambda **kwargs: kwargs,
    )
    scope["Thread"] = SimpleNamespace(AcquireLock=lambda key: None, ReleaseLock=lambda key: None)
    scope["HTTP"] = SimpleNamespace(ClearCookies=lambda: None)
    exec(source[source.index("def withTransientCookies("):source.index("def daumRequestInterval(")], scope)
    exec(source[start:stop], scope)
    return scope


class TVSearch(unittest.TestCase):
    def setUp(self):
        self.agent = agent_scope()
        self.calls = []
        self.rows = []
        self.results = SimpleNamespace(Append=self.rows.append)

    def media(self, path):
        return SimpleNamespace(show="슈츠", year="2018", filename=quote(path))

    def test_folder_wins_and_file_supplies_missing_values(self):
        folder = "슈츠 (2018) {platform-KBS2} {daum-123}"
        file = "슈츠 (2018) {platform-USA} {daum-456} - S01E02 [720p].mp4"
        for season in ("Season 01", "S01", "Specials", ""):
            path = os.path.join("2018", folder, season, file)
            media = self.media(unicodedata.normalize("NFD", path))
            self.assertEqual(self.agent["tvIdentity"](media), ("슈츠", "2018", "KBS2", "123"))
        self.assertEqual(self.agent["tvIdentity"](self.media(file)), ("슈츠", "2018", "USA", "456"))

    def test_named_season_inherits_series_identity_before_file(self):
        show = "슈츠 (2018) {platform-KBS2} {daum-123}"
        file = "슈츠 (2018) {platform-USA} {daum-456} - S01E01 - 부제 [1080p H.264 AAC 2.0].mp4"
        for season in ("슈츠 (2011) - Season 01", "슈츠 (2018) - Season 01", "슈츠 (2018) - S01", "슈츠 - Specials",
                       "다른 작품 (2019) {platform-OCN} {daum-999} - Season 01"):
            media = self.media(unicodedata.normalize("NFD", os.path.join("2018", show, season, file)))
            self.assertEqual(self.agent["tvIdentity"](media), ("슈츠", "2018", "KBS2", "123"))

    def test_named_season_without_parent_and_standalone_file(self):
        name = "보이스 시즌2 (2018)"
        for path in (name + " - S01/S01E02.mkv", name + " - S01E02 - 현장 - 제보 [720p].mkv"):
            self.assertEqual(self.agent["tvIdentity"](self.media(path)), ("보이스 시즌2", "2018", None, None))

    def test_numbered_episodes_use_registered_seasons(self):
        season = self.agent['tvEpisodeSeason']
        available = {'0': None, '1': None, '2': None}
        self.assertEqual(season(available, '다중 시즌', '2'), '2')
        self.assertEqual(season(available, '다중 시즌', '01'), '1')
        self.assertIsNone(season(available, '다중 시즌'))
        self.assertIsNone(season(available, '다중 시즌', '3'))
        self.assertIsNone(season({'0': None}, '특별편'))
        self.assertIsNone(season({'2020': None}, '날짜별 회차'))
        self.assertEqual(season(available, '보이스 시즌2'), '2')

    def test_separate_series_with_its_own_id_keeps_plex_number(self):
        season = self.agent['tvEpisodeSeason']
        self.assertEqual(season({'1': None}, '보이스 시즌2', '2'), '1')
        self.assertIsNone(season({'1': None}, '독립 작품', '2'))
        self.assertEqual(season({'0': None, '1': None}, '작품'), '1')

    def test_provider_season_cannot_cross_series_boundary(self):
        season = self.agent['tvEpisodeSeason']
        self.assertIsNone(season({'1': None, '2': None}, '보이스 시즌2', '1'))
        self.assertIsNone(season({'1': None}, '보이스 시즌2', '1'))

        media = SimpleNamespace(title='보이스 시즌2 (2018) {platform-OCN}')
        title, year = self.agent['updateTVIdentity'](media)
        self.assertEqual(year, '2018')
        self.assertEqual(season({'1': None, '2': None}, title, '2'), '2')
        self.assertIsNone(season({'1': None, '2': None}, title, '1'))

        for tagged in ('보이스 시즌2 {platform-OCN}', '보이스 시즌2 {daum-81509} [720p]'):
            self.assertEqual(season({'1': None, '2': None}, tagged), '2')
            self.assertIsNone(season({'1': None, '2': None}, tagged, '1'))

    def test_date_fallback_and_same_episode_numbers_in_plex(self):
        media = SimpleNamespace(seasons={})
        metadata = SimpleNamespace(seasons={})
        for key, number in [('1', '1'), ('2', '1'), ('2020', '2020-01-07')]:
            media.seasons[key] = SimpleNamespace(episodes={number: None})
            metadata.seasons[key] = SimpleNamespace(episodes={number: SimpleNamespace(title=key)})
        find = self.agent['tvLocalEpisode']
        key = self.agent['tvEpisodeSeason'](media.seasons, '작품', '2')
        self.assertEqual(find(metadata, media, key, '1').title, '2')
        self.assertEqual(find(metadata, media, 2020, '2020-01-07').title, '2020')
        self.assertIsNone(find(metadata, media, key, '2'))
        self.assertIsNone(find(metadata, media, None, '1'))
        self.assertEqual(list(metadata.seasons['2'].episodes), ['1'])
        media.seasons[2020] = media.seasons.pop('2020')
        metadata.seasons[2020] = metadata.seasons.pop('2020')
        self.assertEqual(find(metadata, media, 2020, '2020-01-07').title, '2020')

    def test_direct_series_folder_and_provider_selection(self):
        path = "/슈츠 (2018) {daum-81175}/슈츠 (2020) - S01E01 - 첫 출근 [720p].mkv"
        self.assertEqual(self.agent["tvIdentity"](self.media(path)), ("슈츠", "2018", None, "81175"))
        declared = self.agent['tvDeclaredSeason']
        self.assertEqual(declared('보이스 시즌2 {platform-OCN}'), 2)
        self.assertEqual(declared('보이스 시즌02 {platform-OCN}'), 2)
        self.assertIsNone(declared('보이스 시즌00'))
        self.assertIsNone(self.agent['tvEpisodeSeason']({'1': None}, '보이스 시즌02', '1'))
        self.assertEqual(declared('보이스 시즌2 {daum-81509} [720p]'), 2)
        self.assertIsNone(declared('응답하라 1994'))

    def test_legacy_and_non_daum_tags(self):
        for name in ("슈츠 (2018) - 720p", "슈츠 (2018) {tvdb-32} {tmdb-42}", "슈츠 (2018) {daum-0}"):
            value = self.agent["tvIdentity"](self.media("/2020/" + name + "/슈츠.E01.mp4"))
            self.assertEqual(value, ("슈츠", "2018", None, None))

    def search(self, callback):
        def lookup(title, identifier=None):
            self.calls.append((title, identifier))
            return callback(title, identifier)
        self.agent["daumTVCandidates"] = lookup
        self.agent["searchDaumTV"](self.results, self.media(
            "슈츠 (2018) {platform-KBS2} {daum-123} - S01E01 [720p].mp4"), "ko")

    def test_film_card_only_after_no_tv_result(self):
        self.agent['daumTVCandidates'] = lambda q: []
        def film(q):
            self.assertEqual(q, '봉순이: 사랑하면 죽는 여자')
            return None, '130911', q
        self.agent['tvFilmCard'] = film
        media = self.media('봉순이, 사랑하면 죽는 여자 (2016) - S01E01 [720p].mp4')
        self.agent['searchDaumTV'](self.results, media, 'ko')
        self.assertEqual(self.rows[0]['id'], 'movie-130911')

    def test_comma_title_matches_before_subtitle_retry(self):
        self.agent['daumTVCandidates'] = lambda q: [dict(id='1', title=q, year='2015')]
        self.agent['tvFilmCard'] = lambda q: self.fail("unexpected film lookup")
        self.agent['searchDaumTV'](self.results, SimpleNamespace(show="킬미, 힐미", year="2015", filename=None), "ko")
        self.assertEqual(self.rows[0]['name'], "킬미, 힐미")

    def test_same_title_with_wrong_year_requires_manual_search(self):
        media = SimpleNamespace(show='미라클', year='2022', filename=None)
        self.agent['daumTVCandidates'] = lambda q: [dict(id='4', title='미라클', year='2004')]
        self.agent['searchDaumTV'](self.results, media, 'ko')
        self.assertFalse(self.rows)
        self.agent['searchDaumTV'](self.results, media, 'ko', True)
        self.assertEqual(self.rows[0]['year'], '2004')

    def test_id_precedes_text_even_when_name_differs(self):
        self.search(lambda title, ident: [dict(id=ident, title="다른 작품", year="2002")])
        self.assertEqual(self.calls, [("슈츠", "123")])
        self.assertEqual(self.rows[0]["id"], "123")

    def test_missing_id_and_year_retry(self):
        def lookup(title, identifier):
            if identifier:
                return []
            if title.endswith("2018"):
                return [dict(id="789", title="슈츠", year="2018")]
            return [dict(id="333", title="슈츠", year="2011")]
        self.search(lookup)
        self.assertEqual(self.calls, [("슈츠", "123"), ("슈츠 KBS2", None), ("슈츠", None), ("슈츠 2018", None)])
        self.assertEqual([x["id"] for x in self.rows], ["789"])

    def test_episode_only_and_folder_tag_with_unknown_quality(self):
        for mode in ('/작품/Season 01/', '/Series/', ''):
            media = self.media(mode+'슈츠 (2018) {platform-KBS2} - S01E02 [450p H.264].mp4')
            self.assertEqual(self.agent['tvIdentity'](media), ('슈츠', '2018', 'KBS2', None))

    def test_alias_with_year(self):
        self.agent['daumTVCandidates'] = lambda title: [dict(id='1', title="O'PENing(오프닝) 2022", year="2022")]
        self.agent['searchDaumTV'](self.results, SimpleNamespace(show="O'PENing", year='2022', filename=None), 'ko')
        self.assertEqual(self.rows[0]['score'], 100)

    def test_id_request_error(self):
        def lookup(title, identifier):
            if identifier:
                raise IOError()
            return [dict(id="999", title="슈츠", year="2018")]
        self.search(lookup)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.rows[0]["id"], "999")


if __name__ == "__main__":
    unittest.main()
