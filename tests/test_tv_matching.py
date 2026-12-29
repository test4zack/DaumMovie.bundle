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
