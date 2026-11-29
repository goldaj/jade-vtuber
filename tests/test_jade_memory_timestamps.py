"""DEV-056: timestamps are evidence, not generated from legacy data."""
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from src.jade_runtime.memory_time import display_timestamp, render_history, known_timestamp
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming

OWNER = ("microphone", "goldaj")

class TimestampTests(unittest.IsolatedAsyncioTestCase):
    async def test_persistence_reload_global_and_classic(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.sqlite3"
            store = MemoryStore(path)
            store.enable(OWNER)
            store.append_conversation_turn(OWNER, "person", source_platform="mobile",
                message_id="test", user_content="Question glacier", assistant_content="Réponse glacier",
                user_observed_at="2026-11-29T12:34:56+01:00",
                assistant_observed_at="2026-11-29T11:35:01+00:00")
            raw = store.recent_conversation_turns(OWNER, "person")
            self.assertEqual(raw[0]["content"], "Question glacier")
            store = MemoryStore(path)
            timed = store.recent_conversation_turns(OWNER, "person", include_timestamps=True)
            self.assertIn("11:34:56+00:00", render_history(timed[0])["content"])
            self.assertIn("11:35:01+00:00", render_history(timed[1])["content"])
            row = store.search_global(query="glacier")["items"][0]
            self.assertEqual(display_timestamp(row["user_observed_at"]), "2026-11-29T11:34:56+00:00")
            class Backend:
                async def complete(self, messages):
                    self.messages = messages
                    return "[INTENT:neutral] Une réponse."
            backend = Backend()
            service = MemoryService(store, backend)
            incoming = Incoming("mobile", "Goldaj", "Glacier ?", force_reply=True)
            context = await service.context_for(incoming)
            self.assertIn("11:34:56+00:00", context)
            dialogue = Dialogue(backend, "Jade.")
            await dialogue.respond(incoming, history_messages=await service.history_for(incoming),
                                   memory_context=context)
            self.assertIn("11:34:56+00:00", str(backend.messages))
            self.assertTrue(all(set(m) == {"role", "content"} for m in backend.messages))
            await service.close()

    async def test_legacy_rows_never_invent_observation_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.sqlite3"
            store = MemoryStore(path)
            store.enable(OWNER)
            store.append_conversation_turn(OWNER, "person", source_platform="mobile",
                message_id="old", user_content="Ancien", assistant_content="Historique")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA user_version=8")
            timed = MemoryStore(path).recent_conversation_turns(OWNER, "person", include_timestamps=True)
            self.assertIn("inconnue", render_history(timed[0])["content"])
            self.assertIsNone(known_timestamp("2026-11-29"))
            self.assertIsNone(known_timestamp("2026-11-29T12:34+01:00"))
            self.assertIsNone(known_timestamp("2026-11-29T12:34:56"))
