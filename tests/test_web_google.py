"""Google result cards, continuation, provider fallback and public link handling."""
import asyncio
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, Mock, patch

from src.jade_runtime.config import Settings
from src.jade_runtime.messages import Incoming
from src.jade_runtime.web_reader.google import Google, Verification, _document, _RESULTS, _visit, search_query
from src.jade_runtime.web_reader.tools import menu
from src.jade_runtime.web_reader.transport import ReadError
from src.jade_runtime.web_search import SearchResponse, SearchHit, build_web_search_service

QUERY = "unité à convertir"
ARGS = json.dumps({"query": QUERY, "reason": "Comparer les mesures"})
SOURCE = "https://example.org/aide"
WIDGET = {"blocks": ["Réponse directe\n3,5 km\n" + "Extrait\n"*940 + "Dernier article"], "values": [],
          "links": [{"primary": False, "href": "https://www.google.com/search?q=autre",
                     "label": "Autre recherche", "snippet": ""},
                    {"primary": True, "href": "https://www.google.com/url?q=https%3A%2F%2Fexample.org%2Faide",
                     "label": "Article d’origine", "snippet": "La mesure en détail."},
                    {"primary": True, "href": SOURCE, "label": "Doublon", "snippet": ""}]}


class GoogleTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.incoming = Incoming("mobile", "Alice", QUERY, channel="A")
        self.service = build_web_search_service(Settings(web_enabled=True, web_reader_enabled=True,
            web_provider="searxng", searxng_url="http://127.0.0.1:8888", web_log_dir=str(self.root)))
        self.addAsyncCleanup(self.service.close)
        self.google = self.service.reader.google
        self.service.provider.search = AsyncMock(return_value=SearchResponse((
            SearchHit("Secours", SOURCE, "Autre résultat."),), credits=0))

    async def test_result_page_is_in_the_same_thread_and_is_not_a_source_visit(self):
        doc = _document(QUERY, WIDGET)
        self.assertEqual(search_query(doc.url), QUERY)
        self.assertFalse(search_query("https://example.org/search?q=test"))
        self.assertFalse(search_query("https://www.google.com/search?q=test&tbm=vid"))
        action = self.service.for_turn(self.incoming, 1)
        with patch.object(self.google, "read", return_value=doc) as fetch:
            result = await action(ARGS)
            again = await action(ARGS)
            self.assertTrue(again["reused"])
            self.assertEqual(fetch.await_count, 1)
            self.assertEqual((result["provider"], result["credits"]), ("google", 0))
            self.assertEqual([x["url"] for x in result["results"]], [SOURCE])
            page = result["page"]
            self.assertIn("3,5 km", page["texte"])
            self.assertEqual(len(result["results"]), 1)
            self.assertNotIn("Dernier article", page["texte"])
            tools = menu([{"type": "function_call", "name": "jade_web_search"}])
            self.assertIn("jade_web_read", {t["name"] for t in tools})
            args = json.dumps({"ref": page["ref"], "offset": page["next_offset"]})
            later = await action.reader(args, name="jade_web_read")
            self.assertIn("Dernier article", later["texte"])
            other = self.service.for_turn(Incoming("mobile", "Alice", QUERY, channel="B"), 2)
            self.assertNotEqual((await other.reader(args, name="jade_web_read"))["status"], "ok")
            await self.service.for_turn(self.incoming, 3)(ARGS)
            self.assertEqual(fetch.await_count, 2)
            self.service.provider.search.assert_not_awaited()

    async def test_no_retry_loop_when_google_requests_human_verification(self):
        with patch.object(self.google, "_read", side_effect=Verification()) as read:
            for i in range(2):
                result = await self.service.for_turn(self.incoming, i)(ARGS)
                self.assertEqual(result["provider"], "searxng")
                self.assertIn("vérification humaine", result["repli"])
                self.assertNotIn("page", result)
            read.assert_awaited_once()
        restarted = Google(self.root)
        with patch.object(restarted, "_read", return_value=_document(QUERY, WIDGET)) as read:
            with self.assertRaises(Verification):
                await restarted.read(QUERY)
            read.assert_not_awaited()
            await restarted.read(QUERY, interactive=True)
            self.assertFalse(restarted.paused.exists())
        self.assertEqual(self.service.provider.search.await_count, 2)

    async def test_rate_limit_is_not_a_valid_result_or_a_permanent_challenge(self):
        page = Mock(url="https://www.google.com/search?q=test")
        page.goto = AsyncMock(return_value=Mock(status=429))
        page.wait_for_timeout = AsyncMock()
        page.locator.return_value.count = AsyncMock(return_value=0)
        with self.assertRaisesRegex(ReadError, "limite les recherches"):
            await _visit(page, QUERY)
        page.url = "https://www.google.com/sorry/index"
        with self.assertRaises(Verification):
            await _visit(page, QUERY)

    async def test_verification_is_visible_even_if_fallback_is_offline(self):
        self.service.provider.search.side_effect = TimeoutError()
        with patch.object(self.google, "_read", side_effect=Verification()):
            result = await self.service.for_turn(self.incoming, 1)(ARGS)
        self.assertEqual(result["status"], "indisponible")
        self.assertIn("vérification humaine", result["repli"])
        lines = self.service.journal.path.read_text("utf-8").splitlines()
        events = [e for e in map(json.loads, lines) if e.get("search_id") == result["search_id"]]
        self.assertEqual([(e["status"], e["provider"]) for e in events], [
            ("started", "google"), ("fallback", "searxng"), ("failed", "searxng")])
        self.assertEqual(events[-1]["repli"], result["repli"])

    async def test_unavailable_or_cancelled_browser(self):
        with patch.object(self.google, "_read", side_effect=TimeoutError()):
            result = await self.service.for_turn(self.incoming, 1)(ARGS)
            self.assertIn("indisponible", result["repli"])
            self.assertIn("Secours", str(result["results"]))
        self.google.retry_after = 0
        with patch.object(self.google, "_read", side_effect=asyncio.CancelledError):
            with self.assertRaises(asyncio.CancelledError):
                await self.service.for_turn(self.incoming, 2)(ARGS)
        self.service.provider.search.assert_awaited_once()
        with self.assertRaises(ReadError):
            await self.google.read("")

    @unittest.skipUnless(os.environ.get("JADE_TEST_BROWSER") == "1", "requires installed Chromium")
    async def test_rendered_answer_above_organic_links_and_current_input_values(self):
        from src.jade_runtime.web_reader.browser import Browser
        browser = Browser()
        self.addAsyncCleanup(browser.close)
        page = await (await browser._start()).new_page()
        await page.set_content("""<main id="rcnt">
          <div>Réponse au-dessus des liens</div><input type="text" aria-label="Mesure">
          <div id="center_col"><a href="https://example.org/aide"><h3>L’article</h3></a>
          <p>Résultat visible.</p><div hidden>Masqué</div></div>
          <aside id="rhs">Panneau de droite</aside></main>
          <script>document.querySelector("input").value = "47,21";</script>""")
        doc = _document(QUERY, await page.evaluate(_RESULTS))
        self.assertIn("Réponse au-dessus", doc.text)
        self.assertIn("Mesure 47,21", doc.text)
        self.assertEqual(doc.text.count("Panneau de droite"), 1)
        self.assertEqual(doc.links[0]["url"], SOURCE)
        self.assertNotIn("Masqué", doc.text)
