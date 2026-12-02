"""Offline regression tests for Jade's session diagnostics."""
from __future__ import annotations

import asyncio
import json
import logging

from src.jade_runtime import session_logging, turn_logging
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming, Reply


def test_private_session_file_and_conversation_console(tmp_path, capsys, monkeypatch):
    root = logging.getLogger()
    previous_handlers = list(root.handlers)
    previous_level = root.level
    monkeypatch.setattr(session_logging, "_SESSION_FILE", None)
    try:
        path = session_logging.start_session_logging(tmp_path)
        assert path.exists()
        assert path == session_logging.start_session_logging(tmp_path)
        source = Incoming(
            "mobile", "Goldaj", "Jade, ceci contient " + "sk-" + "abcdefghijklmnopqrstuvwxyz",
            channel="private", force_reply=True)
        token = session_logging.bind_turn(17, source)
        try:
            turn_logging.record_input(17, source)
            raw = "[INTENT:playful] Salut Jade.\n" + "Réponse longue. " * 300
            session_logging.event("llm_raw", raw_output=raw)
            from src.jade_runtime.responses_chat import _log_raw_response
            _log_raw_response("responses.complete", {
                "status": "incomplete", "output": [
                    {"type": "message", "content": [{"text": raw}]},
                    {"type": "function_call", "name": "jade_test",
                     "arguments": '{"password":"synthetic-private-value"}'},
                ], "client_secret": "fixture-client-secret",
                "usage": {"output_tokens": 400},
            })
            session_logging.event("live_diagnostics_started", source_platform="mobile",
                                  live_session="live-fixture")
            session_logging.event("live_transcript_delta", role="user",
                                  input_text="Bonjour Live !", phase="progress")
            session_logging.event("live_intent_selected", intent="excited",
                                  intent_tag="[INTENT:excited]", intent_origin="native_classifier")
            session_logging.event("live_intent_unavailable", intent_origin="mobile_llm", turn_id="face-2")
            session_logging.event("sqlite_commit", hidden_fixture="not-for-console")
            turn_logging.record_reply(17, Reply(source, "Bonjour", intent="playful"),
                                      ("mobile_text",))
            turn_logging.record_delivery(17, "handoff_completed",
                                         destinations=("mobile_text",))
        finally:
            session_logging.reset_turn(token)
        for handler in root.handlers:
            handler.flush()
        text = path.read_text(encoding="utf-8")
        stderr = capsys.readouterr().err
        assert "input_selected" in text
        assert "llm_raw" in text
        assert "reply_planned" in text
        assert "delivery_outcome" in text
        assert "abcdefghijklmnopqrstuvwxyz" not in text
        assert "[SECRET MASQUÉ]" in text
        assert "input_selected" in stderr
        assert "llm_raw" in stderr
        assert "ceci contient" in stderr
        assert "not-for-console" not in stderr
        for output in (text, stderr):
            assert "abcdefghijklmnopqrstuvwxyz" not in output
            assert "synthetic-private-value" not in output
            assert "fixture-client-secret" not in output
            payloads = [json.loads(line.split(" jade.audit ", 1)[1])
                        for line in output.splitlines() if " jade.audit " in line]
            incoming = next(item for item in payloads if item["event"] == "input_selected")
            assert "ceci contient" in incoming["input_text"]
            assert incoming["source_author"] == "Goldaj"
            assert incoming["source_channel"] == "private"
            assert incoming["source_is_private"] is True
            assert next(item for item in payloads if item["event"] == "llm_raw")["raw_output"] == raw
            provider = next(item for item in payloads if item["event"] == "openai_raw_response")
            assert provider["response"]["status"] == "incomplete"
            assert provider["response"]["output"][0]["content"][0]["text"] == raw
            assert provider["response"]["usage"]["output_tokens"] == 400
            assert provider["response"]["client_secret"] == "[SECRET MASQUÉ]"
            assert next(item for item in payloads if item["event"] == "live_diagnostics_started")
            assert next(item for item in payloads if item["event"] == "live_transcript_delta")["input_text"] == "Bonjour Live !"
            intent = next(item for item in payloads if item["event"] == "live_intent_selected")
            assert intent["intent_tag"] == "[INTENT:excited]"
            assert intent["intent_origin"] == "native_classifier"
            unavailable = next(item for item in payloads if item["event"] == "live_intent_unavailable")
            assert unavailable["turn_id"] == "face-2" and "intent_tag" not in unavailable
    finally:
        for handler in list(root.handlers):
            if handler not in previous_handlers:
                root.removeHandler(handler)
                handler.close()
        root.setLevel(previous_level)


def test_sqlite_commits_are_traced_without_sql_or_values(tmp_path, monkeypatch):
    from src.jade_runtime import memory_store
    events = []
    monkeypatch.setattr(memory_store, "event",
                        lambda name, **fields: events.append((name, fields)))
    store = MemoryStore(tmp_path / "jade-memory.sqlite3")
    store.enable(("microphone", "goldaj"))
    commits = [fields for name, fields in events if name == "sqlite_commit"]
    assert commits
    assert any(field["changed_rows"] >= 2 for field in commits)
    assert any(item["table"] == "identities"
               for field in commits for item in field["statements"])
    assert all("goldaj" not in str(field) for field in commits)


def test_raw_llm_text_is_recorded_before_intent_cleanup(monkeypatch):
    from src.jade_runtime import dialogue as dialogue_module
    events = []
    monkeypatch.setattr(dialogue_module, "event",
                        lambda name, **fields: events.append((name, fields)))

    class FakeBackend:
        async def complete(self, messages):
            return "[INTENT:playful] Bonjour à tous."

    source = Incoming("mobile", "Goldaj", "Jade, bonjour", force_reply=True)
    response = asyncio.run(Dialogue(FakeBackend(), "Prompt système").respond(source))
    assert response.text == "Bonjour à tous."
    assert any(name == "llm_raw" and "[INTENT:playful]" in fields["raw_output"]
               for name, fields in events)


def test_raw_stream_is_recorded_even_when_it_raises(monkeypatch):
    from src.jade_runtime import dialogue as dialogue_module
    events = []
    monkeypatch.setattr(dialogue_module, "event",
                        lambda name, **fields: events.append((name, fields)))

    class BrokenBackend:
        async def complete_stream(self, messages):
            yield "[INTENT:playful] Début."
            raise RuntimeError("transmission interrompue")

    async def deliver(sentence):
        return None

    source = Incoming("discord_voice", "Speaker", "Salut Jade",
                      force_reply=True)
    async def scenario():
        try:
            await Dialogue(BrokenBackend(), "Prompt système").respond(
                source, on_sentence=deliver)
        except RuntimeError:
            return
        raise AssertionError("A broken stream must propagate")

    asyncio.run(scenario())
    assert any(name == "llm_raw" and "[INTENT:playful]" in fields["raw_output"]
               for name, fields in events)
