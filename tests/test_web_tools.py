"""Local metasearch, opt-in page monitoring, visual reading and shared clients."""
import asyncio
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.jade_runtime.config import Settings
from src.jade_runtime.messages import Incoming
from src.jade_runtime.web_providers.searxng import SearxngProvider
from src.jade_runtime.web_reader.service import Reader
from src.jade_runtime.web_reader.transport import ReadError, Resource
from src.jade_runtime.web_reader.__main__ import call
from src.jade_runtime.web_search import build_web_search_service

URL = "https://example.test/actualites"


class WebTools(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.html = "<p>Réunion lundi 10 heures</p>"
        self.calls = []

        def fixture(url, **kwargs):
            self.calls.append(url)
            if self.html is None:
                raise ReadError("Document indisponible.")
            return Resource(url, self.html.encode())

        self.reader = Reader(self.root/"pages.db", fetcher=fixture)
        self.addAsyncCleanup(self.reader.close)
        self.incoming = Incoming("mobile", "User", "Suis la page.")
        self.action = self.reader.for_turn(self.incoming, 1)

    async def manage(self, action, ref="", minutes=0, caller=None):
        data = {"action": action, "ref": ref, "minutes": minutes}
        return await (caller or self.action)(json.dumps(data), name="jade_web_watch")

    async def test_watch_is_explicit_persistent_scoped_and_quiet_on_errors(self):
        self.assertFalse(self.calls)
        page = await self.action(json.dumps({"url": URL, "mode": "auto"}), name="jade_web_open")
        key = (await self.manage("add", page["ref"], 15))["veille"]
        self.assertEqual((await self.manage("add", page["ref"], 30))["veille"], key)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse((await self.manage("check", key))["modification"])
        self.html = None
        self.assertIsNone((await self.manage("check", key))["modification"])
        self.assertFalse(self.reader.watches.pending)
        self.html = "<p>Réunion mardi 11 heures</p>"
        self.assertTrue((await self.manage("check", key))["modification"])
        other = self.reader.for_turn(Incoming("discord", "Else", "Liste", account_id="234"), 2)
        self.assertFalse((await self.manage("list", caller=other))["veilles"])
        self.assertNotEqual((await self.manage("remove", key, caller=other))["status"], "ok")
        restarted = Reader(self.reader.store.path)
        self.addAsyncCleanup(restarted.close)
        caller = restarted.for_turn(Incoming("microphone", "User", "Quoi de neuf ?"), 3)
        self.assertIn("veille", caller.notice)
        changes = await self.manage("changes", key, caller=caller)
        self.assertIn("Réunion mardi 11 heures", changes["dernières_différences"]["ajouts"])
        self.assertIn("Réunion lundi 10 heures", changes["dernières_différences"]["retraits"])
        self.assertFalse(restarted.watches.pending)
        self.assertEqual((await self.manage("remove", key, caller=caller))["action"], "supprimée")
        self.assertEqual((await self.manage("list", caller=caller))["veilles"], [])

    async def test_watch_preserves_render_mode_and_ignores_a_fallback(self):
        from src.jade_runtime.web_reader.extract import Document, MEDIA
        from src.jade_runtime.web_reader.browser import View

        shown = Document(URL, "Page", "Partie rendue", kind="navigateur", gaps=[MEDIA])
        with patch.object(self.reader.browser, "render", return_value=View(shown)) as render:
            page = await self.action(json.dumps({"url": URL, "mode": "navigateur"}), name="jade_web_open")
            report = await self.manage("add", page["ref"], 15)
            self.assertIn(MEDIA, report["limites"])
            key = report["veille"]
            self.assertFalse((await self.manage("check", key))["modification"])
            self.assertEqual(render.await_count, 2)
            render.side_effect = ReadError("Rendu impossible.")
            self.assertIsNone((await self.manage("check", key))["modification"])
            self.assertFalse(self.reader.watches.pending)
            render.side_effect = None
            shown.text = "Partie mise à jour"
            self.assertTrue((await self.manage("check", key))["modification"])
            diff = (await self.manage("changes", key))["dernières_différences"]
            self.assertEqual(diff["retraits"], ["Partie rendue"])

    async def test_scheduler_fetches_only_after_the_interval_and_stops(self):
        clock = [1000]
        self.reader.store.clock = lambda: clock[0]
        await self.action(json.dumps({"url": URL, "mode": "auto"}), name="jade_web_open")
        await self.manage("add", minutes=15)
        self.html = "<p>Nouvel horaire</p>"
        clock[0] += 901
        self.reader.watches.start()
        async with asyncio.timeout(12):
            while not self.reader.watches.pending:
                await asyncio.sleep(.05)
        await self.reader.close()
        self.assertIsNone(self.reader.watches.runner)
        self.assertEqual(len(self.calls), 2)

    async def test_local_metasearch_replaces_only_the_search_provider(self):
        cfg = Settings(web_enabled=True, web_provider="searxng", web_reader_enabled=True,
                       web_google_enabled=False, searxng_url="http://127.0.0.1:8888", web_log_dir=str(self.root))
        cfg.validate()
        service = build_web_search_service(cfg)
        self.addAsyncCleanup(service.close)
        with patch.object(SearxngProvider, "_http", return_value={"results": [
            {"title": "first", "url": URL, "content": "extrait"},
            {"title": "second", "url": URL, "content": "doublon"},
            {"url": "file:///x", "content": "refusé"}]}):
            invoke = service.for_turn(self.incoming, 2)
            result = await invoke(json.dumps({"query": "agenda", "reason": "actualité"}))
        self.assertEqual(result["provider"], "searxng")
        self.assertEqual(result["credits"], 0)
        self.assertEqual([e["url"] for e in result["results"]], [URL])
        self.assertTrue(callable(invoke.reader))
        with self.assertRaises(ValueError):
            SearxngProvider("https://example.test")

    async def test_cli_no_analysis_api_or_watch(self):
        page = await call(self.reader, "cli", "jade_web_open", {"url": URL, "mode": "auto"})
        self.assertIn("Réunion", page["texte"])
        self.assertEqual((await call(self.reader, "cli", "jade_web_watch", {}))["status"], "refusé")
        self.assertEqual((await call(self.reader, "cli", "jade_web_review", {}))["status"], "refusé")
        self.assertEqual(len(self.calls), 1)

    @unittest.skipUnless(os.environ.get("JADE_TEST_BROWSER") == "1", "requires installed Chromium")
    async def test_browser_reads_svg_labels_without_inventing_data(self):
        self.html = """<html><body><h1>Test visuel</h1>
            <svg width="490" height="230" xmlns="http://www.w3.org/2000/svg"><title>Avril</title>
            <polyline fill="none" stroke="green" stroke-width="4" points="10,180 140,132 250,48 390,18"/>
            <text x="20" y="215" font-size="32">10 jours</text></svg></body></html>"""
        page = await self.action(json.dumps({"url": URL, "mode": "auto"}), name="jade_web_open")
        with patch("src.jade_runtime.web_reader.visual.WindowsImageReader.available", return_value=None):
            data = await self.action(json.dumps({"ref": page["ref"], "scroll": 0, "index": 1}),
                                     name="jade_web_capture")
        self.assertIn("10 jours", data["texte"])
        self.assertIn("Pas des valeurs", data["texte"])
        self.assertIn("OCR local indisponible", data["texte"])
        cached = await self.action(json.dumps({"url": URL, "mode": "auto"}), name="jade_web_open")
        self.assertEqual(cached["ref"], page["ref"])

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "optional local MCP SDK")
    async def test_mcp_stdio_round_trip_without_starting_jade(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "src.jade_runtime.web_reader", "--cache", str(self.root / "mcp"), "mcp"])
        async with stdio_client(params) as (source, sink):
            async with ClientSession(source, sink) as session:
                await session.initialize()
                names = {t.name for t in (await session.list_tools()).tools}
                self.assertIn("jade_web_open", names)
                self.assertIn("jade_web_repository", names)
                self.assertNotIn("jade_web_review", names)
                result = await session.call_tool("jade_web_revisit", {})
                self.assertEqual(json.loads(result.content[0].text)["pages"], [])
                refused = await session.call_tool("jade_web_open", {"url": "file:///x", "mode": "auto"})
                self.assertTrue(refused.isError)
