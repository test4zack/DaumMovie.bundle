"""Check the Plex entry points without network access or real credentials."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


class AgentCookies(unittest.TestCase):
    def setUp(self):
        source = (Path(__file__).parents[1] / "Contents/Code/__init__.py").read_text()
        self.http = Mock()
        self.scope = dict(
            Agent=SimpleNamespace(Movies=object, TV_Shows=object),
            Locale=SimpleNamespace(Language=SimpleNamespace(Korean="ko")),
            HTTP=self.http, Log=Mock(), Prefs={"override_tv_id": "None", "override_movie_id": "None"},
        )
        exec(source[source.index("def withTransientCookies("):], self.scope)
        self.movie = self.scope["DaumMovieAgent"]()
        self.tv = self.scope["DaumMovieTvAgent"]()

    def test_cleanup_for_all_entry_points(self):
        for provider, search, update in [
            (self.movie, "searchDaumMovie", "updateMovieMetadata"),
            (self.tv, "searchDaumTV", "updateTVMetadata"),
        ]:
            for entry, helper in [(provider.search, search), (provider.update, update)]:
                fn = Mock()
                self.scope[helper] = fn
                self.http.reset_mock()
                self.assertIs(entry([], None, 'ko'), fn.return_value)
                fn.assert_called_once()
                self.http.ClearCookies.assert_called_once_with()

    def test_failed_lookup_clears_cookies_without_losing_the_error(self):
        self.scope["searchDaumTV"] = Mock(side_effect=IOError("lookup"))
        self.http.ClearCookies.side_effect = IOError("cleanup")
        with self.assertRaisesRegex(IOError, "lookup"):
            self.tv.search([], None, "ko")
        self.http.ClearCookies.assert_called_once_with()

    def test_update_cleans_after_both_providers_even_on_early_return(self):
        events = []
        self.scope["tmdbSeries"] = lambda ident: events.append("lookup")
        self.scope["daumForTmdbTV"] = lambda *args: "42"
        self.scope["updateDaumTV"] = lambda *args: events.append("daum")
        self.scope["fillTmdbTV"] = lambda *args: events.append("tmdb")
        self.http.ClearCookies.side_effect = lambda: events.append("cleanup")
        self.tv.update(SimpleNamespace(id="tmdb-55"), None, "ko", force=True)
        self.assertEqual(events, ["lookup", "daum", "tmdb", "cleanup"])


if __name__ == "__main__":
    unittest.main()
