"""DEV-082/ARC-17: reject invalid provider output before success/commit."""
import unittest

from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming
from src.jade_runtime.provider_contracts import AdapterDeclaration
from src.jade_runtime.web_search import SearchHit, SearchResponse, WebSearchService


class RecordingJournal:
    def __init__(self):
        self.records = []

    def append(self, item):
        self.records.append(item)


class ResultProvider:
    name = "fixture"

    def __init__(self, result):
        self.result = result
        self.calls = 0

    async def search(self, query, *, max_results, timeout):
        self.calls += 1
        return self.result


class ProviderOutputTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_chat_is_not_committed_and_can_be_retried(self):
        class Chat:
            jade_contract = AdapterDeclaration("chat")
            result = {"not": "text"}

            async def complete(self, messages):
                return self.result

        chat = Chat()
        dialogue = Dialogue(chat, "Jade.")
        message = Incoming("console", "test", "Bonjour", message_id="one", force_reply=True)
        with self.assertRaisesRegex(ValueError, "invalid response"):
            await dialogue.respond(message)
        self.assertFalse(dialogue.history[message.history_key])
        self.assertFalse(dialogue.seen[message.history_key])
        chat.result = "[INTENT:neutral] Bonjour."
        reply = await dialogue.respond(message)
        self.assertEqual(reply.text, "Bonjour.")
        self.assertEqual(len(dialogue.history[message.history_key]), 2)
        self.assertIsNone(await dialogue.respond(message))

    async def test_invalid_stream_closes_and_never_commits(self):
        class Chat:
            jade_contract = AdapterDeclaration("chat", capabilities=frozenset({"streaming"}))
            closed = False

            async def complete(self, messages):
                raise AssertionError("no second completion")

            async def complete_stream(self, messages):
                try:
                    yield None
                finally:
                    self.closed = True

        chat = Chat()
        dialogue = Dialogue(chat, "Jade.")
        message = Incoming("console", "test", "Bonjour", message_id="stream", force_reply=True)
        sentences = []

        async def receive(sentence):
            sentences.append(sentence)

        with self.assertRaisesRegex(ValueError, "invalid streaming fragment"):
            await dialogue.respond(message, on_sentence=receive)
        self.assertTrue(chat.closed)
        self.assertEqual(sentences, [])
        self.assertFalse(dialogue.history[message.history_key])
        self.assertFalse(dialogue.seen[message.history_key])

    async def test_malformed_search_is_failed_not_successful(self):
        valid = SearchHit("Titre", "https://example.invalid", "Contenu")
        cases = (
            object(),
            SearchResponse([valid]),
            SearchResponse((valid,) * 6),
            SearchResponse((SearchHit("Titre", "file:///private.txt", "Contenu"),)),
            SearchResponse((SearchHit("Titre", "https://secret:token@example.invalid", "Contenu"),)),
            SearchResponse((SearchHit("Titre", "https://example.invalid", 17),)),
            SearchResponse((SearchHit("Titre", "https://example.invalid", "x" * 5001),)),
            SearchResponse((valid,), credits=True),
            SearchResponse((valid,), credits=float("nan")),
            SearchResponse((valid,), credits=-1),
            SearchResponse((valid,), provider_request_id="x" * 151),
        )
        for result in cases:
            with self.subTest(result=type(result).__name__):
                provider = ResultProvider(result)
                journal = RecordingJournal()
                invoke = WebSearchService(provider, journal).for_turn(
                    Incoming("console", "test", "Recherche"), 1)
                outcome = await invoke('{"query":"test","reason":"test"}')
                self.assertEqual(outcome["status"], "indisponible")
                self.assertEqual(outcome["results"], [])
                self.assertEqual(provider.calls, 1)
                self.assertEqual([r["status"] for r in journal.records], ["started", "failed"])
                self.assertNotIn("results", journal.records[-1])

    async def test_valid_and_empty_search_results_are_observed(self):
        for result in (SearchResponse(()),
                       SearchResponse((SearchHit("Titre", "https://example.invalid", "x" * 1000),), credits=1)):
            with self.subTest(count=len(result.results)):
                provider = ResultProvider(result)
                journal = RecordingJournal()
                invoke = WebSearchService(provider, journal).for_turn(
                    Incoming("console", "test", "Recherche"), 1)
                outcome = await invoke('{"query":"test","reason":"test"}')
                self.assertEqual(outcome["status"], "ok")
                self.assertEqual(len(outcome["results"]), len(result.results))
                self.assertEqual([r["status"] for r in journal.records], ["started", "success"])
                if result.results:
                    self.assertEqual(len(outcome["results"][0]["snippet"]), 650)
