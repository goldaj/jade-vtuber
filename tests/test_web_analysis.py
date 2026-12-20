"""Exhaustive reading, independently pinned sources and PDF interoperability."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from src.jade_runtime.config import Settings
from src.jade_runtime.documents import _pdf
from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.web_reader.extract import Document
from src.jade_runtime.web_reader.service import Reader
from src.jade_runtime.web_reader.transport import Resource


class AnalysisTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.reader = Reader(self.root / "pages.sqlite3")
        self.addAsyncCleanup(self.reader.close)

    async def call(self, operation, *, model=None, **args):
        return await self.reader.execute("fil", "jade_web_" + operation, json.dumps(args), review=model)

    async def test_pdf_retains_accents_and_page_positions(self):
        text = "Lumière à l’aube, 12 €.\n" * 100 + "Annexe finale."
        self.reader.fetch = lambda url, **kwargs: Resource(url, _pdf(text), "application/pdf")
        first = await self.call("open", url="https://example.test/guide.pdf", mode="auto")
        self.assertEqual(first["status"], "ok", first)
        self.assertEqual(first["pages_pdf"], 3)
        self.assertIn("Lumière à l’aube, 12 €.", first["texte"])
        outline = await self.call("outline", ref=first["ref"], offset=0)
        self.assertEqual(len(outline["titres"]), 3)
        part = await self.call("read", ref=first["ref"], offset=outline["titres"][2][0])
        self.assertTrue(part["texte"].startswith("Page 3"))
        self.assertIn("Annexe finale", part["texte"])

    async def test_resumes_only_confirmed_pieces_and_keeps_source_gaps(self):
        doc = Document("https://example.test/a", "Guide", "partie 1\n"*9700 + "FIN",
                       gaps=["Page 2 indisponible"])
        ref = self.reader.store.put("fil", doc).ref
        received = []

        async def review(question, previous, passage, start, end):
            self.assertEqual("".join(received), doc.text[:start])
            self.assertEqual(passage, doc.text[start:end])
            self.assertEqual(previous, str(start) if start else "")
            if len(received) == 1 and not interrupted.is_set():
                interrupted.set()
                raise TimeoutError
            received.append(passage)
            return str(end)

        interrupted = asyncio.Event()
        async def run():
            return await self.call("review", ref=ref, question="Quel bilan ?", model=review)
        result = await run()
        self.assertIn("interrompue", result["suite"])
        self.assertFalse(result["intégralité_du_texte_analysée"])
        self.assertEqual(len(received), 1)
        for _ in range(5):
            if not result["reste"]:
                break
            result = await run()
        self.assertEqual("".join(received), doc.text)
        self.assertTrue(result["intégralité_du_texte_analysée"])
        self.assertEqual(result["limites"], doc.gaps)
        again = await run()
        self.assertEqual(again["synthèse_cumulative"], str(len(doc.text)))
        self.assertEqual("".join(received), doc.text)

    async def test_study_calls_the_same_model_with_a_separate_tool_free_budget(self):
        calls = []

        async def create(**kwargs):
            calls.append(kwargs)
            return {"status": "completed", "output_text": "Dernier chapitre lu.", "output": []}

        backend = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)), Settings())
        doc = Document("https://example.test/a", "Guide", "A"*29000 + "FIN")
        ref = self.reader.store.put("fil", doc).ref
        result = await self.call("review", ref=ref, question="Analyse.", model=backend._review_web_segment)
        self.assertEqual(result["reste"], 0, result)
        self.assertGreater(len(calls), 1)
        self.assertTrue(all(not call.get("tools") and not call["store"] for call in calls))
        self.assertIn("FIN", calls[-1]["input"][1]["content"])

    async def test_compare_does_not_invent_independent_sources(self):
        refs = [self.reader.store.put("fil", Document(url, "Météo", text)).ref for url, text in (
            ("https://example.test/w", "vent 13"), ("https://other.test/w", "vent 15"))]
        evidence = await self.call("compare", refs=",".join(refs), query="vent")
        self.assertEqual([s["extraits"][0]["texte"] for s in evidence["sources"]],
                         ["vent 13", "vent 15"])
        repeated = await self.call("compare", refs=refs[0]+","+refs[0], query="vent")
        self.assertNotEqual(repeated["status"], "ok")

    async def test_github_alias_also_selects_the_owner_for_public_repos(self):
        def fixture(url, **kwargs):
            self.assertTrue(url.startswith("https://api.github.com/users/goldaj/repos?"))
            return Resource(url, b'[{"full_name":"goldaj/jade-vtuber","default_branch":"main"}]',
                            "application/json")
        self.reader.fetch = fixture
        document = await self.call("repository", action="repos", repo="jade", revision="", path="", base="")
        self.assertIn("goldaj/jade-vtuber", document["texte"])

    async def test_github_pins_before_reading_and_retains_truncation(self):
        sha, tree = "a"*40, "b"*40
        urls = []

        def fixture(url, **kwargs):
            urls.append(url)
            if "/commits?" in url:
                data = [{"sha": sha, "commit": {"tree": {"sha": tree}}}]
            elif "/git/trees/" in url:
                data = {"truncated": True, "tree": [{"path": "app.py", "type": "blob", "size": 20}]}
            elif "raw.githubusercontent.com" in url:
                return Resource(url, b"def entry():\n    return 'here'\n", "text/plain")
            else:
                raise AssertionError
            return Resource(url, json.dumps(data).encode(), "application/json")

        self.reader.fetch = fixture
        index = await self.call("repository", action="tree", repo="jade", revision="", path="", base="")
        self.assertIn("sha=develop", urls[0])
        self.assertIn(tree, urls[1])
        self.assertEqual(index["révision"], sha)
        self.assertTrue(index["limites"])
        file = await self.call("repository", action="file", repo="jade",
                               revision=index["révision"], path="app.py", base="")
        self.assertEqual(len(urls), 3)
        self.assertIn("/"+sha+"/app.py", urls[-1])
        self.assertEqual(file["révision"], sha)
        self.assertIn("def entry()", file["texte"])
        invalid = await self.call("repository", action="file", repo="jade",
                                  revision=sha, path="../app.py", base="")
        self.assertNotEqual(invalid["status"], "ok")
        self.assertEqual(len(urls), 3)
