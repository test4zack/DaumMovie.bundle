"""Offline checks for Daum TV credits and Plex episode assignment."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from test_tv_matching import agent_scope

try:
    from lxml import html
except ImportError:
    html = None


class People(list):
    def new(self):
        entry = SimpleNamespace()
        self.append(entry)
        return entry


class TVCredits(unittest.TestCase):
    def setUp(self):
        self.agent = agent_scope()
        source = (Path(__file__).parents[1] / "Contents/Code/__init__.py").read_text()
        exec(source[source.index("def daumTVPerson("):source.index("def updateDaumTV(")], self.agent)
        self.agent["originalImageUrlFromCdnUrl"] = lambda url: "https:" + url

    @unittest.skipUnless(html, "Install lxml to exercise the Plex XPath selectors")
    def test_cast_and_crew_markup(self):
        def row(title, contents, photo=""):
            return html.fromstring(f"""
                <li><div class="item-thumb">{photo}</div>
                <div class="item-title">{title}</div>
                <div class="item-contents">{contents}</div></li>""")

        actor = row('<strong><a>전종서</a></strong>', '<span>출연</span>',
                    '<img data-original-src="//img.example/actor">')
        named = row('<strong><a><span>우희</span><span>역</span></a></strong>', '<p><a>전종서</a></p>')
        self.assertEqual(self.agent["daumTVCast"](actor), dict(name="전종서", photo="https://img.example/actor"))
        self.assertEqual(self.agent["daumTVCast"](named), dict(name="전종서", role="우희"))
        director = row('<strong><a>정세교</a></strong>', '<span>연출</span>')
        writer = row('<span>이병학</span>', '<span>극본</span>')
        self.assertEqual(self.agent["daumTVCrew"](director), ("directors", dict(name="정세교")))
        self.assertEqual(self.agent["daumTVCrew"](writer), ("writers", dict(name="이병학")))

    def test_cast_without_character_keeps_name_and_optional_photo(self):
        row = Mock()
        row.xpath.side_effect = [[], "출연", "전종서", "//img.example/photo"]
        people = People()
        self.agent["setTVPeople"](people, [self.agent["daumTVCast"](row)])
        self.assertEqual(vars(people[0]), dict(name="전종서", photo="https://img.example/photo"))
        row.xpath.side_effect = [[], "출연", "김무열", ""]
        self.assertEqual(self.agent["daumTVCast"](row), dict(name="김무열"))

    def test_character_and_missing_name(self):
        row = Mock()
        row.xpath.side_effect = [[" 인물 ", "역"], "배우", "thumb_noimg"]
        self.assertEqual(self.agent["daumTVCast"](row), dict(name="배우", role="인물"))
        row.xpath.side_effect = [[], "출연", ""]
        self.assertIsNone(self.agent["daumTVCast"](row))

    def test_crew_only_on_matching_local_episodes(self):
        crew = dict(directors=[], writers=[], producers=[])
        for job, name, photo in [("연출", "정세교", "//img.example/director"),
                                 ("극본", "이병학", "thumb_noimg"), ("제작", "제작자", "")]:
            row = Mock()
            row.xpath.side_effect = [job, name, photo]
            field, person = self.agent["daumTVCrew"](row)
            crew[field].append(person)

        def episode():
            return SimpleNamespace(directors=People(), writers=People(), producers=People())

        first, second, other = episode(), episode(), episode()
        show = SimpleNamespace(seasons={"1": SimpleNamespace(episodes={"1": other}),
                                        "2": SimpleNamespace(episodes={0: other, 1: first, 2: second})})
        apply = self.agent["setTVSeasonCrew"]
        apply(show, show, None, crew)
        self.assertFalse(first.directors)
        apply(show, show, "2", crew)
        for ep in (first, second):
            self.assertEqual(vars(ep.directors[0]), dict(name="정세교", photo="https://img.example/director"))
            self.assertEqual(vars(ep.writers[0]), dict(name="이병학"))
            self.assertEqual(ep.producers[0].name, "제작자")
        self.assertFalse(other.directors)
        self.agent["setTVEpisodeCrew"](first, {"writers": []})
        self.assertEqual(first.writers[0].name, "이병학")
