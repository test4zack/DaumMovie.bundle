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
            HTTP=self.http, Thread=Mock(), Log=Mock(), Prefs={"override_tv_id": "None", "override_movie_id": "None"},
        )
        exec(source[source.index("def withTransientCookies("):source.index("def daumRequestInterval(")], self.scope)
        exec(source[source.index("def updateMovieMetadata("):], self.scope)
        self.movie = self.scope["DaumMovieAgent"]()
        self.tv = self.scope["DaumMovieTvAgent"]()

    def test_no_live_http_call_skips_cleanup(self):
        import ast
        import warnings
        code = (Path(__file__).parents[1] / "Contents/Code/__init__.py").read_text()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            module = ast.parse(code)
        direct = {'HTTP.Request', 'XML.ElementFromURL', 'HTML.ElementFromURL',
                  'JSON.ObjectFromURL', 'XML.ObjectFromURL', 'JSON.ArrayFromURL'}
        for node in ast.walk(module):
            if isinstance(node, ast.Call):
                self.assertNotIn(ast.unparse(node.func), direct, "line %s" % node.lineno)

    def test_failed_parser_does_not_leave_cookies(self):
        def parse(url, **options):
            raise ValueError("malformed response")

        with self.assertRaisesRegex(ValueError, "malformed response"):
            self.scope["withTransientCookies"](parse, "series", cacheTime=0)
        self.http.ClearCookies.assert_called_once_with()

    def test_clear_between_requests_without_dropping_explicit_headers(self):
        events = []
        def lookup(url, **options):
            self.assertTrue(options['immediate'])
            events.append((url, options.get('headers')))
            return SimpleNamespace(content=url)
        self.http.Request.side_effect = lookup
        self.http.ClearCookies.side_effect = lambda: events.append("cleared")
        headers = {"Cookie": "uvkey=test"}
        first = self.scope["httpRequest"]("cast")
        second = self.scope["httpRequest"]("more", headers=headers)
        self.assertEqual((first.content, second.content), ("cast", "more"))
        self.assertEqual(events, [("cast", None), "cleared", ("more", headers), "cleared"])

    def test_failed_http_request_clears_immediately(self):
        self.http.Request.side_effect = IOError("network")
        with self.assertRaisesRegex(IOError, "network"):
            self.scope["httpRequest"]("episode")
        self.http.ClearCookies.assert_called_once_with()

    def test_real_response_cookies_are_not_reused_between_get_requests(self):
        from http.cookiejar import CookieJar
        from email.message import Message
        from io import BytesIO
        from urllib.request import BaseHandler, HTTPCookieProcessor, ProxyHandler, build_opener
        from urllib.response import addinfourl

        seen = []
        jar = CookieJar()

        class Endpoint(BaseHandler):
            # Run urllib's cookie and redirect handlers, but never open a socket.
            handler_order = 100

            def http_open(self, req):
                seen.append((req.selector, req.get_header("Cookie")))
                headers = Message()
                status = 302 if req.selector == "/start" else 200
                if status == 302:
                    headers["Location"] = "/details"
                headers["Set-Cookie"] = "test=page; Path=/"
                response = addinfourl(BytesIO(b"body"), headers, req.full_url, status)
                response.msg = "test"
                return response

        opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(jar), Endpoint())

        def fetch(url, immediate):
            self.assertTrue(immediate)
            with opener.open(url, timeout=2) as response:
                return response.read()

        self.http.Request.side_effect = fetch
        self.http.ClearCookies.side_effect = jar.clear
        for path in ["/start", "/credits", "/episodes"]:
            self.assertEqual(self.scope["httpRequest"]("http://drama.test" + path), b"body")
            self.assertEqual(len(jar), 0)
        self.assertEqual(seen, [("/start", None), ("/details", "test=page"),
                                ("/credits", None), ("/episodes", None)])

    def test_only_cleanup_part_is_locked(self):
        order = []
        self.scope["Thread"].AcquireLock.side_effect = lambda k: order.append("acquire")
        self.scope["Thread"].ReleaseLock.side_effect = lambda k: order.append("release")
        self.http.ClearCookies.side_effect = lambda: order.append("cleanup")
        self.scope["withTransientCookies"](lambda: order.append("network"))
        self.assertEqual(order, ["network", "acquire", "cleanup", "release"])

    def test_empty_cookie_file_is_already_clean_but_permission_errors_are_reported(self):
        for error, expected in [(FileNotFoundError(2, "missing"), 0), (PermissionError(13, "private"), 1)]:
            self.http.ClearCookies.side_effect = error
            self.assertEqual(self.scope["withTransientCookies"](lambda: "response"), "response")
            self.assertEqual(self.scope["Log"].Warn.call_count, expected)
        self.assertEqual(self.scope["Thread"].ReleaseLock.call_count, 2)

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
