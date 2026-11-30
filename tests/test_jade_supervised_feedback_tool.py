"""Natural owner feedback via the actual runtime action; no provider calls."""
import json
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.cognitive_identity import CognitiveIdentity
from src.jade_runtime.cognitive_feedback import supervised_pace
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.orchestrator import Runtime
from src.jade_runtime.runtime_actions import RuntimeActions, RUNTIME_TOOL, RUNTIME_PROMPT

OWNER = ("microphone", "goldaj")
DISCORD = ("discord", "123456789012345")
TWITCH = ("twitch", "23456789")


def args(operation="feedback_set", target="concision.technique", value="detaillee"):
    return json.dumps({"operation": operation, "target": target, "value": value, "offset": 0})


class FeedbackToolTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "memory.sqlite3"
        self.store = MemoryStore(self.path)
        self.store.enable(OWNER)
        for key in (DISCORD, TWITCH):
            self.store.enable(key)
            self.assertTrue(self.store.complete_link(key, self.store.begin_link(OWNER, target=key)))
        self.identity = CognitiveIdentity(self.store, "Jade.")
        self.actions = RuntimeActions(self.store, identity=self.identity)

    def incoming(self, text, mid="one", **kwargs):
        kwargs.setdefault("force_reply", True)
        return Incoming("mobile", "Goldaj", text, message_id=mid, **kwargs)

    async def test_real_model_action_from_natural_owner_request_and_restart(self):
        calls = []
        class Backend:
            async def complete(self, messages):
                return "[INTENT:neutral] Oui."
            async def complete_with_tools(self, messages, action):
                self.messages = messages
                result = await action.runtime_action(args())
                calls.append(result)
                return "[INTENT:neutral] Correction enregistrée."
        backend = Backend()
        memory = MemoryService(self.store, backend)
        dialogue = Dialogue(backend, "Jade.", identity=self.identity)
        runtime = Runtime(dialogue, lambda _: None, memory_service=memory)
        runtime.runtime_actions = self.actions
        try:
            incoming = self.incoming("Jade, ajoute dans ton apprentissage supervisé que je préfère que tu détailles tes réponses de programmation.")
            prepared = await runtime.prepare_turn(incoming)
            self.assertIsNone(prepared.command_reply)
            self.assertIsNotNone(prepared.runtime_action)
            reply = await dialogue.respond(incoming, **prepared.dialogue_arguments())
            self.assertEqual(calls[0]["status"], "enregistré")
            self.assertEqual(reply.identity_revision, calls[0]["revision"])
            self.assertIn("feedback_set", backend.messages[0]["content"])
            self.assertIn("sujets techniques", self.identity.snapshot().style_prompt)
            reopened = CognitiveIdentity(MemoryStore(self.path), "Jade.")
            self.assertEqual(reopened.snapshot().rules, self.identity.snapshot().rules)
            self.assertEqual(reopened.snapshot().version, reply.identity_revision)
        finally:
            await memory.close()

    async def test_fuzzy_request_is_applied_immediately_and_can_be_reversed(self):
        incoming = self.incoming("Je préfère généralement les réponses fouillées sur le code.")
        tool = self.actions.for_turn(incoming)
        result = await tool(args())
        self.assertEqual(result["status"], "enregistré")
        self.assertTrue(result["changed"])
        self.assertIn("sujets techniques", self.identity.snapshot().style_prompt)
        self.assertFalse((await tool(args()))["changed"])
        self.assertEqual(len(self.identity.snapshot().rules), 1)
        self.assertIsNone(self.identity.feedback(self.incoming("oui", "yes")))
        result = await self.actions.for_turn(self.incoming("Finalement, fais des phrases plus courtes sur le code.", "change"))(
            args(target="concision.technique", value="courte"))
        self.assertEqual(result["status"], "enregistré")
        self.assertIn("phrases courtes", self.identity.snapshot().style_prompt)
        result = await self.actions.for_turn(self.incoming("Ce n'est pas ce que je voulais, reviens en arrière.", "undo"))(
            args("feedback_undo", "concision.technique", ""))
        self.assertEqual(result["status"], "enregistré")
        self.assertEqual(self.identity.snapshot().rules[0][3], "detaillee")

    async def test_natural_direct_write_all_verified_sources_and_denial_after_unlink(self):
        text = "Jade, ajoute à ton apprentissage supervisé que je veux un ton direct."
        sources = (
            self.incoming(text, "phone"),
            Incoming("microphone", "Goldaj", text, message_id="pc"),
            Incoming("discord", "Alias", text, account_id=DISCORD[1], channel="public", message_id="chat"),
            Incoming("discord", "Alias", text, account_id=DISCORD[1], channel="dm", private_channel=True, message_id="dm"),
            Incoming("discord_voice", "Alias", text, speaker_id=int(DISCORD[1]),
                     voice_session_id="a"*32, channel="700", message_id="voice"),
            Incoming("twitch", "Alias", text, account_id=TWITCH[1], channel="channel", message_id="twitch"),
        )
        for index, source in enumerate(sources):
            value = "direct" if index % 2 == 0 else "doux"
            source = replace(source, text=text.replace("ton direct", "ton " + value))
            result = await self.actions.for_turn(source)(args(target="ton.global", value=value))
            self.assertEqual(result["status"], "enregistré", source.platform)
        bad = replace(sources[2], account_id="999", author="Goldaj", message_id="spoof")
        self.assertEqual((await self.actions.for_turn(bad)(args()))["reason"], "owner_not_verified")
        self.assertTrue(self.store.unlink(DISCORD))
        self.assertEqual((await self.actions.for_turn(sources[4])(args()))["reason"], "owner_not_verified")

    async def test_invalid_fields_and_authority_and_multiple_distinct_rules(self):
        incoming = self.incoming("Je veux que tu parles vite avec des phrases concises.", "two-rules")
        action = self.actions.for_turn(incoming)
        self.assertEqual((await action(args(target="permissions.global", value="admin")))["status"], "refusé")
        self.assertEqual((await action(args(target="debit.global", value="rapide")))["status"], "enregistré")
        self.assertEqual((await action(args(target="concision.global", value="courte")))["status"], "enregistré")
        self.assertFalse((await action(args(target="debit.global", value="lent")))["changed"])
        self.assertEqual(supervised_pace(self.identity.snapshot().rules), "rapide")
        self.assertEqual(len(self.identity.snapshot().rules), 2)
        self.assertEqual((await self.actions.for_turn(incoming)(args(target="debit.technique", value="rapide")))["status"], "refusé")
        self.assertIn("feedback_set", RUNTIME_TOOL["function"]["parameters"]["properties"]["operation"]["enum"])
        self.assertIn("TU PEUX ÉCRIRE", RUNTIME_PROMPT)
        self.assertIn("debit=lent/normal/rapide", RUNTIME_PROMPT)

    async def test_undo_and_forget_without_confirmation(self):
        self.identity.feedback(self.incoming("Désormais, sois plus concise.", "set"))
        result = await self.actions.for_turn(self.incoming("Retire ma préférence de longueur.", "undo"))(
            args("feedback_undo", "concision.global", ""))
        self.assertEqual(result["status"], "enregistré")
        self.assertFalse(self.identity.snapshot().rules)
        self.identity.feedback(self.incoming("Désormais, sois plus détaillée.", "set2"))
        result = await self.actions.for_turn(self.incoming("Efface définitivement mon réglage de longueur.", "forget"))(
            args("feedback_forget", "concision.global", ""))
        self.assertEqual(result["status"], "enregistré")
        self.assertFalse(self.identity.snapshot().rules)
        with self.store.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM cognitive_rules WHERE rule_key='concision'").fetchone()[0], 0)

    async def test_voice_turn_counters_can_restart_in_new_session(self):
        first = Incoming("discord_voice", "Alias", "Parle plus vite tout le temps.",
                         channel="700", speaker_id=int(DISCORD[1]), voice_session_id="a"*32,
                         message_id="discord-voice-1")
        self.assertEqual((await self.actions.for_turn(first)(args(target="debit.global", value="rapide")))["status"], "enregistré")
        second = replace(first, text="Ralentis pour les prochaines conversations.", voice_session_id="b"*32)
        self.assertEqual((await self.actions.for_turn(second)(args(target="debit.global", value="lent")))["status"], "enregistré")
        self.assertEqual(supervised_pace(self.identity.snapshot().rules), "lent")

    async def test_validity_callback_can_require_owning_event_loop(self):
        import asyncio
        loop = asyncio.get_running_loop()
        valid = lambda: asyncio.get_running_loop() is loop
        incoming = self.incoming("Jade, ajoute à ton apprentissage supervisé que je préfère un ton direct.",
                                 "loop-tool")
        result = await self.actions.for_turn(incoming, valid=valid)(
            args(target="ton.global", value="direct"))
        self.assertEqual(result["status"], "enregistré")
        result, _ = self.identity.feedback(self.incoming("Désormais, sois plus concise.", "loop-command"),
                                          valid=valid)
        self.assertTrue(result.changed)


    async def test_recognisable_natural_phrase_still_goes_to_llm_when_tools_connected(self):
        class Backend:
            async def complete(self, messages):
                return "[INTENT:neutral] Oui."
            async def complete_with_tools(self, messages, action):
                self.result = await action.runtime_action(args(target="concision.global", value="courte"))
                return "[INTENT:neutral] Correction enregistrée."
        backend = Backend()
        memory = MemoryService(self.store, backend)
        dialogue = Dialogue(backend, "Jade.", identity=self.identity)
        runtime = Runtime(dialogue, lambda _: None, memory_service=memory)
        runtime.runtime_actions = self.actions
        try:
            incoming = self.incoming("Désormais, sois plus concise.", "natural")
            prepared = await runtime.prepare_turn(incoming)
            self.assertIsNone(prepared.command_reply)
            self.assertFalse(self.identity.snapshot().rules)
            await dialogue.respond(incoming, **prepared.dialogue_arguments())
            self.assertEqual(backend.result["status"], "enregistré")
            read = await self.actions.for_turn(incoming)(args("capabilities", "", ""))
            feedback = next(a for a in read["actions"] if a["id"] == "feedback_set")
            self.assertEqual(feedback["approval_mode"], "current_verified_owner_request")
            self.assertFalse(feedback["additional_confirmation_required"])
            explicit = await runtime.prepare_turn(self.incoming("!jade-correction effacer concision", "technical"))
            self.assertIsNotNone(explicit.command_reply)
            self.assertFalse(self.identity.snapshot().rules)
        finally:
            await memory.close()
