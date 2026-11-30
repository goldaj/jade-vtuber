"""Natural owner feedback via the actual runtime action; no provider calls."""
import json
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.cognitive_identity import CognitiveIdentity
from src.jade_runtime.cognitive_feedback import explicit_supervised_set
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

    async def test_fuzzy_request_needs_distinct_human_confirmation_and_cannot_replay(self):
        incoming = self.incoming("Je préfère généralement les réponses fouillées sur le code.")
        tool = self.actions.for_turn(incoming)
        result = await tool(args())
        self.assertEqual(result["status"], "confirmation_requise")
        self.assertFalse(self.identity.snapshot().rules)
        self.assertEqual((await tool(args()))["status"], "confirmation_requise")
        self.assertEqual((await tool(args(target="humour.global", value="plus")))["status"], "refusé")
        self.assertIsNone(self.identity.feedback(self.incoming("oui", "yes")))
        other = Incoming("discord", "Goldaj", "Oui, enregistre cette correction.", message_id="other",
                         account_id="999")
        self.assertIn("authentifié", self.identity.feedback(other)[0].text)
        self.assertFalse(self.identity.snapshot().rules)
        result, rev = self.identity.feedback(self.incoming("Oui, enregistre cette correction.", "confirm"))
        self.assertTrue(result.changed)
        self.assertEqual(rev, self.identity.snapshot().version)
        self.assertFalse(self.identity.feedback(self.incoming("Oui, enregistre cette correction.", "confirm"))[0].changed)
        self.assertEqual((await self.actions.for_turn(incoming)(args()))["status"], "refusé")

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

    async def test_ambiguous_proposal_stale_cancel_and_invalid_fields(self):
        incoming = self.incoming("Peux-tu prendre en compte mon retour sur les exemples ?", "proposal")
        self.assertEqual((await self.actions.for_turn(incoming)(args(target="permissions.global",
                                                                    value="admin")))["status"], "refusé")
        self.assertEqual((await self.actions.for_turn(incoming)(args(target="exemples.global", value="oui")))["status"],
                         "confirmation_requise")
        self.identity.feedback(Incoming("microphone", "Goldaj", "Désormais, sois plus concise.",
                                        message_id="other"))
        result, _ = self.identity.feedback(self.incoming("Oui, applique cette correction.", "confirm"))
        self.assertIn("expiré", result.text)
        self.assertEqual(len(self.identity.snapshot().rules), 1)
        incoming = self.incoming("Je préfère moins de blagues sur le code.", "p2")
        self.assertEqual((await self.actions.for_turn(incoming)(args(target="humour.technique", value="moins")))["status"],
                         "confirmation_requise")
        self.identity.feedback(self.incoming("Non, annule cette proposition.", "cancel"))
        self.assertFalse(self.identity.feedback(self.incoming("Oui, enregistre cette correction.", "c2"))[0].changed)
        self.assertEqual(len(self.identity.snapshot().rules), 1)
        self.assertFalse(explicit_supervised_set("N'ajoute pas à ton apprentissage supervisé que tu dois changer."))
        self.assertFalse(explicit_supervised_set("Il m'a dit : « ajoute dans ton apprentissage supervisé que tu changes »"))
        self.assertFalse(explicit_supervised_set("Enregistre ça dans tes corrections supervisées."))
        self.assertIn("feedback_set", RUNTIME_TOOL["function"]["parameters"]["properties"]["operation"]["enum"])
        self.assertIn("TU PEUX ÉCRIRE", RUNTIME_PROMPT)

    async def test_undo_and_forget_confirmed_naturally(self):
        self.identity.feedback(self.incoming("Désormais, sois plus concise.", "set"))
        result = await self.actions.for_turn(self.incoming("Retire ma préférence de longueur.", "undo"))(
            args("feedback_undo", "concision.global", ""))
        self.assertEqual(result["status"], "confirmation_requise")
        self.assertTrue(self.identity.feedback(self.incoming("Oui, enregistre cette correction.", "ok1"))[0].changed)
        self.assertFalse(self.identity.snapshot().rules)
        self.identity.feedback(self.incoming("Désormais, sois plus détaillée.", "set2"))
        result = await self.actions.for_turn(self.incoming("Efface définitivement mon réglage de longueur.", "forget"))(
            args("feedback_forget", "concision.global", ""))
        self.assertEqual(result["status"], "confirmation_requise")
        self.assertTrue(self.identity.feedback(self.incoming("Je confirme cette correction.", "ok2"))[0].changed)
        self.assertFalse(self.identity.snapshot().rules)
        with self.store.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM cognitive_rules WHERE rule_key='concision'").fetchone()[0], 0)


    async def test_old_confirmation_cannot_confirm_future_proposal(self):
        old = self.incoming("Oui, enregistre cette correction.", "old-confirm")
        self.assertFalse(self.identity.feedback(old)[0].changed)
        proposed = self.incoming("Je préfère moins de blagues sur le code.", "new-proposal")
        self.assertEqual((await self.actions.for_turn(proposed)(
            args(target="humour.technique", value="moins")))["status"], "confirmation_requise")
        self.assertFalse(self.identity.feedback(old)[0].changed)
        self.assertFalse(self.identity.snapshot().rules)
        self.assertTrue(self.identity.feedback(self.incoming("Oui, enregistre cette correction.",
                                                              "new-confirm"))[0].changed)

    async def test_explicit_supervised_registration_variants(self):
        for text in (
            "Jade, peux-tu rajouter à ton entraînement supervisé le fait que tu dois détailler le code ?",
            "Ajoute un élément dans tes corrections supervisées : moins de blagues sur le code.",
            "J'aimerais que tu enregistres dans ton apprentissage supervisé que je préfère des exemples.",
        ):
            self.assertTrue(explicit_supervised_set(text), text)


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
