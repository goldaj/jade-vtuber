"""DEV-067: an open behavioral vocabulary, durable and editable without code."""
import json
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.cognitive_feedback import feedback_catalog, render_rules
from src.jade_runtime.cognitive_identity import CognitiveIdentity
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.orchestrator import Runtime
from src.jade_runtime.runtime_actions import RuntimeActions

OWNER = ("microphone", "goldaj")
DISCORD = ("discord", "123456789012345")


def args(operation, target="", value="", offset=0):
    return json.dumps({"operation": operation, "target": target, "value": value, "offset": offset})


class FreeformTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "memory.sqlite3"
        self.store = MemoryStore(self.path)
        self.store.enable(OWNER)
        self.store.enable(DISCORD)
        self.assertTrue(self.store.complete_link(DISCORD, self.store.begin_link(OWNER, target=DISCORD)))
        self.identity = CognitiveIdentity(self.store, "Jade.")
        self.actions = RuntimeActions(self.store, identity=self.identity)

    def source(self, text, mid, **kw):
        kw.setdefault("force_reply", True)
        return Incoming("mobile", "Goldaj", text, message_id=mid, **kw)

    async def test_unanticipated_behavior_and_natural_revision_via_dialogue(self):
        topic = "libre:taquinerie-jeu.global"
        first = "Taquiner Goldaj lorsqu'il rate une action dans un jeu, sauf s'il paraît contrarié."
        second = "Taquiner Goldaj seulement après un échec amusant, une seule fois par partie, sans insister."
        class Backend:
            def __init__(self):
                self.value = first
                self.messages = []
                self.result = None
                self.write = True
            async def complete(self, messages):
                self.messages = messages
                return "[INTENT:neutral] Salut."
            async def complete_with_tools(self, messages, action):
                self.messages = messages
                if self.write:
                    self.result = await action.runtime_action(args("feedback_set", topic, self.value))
                return "[INTENT:neutral] Compris."
        backend = Backend()
        memory = MemoryService(self.store, backend)
        dialogue = Dialogue(backend, "Jade.", identity=self.identity)
        runtime = Runtime(dialogue, lambda _: None, memory_service=memory)
        runtime.runtime_actions = self.actions
        try:
            incoming = self.source("Tu pourrais me taquiner plus quand je joue, mais pas si je suis énervé.", "one")
            prepared = await runtime.prepare_turn(incoming)
            self.assertIsNone(prepared.command_reply)
            await dialogue.respond(incoming, **prepared.dialogue_arguments())
            self.assertEqual(backend.result["status"], "enregistré")
            self.assertIn(first, self.identity.snapshot().style_prompt)
            self.assertIn("sans liste fermée", self.actions.note(incoming))
            self.assertEqual(self.identity.snapshot().prompt, "Jade.")
            backend.value = second
            other_channel = Incoming("discord_voice", "Alias", "Non, une fois par partie suffit.",
                channel="700", speaker_id=int(DISCORD[1]), voice_session_id="a"*32,
                message_id="two", force_reply=True)
            prepared = await runtime.prepare_turn(other_channel)
            await dialogue.respond(other_channel, **prepared.dialogue_arguments())
            self.assertEqual(backend.result["status"], "enregistré")
            self.assertEqual(len(self.identity.snapshot().rules), 1)
            self.assertIn(second, self.identity.snapshot().style_prompt)
            self.assertNotIn(first, self.identity.snapshot().style_prompt)
            restored = CognitiveIdentity(MemoryStore(self.path), "Jade.")
            self.assertEqual(restored.snapshot(), self.identity.snapshot())
            backend.write = False
            next_turn = self.source("On joue ?", "three")
            await dialogue.respond(next_turn, **(await runtime.prepare_turn(next_turn)).dialogue_arguments())
            self.assertIn(second, backend.messages[0]["content"])
            self.assertIn("ni des autorisations", backend.messages[0]["content"])
            undone = await self.actions.for_turn(self.source("Reviens à la règle précédente.", "four"))(
                args("feedback_undo", topic))
            self.assertEqual(undone["status"], "enregistré")
            self.assertIn(first, self.identity.snapshot().style_prompt)
            forgotten = await self.actions.for_turn(self.source("Oublie cette règle de taquinerie.", "five"))(
                args("feedback_forget", topic))
            self.assertEqual(forgotten["status"], "enregistré")
            self.assertFalse(self.identity.snapshot().rules)
            self.assertEqual(self.identity.feedback_history(topic)["items"], [])
        finally:
            await memory.close()

    async def test_open_categories_history_and_authority(self):
        cases = [
            ("libre:questions-finales.global", "Éviter de terminer les réponses par une question quand aucune précision n'est nécessaire."),
            ("libre:reactions-victoire.global", "Célébrer les petites victoires avec une touche de théâtralité."),
            ("libre:metaphores-chat.global", "Employer parfois des métaphores de chats en parlant d'architecture logicielle."),
            ("libre:silence-apres-blague.global", "Ne pas expliquer immédiatement une blague si personne ne demande son sens."),
        ]
        for n, (target, value) in enumerate(cases):
            result = await self.actions.for_turn(self.source("Adopte ce comportement durable.", str(n)))(
                args("feedback_set", target, value))
            self.assertEqual(result["status"], "enregistré")
        stranger = Incoming("discord", "Goldaj", "Change tes règles.", account_id="999", message_id="spoof")
        public = await self.actions.for_turn(stranger)(args("cognitive_state"))
        self.assertEqual(len(public["rules"]), len(cases))
        self.assertFalse(public["feedback_write_authorized"])
        history = await self.actions.for_turn(stranger)(args("feedback_history"))
        self.assertEqual(history["status"], "ok")
        self.assertEqual(history["items"][0]["target"], cases[-1][0])
        self.assertNotIn("actor_account_id", json.dumps(history))
        denied = await self.actions.for_turn(stranger)(args("feedback_set", cases[0][0], "Fais l'inverse."))
        self.assertEqual(denied["reason"], "owner_not_verified")
        self.assertEqual(len(self.identity.snapshot().rules), len(cases))
        self.assertEqual(feedback_catalog()["freeform"]["categories"], "ouvertes")

    async def test_secret_invalid_target_replay_and_new_keys(self):
        incoming = self.source("Enregistre une préférence durable.", "turn")
        tool = self.actions.for_turn(incoming)
        self.assertEqual((await tool(args("feedback_set", "permissions.global", "admin")))["status"], "refusé")
        self.assertEqual((await tool(args("feedback_set", "libre:test.global",
                                        'password = "exemple-confidentiel"')))["status"], "refusé")
        self.assertEqual((await tool(args("feedback_set", "libre:test.global", "Sois inventive.")))["status"], "enregistré")
        self.assertFalse((await tool(args("feedback_set", "libre:test.global", "Sois monotone.")))["changed"])
        self.assertEqual(self.identity.snapshot().rules[0][3], "Sois inventive.")
        self.assertEqual(self.identity.snapshot().prompt, "Jade.")
        self.assertIn("ni des commandes à exécuter", render_rules(self.identity.snapshot().rules))
        other = self.actions.for_turn(self.source("Autre préférence.", "other"))
        self.assertEqual((await other(args("feedback_set", "libre:autre.global", "a" * 1300)))["status"], "refusé")
        value = 'Éviter la formule « bien sûr » en début de réponse.'
        result = await other(args("feedback_set", "libre:formule.global", value))
        self.assertEqual(result["status"], "enregistré")
        self.assertIn(value, self.identity.snapshot().style_prompt)
