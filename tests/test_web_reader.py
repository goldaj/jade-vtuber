"""No provider calls, browser on a synthetic in-memory origin when explicitly enabled."""
import asyncio
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from src.jade_runtime.config import Settings
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming
from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.web_reader.extract import extract
from src.jade_runtime.web_reader.service import Reader
from src.jade_runtime.web_reader.transport import ReadError, Resource, fetch, public_url
from src.jade_runtime.web_search import build_web_search_service, ToolActions

URL = "https://example.test/guide"
HTML = """<html><title>Le guide 🌼</title><article><h1>Début</h1>
<p>Une <b>pièce</b> claire.</p><pre>if x:\n    afficher()</pre>
<table><tr><th>Ville</th><th>Pluie</th></tr><tr><td>Lyon</td><td>12 mm</td></tr></table>
<details><summary>Suite</summary>En annexe</details><a href="/fin">Page 2</a>
<a href="javascript:void(0)">Action</a><script>ne_pas_lire()</script>
</article><aside>Commentaire utile</aside></html>"""


def resource(url=URL, text=HTML, **kwargs):
    return Resource(url, text.encode(), **kwargs)


class ParseTests(unittest.TestCase):
    def test_long_static_shell_can_still_require_javascript(self):
        long_text = "<article>" + ("Sommaire du jour. " * 85) + "</article>"
        self.assertFalse(extract(resource(text=long_text)).dynamic)
        for item in ('<script>fetch("/data")</script>', '<script type="module" src="/app.js"></script>',
                     '<iframe src="/widget"></iframe>', '<meta http-equiv="refresh" content="0;url=/next">'):
            self.assertTrue(extract(resource(text=long_text + item)).dynamic)
        self.assertEqual(public_url(URL + "#/actualite"), URL + "#/actualite")
        self.assertEqual(public_url(URL + "#titre"), URL)

    def test_browser_state_is_not_forwarded_on_http_redirect(self):
        next_url = "https://example.org/article"
        with patch("src.jade_runtime.web_reader.transport._get", side_effect=[
                Resource(URL, b"", status=302, headers={"location": next_url}),
                resource(next_url)]) as get:
            fetch(URL, browser_cookie="test=anonymous", origin="https://example.test")
            self.assertEqual(get.call_args_list[1].args[-2:], (None, None))

    def test_complete_html_with_links_and_tables(self):
        doc = extract(resource())
        self.assertIn("pièce claire", doc.text)
        self.assertIn("Lyon | 12 mm", doc.text)
        self.assertIn("if x:\n    afficher()", doc.text)
        self.assertIn("En annexe", doc.text)
        self.assertIn("Commentaire utile", doc.text)
        self.assertNotIn("ne_pas_lire", doc.text)
        self.assertEqual(doc.links, [{"url": "https://example.test/fin", "label": "Page 2"}])
        self.assertEqual(doc.sections[0], (0, "Début"))
        self.assertEqual(doc.title, "Le guide 🌼")

    def test_large_contiguous_line_remains_readable_and_redacted(self):
        blob = "A" * 150000
        doc = extract(resource(text=blob + "\nWEB_PASSWORD=do-not-show\nFin", mime="text/plain"))
        self.assertEqual(doc.text, blob + "\n[secret masqué]\nFin")

    def test_redirect_validated_before_the_second_connection(self):
        for url in ("file:///x", "https://user:pass@example.org", "https://localhost/",
                    "https://site.test/?api_key=example", "https://site.test:%23"):
            with self.assertRaises(ReadError):
                public_url(url)
        redirect = Resource(URL, b"", status=302, headers={"location": "http://127.0.0.1/"})
        from src.jade_runtime.web_reader.transport import _get
        def redirect_once(url, *args):
            return redirect if url == URL else _get(url, *args)
        with (patch("src.jade_runtime.web_reader.transport._get", side_effect=redirect_once),
              patch("src.jade_runtime.web_reader.transport.urllib3.HTTPConnectionPool") as http):
            with self.assertRaises(ReadError):
                fetch(URL)
            http.assert_not_called()


class ReaderTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.calls = []

        def fixture(url, **kwargs):
            self.calls.append(url)
            if url == URL:
                return resource()
            return resource(url, "Page finale\n" + ("abc " * 3900) + "\nConclusion unique",
                            mime="text/plain")
        self.reader = Reader(self.root / "pages.sqlite3", fetcher=fixture)
        self.addAsyncCleanup(self.reader.close)

    async def invoke(self, name, scope="A", **args):
        return await self.reader.execute(scope, "jade_web_" + name, json.dumps(args))

    async def test_navigation_full_text_coverage_cache_and_expiry(self):
        now = 1000000
        self.reader.store.clock = lambda: now
        page = await self.invoke("open", url=URL, mode="auto")
        self.assertEqual(page["status"], "ok", page)
        ref = page["ref"]
        self.assertEqual(await self.invoke("revisit", scope="B"), {"status": "ok", "pages": []})
        self.assertNotEqual((await self.invoke("read", scope="B", ref=ref, offset=0))["status"], "ok")
        self.assertTrue((await self.invoke("open", url=URL, mode="auto"))["cache"])
        self.assertEqual(len(self.calls), 1)
        links = await self.invoke("links", ref=ref, offset=0)
        self.assertEqual(links["items"][0]["label"], "Page 2")
        part = await self.invoke("navigate", ref=ref, index=0)
        self.assertFalse(part["extraction_entièrement_fournie"])
        result = await self.invoke("find", ref="", query="conclusion", offset=0)
        self.assertGreater(result["items"][0]["offset"], part["next_offset"])
        last = await self.invoke("read", ref="", offset=result["items"][0]["offset"])
        self.assertEqual(last["premier_manquant"], part["next_offset"])
        whole = part["texte"]
        while part["next_offset"] is not None:
            part = await self.invoke("read", ref="", offset=part["next_offset"])
            whole += part["texte"]
        self.assertTrue(part["extraction_entièrement_fournie"])
        self.assertEqual(whole, "Page finale\n" + ("abc " * 3900) + "\nConclusion unique")
        self.assertEqual(len(self.calls), 2)
        now += 86401
        self.assertNotEqual((await self.invoke("read", ref=ref, offset=0))["status"], "ok")
        self.reader.store.purge()
        with self.reader.store.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM pages").fetchone()[0], 0)

    async def test_tavily_not_required_on_any_channel(self):
        settings = Settings(web_reader_enabled=True, web_log_dir=str(self.root))
        settings.validate()
        service = build_web_search_service(settings)
        service.reader = self.reader
        for platform in ("mobile", "discord", "discord_voice", "twitch", "console", "microphone"):
            with self.subTest(platform=platform):
                incoming = Incoming(platform, "Tester", "Lis le guide", force_reply=True)

                class Backend:
                    async def complete_with_tools(inner, messages, action):
                        self.assertIsNone(action.web_search)
                        self.assertIn("jade_web_open", str(messages))
                        response = await action.web_reader(
                            json.dumps({"url": URL, "mode": "auto"}), name="jade_web_open")
                        self.assertIn("En annexe", response["texte"])
                        return "[INTENT:neutral] À Lyon, 12 mm."

                reply = await Dialogue(Backend(), "Tu es Jade.").respond(
                    incoming, web_action=service.for_turn(incoming, 1))
                self.assertIn("12 mm", reply.text)
        self.assertEqual(len(self.calls), 6)

    async def test_reader_journal_records_interrupted_and_failed_calls(self):
        from unittest.mock import AsyncMock, Mock
        journal = self.reader.journal = Mock()
        params = json.dumps({"url": URL, "mode": "auto"})
        for failure, status in ((ReadError("Page indisponible."), "failed"),
                                (asyncio.CancelledError(), "cancelled")):
            with patch.object(self.reader, "run", AsyncMock(side_effect=failure)):
                if status == "failed":
                    result = await self.reader.execute("A", "jade_web_open", params)
                    self.assertNotEqual(result["status"], "ok")
                else:
                    with self.assertRaises(asyncio.CancelledError):
                        await self.reader.execute("A", "jade_web_open", params)
            start, end = (record.args[0] for record in journal.append.call_args_list[-2:])
            self.assertEqual((start["status"], end["status"]), ("started", status))
            self.assertEqual(end["id"], start["id"])

    async def test_long_read_with_all_tools_and_conservative_counter(self):
        from src.jade_runtime.assets import load_prompt
        from src.jade_runtime.context_budget import CURRENT, fits, wire
        from src.jade_runtime.runtime_actions import RuntimeActions
        from src.jade_runtime.web_search import SearchJournal, WebSearchService

        page = "Texte à lire dans cet article. " * 1820 + "Bilan de 443 euros."
        self.reader.fetch = lambda url, **kw: resource(url, page, mime="text/plain")
        service = WebSearchService(SimpleNamespace(name="fixture"),
                                   SearchJournal(self.root / "all-tools.jsonl"))
        service.reader = self.reader
        incoming = Incoming("discord_voice", "Alice", "Lis toute la FAQ et donne-moi le bilan.",
                            force_reply=True, input_modality="voice")
        chunks, rounds = [], []

        async def create(**kw):
            plan = CURRENT.get()
            self.assertTrue(fits(wire(kw), plan.available))
            items = kw["input"]
            if plan.mode == "analysis":
                self.assertNotIn("tools", kw)
                chunks.append(json.loads(items[-1]["content"])["passage"])
                text = "443 euros." if chunks[-1].endswith("euros.") else "Article."
                return dict(status="completed", output_text=text, output=[])
            ids = [row["call_id"] for row in items if row.get("type") == "function_call"]
            self.assertEqual(ids, [row["call_id"] for row in items
                                   if row.get("type") == "function_call_output"])
            self.assertEqual(len(ids), sum(row.get("type") == "reasoning" for row in items))
            if not kw.get("tools"):
                self.assertIn("443 euros", items[-1]["output"])
                return dict(status="completed", output_text="[INTENT:neutral] Bilan de 443 euros.", output=[])
            names = {tool["name"] for tool in kw["tools"]}
            self.assertIn("jade_web_open", names)
            self.assertEqual("jade_web_review" in names, bool(rounds))
            rounds.append(len(names))
            step = len(rounds)
            if step == 1:
                name, args = "open", dict(url=URL, mode="auto")
            elif step < 10:
                name, args = "read", dict(ref="", offset=(step-1)*5500)
            elif step == 10:
                name, args = "find", dict(ref="", query="Bilan", offset=0)
            else:
                name, args = "review", dict(ref="", question="Donne le bilan.")
            return dict(status="completed", output_text="", output=[
                dict(type="reasoning", encrypted_content="x"*800),
                dict(type="function_call", name="jade_web_"+name,
                     call_id="call-"+str(step), arguments=json.dumps(args))])

        async def unused(*args, **kwargs):
            self.fail("unexpected action")

        backend = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)), Settings())
        dialogue = Dialogue(backend, load_prompt(Path(__file__).resolve().parents[1]))
        with patch("src.jade_runtime.context_budget._encoding", None):
            result = await dialogue.respond(incoming, delegated=True,
                memory_action=SimpleNamespace(search=unused, write_enabled=True),
                document_action=SimpleNamespace(allowed=True, owner_verified=True, create_document=unused),
                reminder_action=SimpleNamespace(manage_reminder=unused), runtime_action=unused,
                runtime_note=RuntimeActions().note(incoming),
                web_action=service.for_turn(incoming, 1))
        self.assertIn("443 euros", result.text)
        self.assertEqual(len(rounds), 12)
        self.assertEqual("".join(chunks), page)

    async def test_stream_acknowledgement_does_not_end_the_read(self):
        cfg = Settings(web_reader_enabled=True, web_log_dir=str(self.root))
        service = build_web_search_service(cfg)
        service.reader = self.reader
        action = ToolActions(None, service.for_turn(Incoming("mobile", "User", "Lis"), 1))
        sent = []

        async def create(**kwargs):
            sent.append(kwargs)
            self.assertTrue(kwargs["stream"])
            self.assertIn("jade_web_open", {t["name"] for t in kwargs["tools"]})
            step = len(sent)
            value = ["[INTENT:neutral] Je vérifie.", "", "[INTENT:neutral] 12 mm à Lyon."][step-1]
            output = []
            if step < 3:
                name, args = (("open", {"url": URL, "mode": "auto"}) if step == 1
                              else ("find", {"ref": "", "query": "Lyon", "offset": 0}))
                output = [dict(type="function_call", call_id=f"call-{step}",
                               name="jade_web_" + name, arguments=json.dumps(args))]

            async def stream():
                if value:
                    yield dict(type="response.output_text.delta", delta=value)
                yield dict(type="response.completed",
                           response=dict(status="completed", output_text=value, output=output))
            return stream()

        backend = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)), cfg)
        out = "".join([v async for v in backend.complete_stream_with_tools(
            [{"role": "user", "content": "Vérifie"}], action)])
        self.assertEqual(out, "[INTENT:neutral] Je vérifie. 12 mm à Lyon.")
        self.assertEqual(len(sent), 3)
        self.assertIn("Lyon", sent[-1]["input"][-1]["output"])

    @unittest.skipUnless(os.environ.get("JADE_TEST_BROWSER") == "1", "requires installed Chromium")
    async def test_dynamic_route_delayed_fetch_frame_and_virtual_rows(self):
        # A long navigation shell that the old heuristic considered complete.
        start = "<p>" + "Rubrique " * 120 + """</p><script>
            document.cookie='lecture=anonyme; path=/';
            setTimeout(() => location.replace('/app#/cours'), 100);
        </script>"""
        app = """<p>Table des résultats publiée par la rédaction.</p>
        <div id="liste" style="height:100px;overflow:auto"><div style="height:700px">
            <p role="listitem" id="ligne">Ligne du début</p></div></div>
        <div id="chiffre">En attente</div><iframe src="/encart"></iframe>
        <script>
          liste.onscroll=()=>{ligne.textContent = 'Ligne du bas'};
          setTimeout(async () => {
            const response = await fetch('/donnees');
            chiffre.textContent = location.hash + ' ' + (await response.json()).mesure;
          }, 1650);
        </script>"""
        seen = []

        def dynamic(url, **kw):
            seen.append((url, kw.get("browser_cookie")))
            if url == URL:
                return resource(url, start)
            if url == "https://example.test/app":
                return resource(url, app)
            if url == "https://example.test/donnees":
                return resource(url, '{"mesure":"Valeur courante 721"}', mime="application/json")
            if url == "https://example.test/encart":
                return resource(url, '<p>Tableau du cadre</p><a href="/detail">Description</a>')
            raise AssertionError("unexpected URL")

        self.reader.fetch = self.reader.browser.fetch = dynamic
        page = await self.invoke("open", url=URL, mode="auto")
        self.assertEqual(page["status"], "ok", page)
        self.assertEqual(page["url"], "https://example.test/app#/cours")
        self.assertEqual(page["format"], "navigateur")
        for part in ("#/cours Valeur courante 721", "Ligne du début", "Ligne du bas", "Tableau du cadre"):
            self.assertIn(part, page["texte"])
        self.assertIn(("https://example.test/app", "lecture=anonyme"), seen)
        self.assertEqual(page["cadres_lus"], 1)
        links = await self.invoke("links", ref=page["ref"], offset=0)
        self.assertIn("https://example.test/detail", {item["url"] for item in links["items"]})

    @unittest.skipUnless(os.environ.get("JADE_TEST_BROWSER") == "1", "requires installed Chromium")
    async def test_an_interstitial_is_not_reported_as_a_successful_read(self):
        def denied(url, **kwargs):
            if url == URL:
                return resource(url, '<p>Patientez</p><script>location.replace("/suite")</script>')
            raise ReadError("Accès refusé ou limité par le site (HTTP 429).")

        self.reader.fetch = self.reader.browser.fetch = denied
        page = await self.invoke("open", url=URL, mode="auto")
        self.assertEqual(page["status"], "inaccessible")
        self.assertIn("429", page["reason"])
        self.assertEqual((await self.invoke("revisit"))["pages"], [])

    @unittest.skipUnless(os.environ.get("JADE_TEST_BROWSER") == "1", "requires installed Chromium")
    async def test_actual_chromium_with_lazy_content_and_expiry(self):
        browser = self.reader.browser
        browser.idle = .05
        doc = resource(text="""<p>Bienvenue</p><details><summary>Question</summary>Réponse</details>
            <button onclick="this.outerHTML='<b>Annexe</b>'">Voir plus</button>
            <script>setTimeout(()=>{document.body.insertAdjacentHTML('beforeend',
                '<p>Donnée dynamique du lecteur</p>')},500)</script>""")
        view = await browser.render(doc, expand=True, capture=True)
        self.assertTrue(view.png.startswith(b"\x89PNG"))
        self.assertIn("Annexe", view.document.text)
        self.assertIn("Donnée dynamique", view.document.text)
        self.assertIn("Réponse", view.document.text)
        await asyncio.sleep(.2)
        async with browser.lock:
            self.assertIsNone(browser._browser)
        self.assertEqual(self.calls, [])
