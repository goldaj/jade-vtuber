"""Piece-level outfit observations and the Responses boundary. No network or private files."""
import base64
import json
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from src.jade_runtime.context_budget import ContextJournal
from src.jade_runtime.messages import Incoming
from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.runtime_actions import RuntimeActions
from src.jade_runtime.wardrobe import Wardrobe
from src.jade_runtime.wardrobe_views import VisualState, key
from src.jade_runtime.web_search import ToolActions


MIX = dict(outfit="winter", top="winter", bottom="base", layers=["cardigan"],
           shoes="gothic", hair="classic", jewels=["drops"], local=True,
           section="jewels", proposal=["jewels", "brooch"])
BODY = dict(version=1, instance="body_test_first", sequence=1, model="r21",
            phase="idle", intent="neutral", visible=True, wardrobe=MIX)
CALL = dict(operation="body_state", target="dressing", value="", offset=0)


class DressingTests(unittest.IsolatedAsyncioTestCase):
    def test_combinations_and_proposals_are_independent(self):
        worn = Wardrobe.parse(MIX)
        self.assertEqual(key(worn), "winter/base/1/gothic/0/1")
        self.assertEqual(key(worn.preview()), "winter/base/1/gothic/0/3")
        self.assertEqual(worn.suggested()["action"], "ajouter")
        self.assertEqual(worn.labels()["jewels"], "Boucles rubis")
        remove = Wardrobe.parse({**MIX, "jewels": ["brooch", "drops"]})
        self.assertEqual(remove.suggested()["action"], "retirer")
        self.assertEqual(remove.preview().labels(), worn.labels())
        preview = Wardrobe.parse({**MIX, "proposal": ["layers", "cardigan"]}).preview()
        self.assertEqual(key(preview), "winter/base/0/gothic/0/1")
        look = Wardrobe.parse({**MIX, "proposal": ["outfit", "green"]}).preview()
        self.assertEqual(key(look), "green/green/0/gothic/0/1")
        # Previous apps used a single jewellery choice.
        legacy = {k: v for k, v in MIX.items() if k not in ("top", "bottom", "layers")}
        old = Wardrobe.parse({**legacy, "jewels": "set", "outfit": "gothic"})
        self.assertEqual(key(old), "gothic/gothic/6/gothic/0/3")

    def test_look_changes_are_atomic_and_accepting_a_proposal_is_explicit(self):
        worn = Wardrobe.parse(MIX)
        self.assertEqual(worn.compose("proposal", "").fit_key(), worn.preview().fit_key())
        cmd = {"add": ["belt", "brooch"], "remove": ["cardigan"], "bottom": "local"}
        after = worn.compose("look", json.dumps(cmd))
        self.assertEqual(after.fit_key(), "winter/winter/local/belt/gothic/brooch,drops")
        self.assertEqual(after.compose("remove", "brooch").pieces()["jewels"], ("drops",))
        self.assertEqual(after.compose("top", "base").bottom, "local")
        self.assertEqual(after.compose("outfit", "base").layers, ())
        self.assertEqual(after.compose("shoes", "green").pieces()["shoes"], "green")
        self.assertEqual(worn.compose("look", '{"layers":[],"jewels":[]}').fit_key(), "winter/winter/base//gothic/")
        for invalid in ({"shoes":"local"}, {"top":"missing"}, {"add":["belt"], "remove":["belt"]},
                        {"add":["brooch", "brooch"]}, {"layers":"belt"}, {"unknown":"yes"}, {}):
            with self.assertRaises(ValueError):
                worn.compose("look", json.dumps(invalid))
        self.assertEqual(worn.fit_key(), "winter/winter/base/cardigan/gothic/drops")

    def test_rose_pieces_and_clip_are_independent_and_backwards_compatible(self):
        old = Wardrobe.parse({**MIX, "hair": "floral-long-bob"})
        self.assertEqual(old.pieces()["decoration"], "daisy")
        with self.assertRaises(ValueError):
            old.compose("decoration", "rose")
        bob = Wardrobe.parse({**MIX, "hair": "floral-long-bob", "decoration": "none",
                              "section": "decoration", "proposal": ["decoration", "rose"]})
        self.assertEqual(bob.pieces()["decoration"], "none")
        self.assertEqual(bob.preview().fit_key(), bob.fit_key().removesuffix("none") + "rose")
        worn = bob.compose("look", '{"outfit":"rose","shoes":"auto","decoration":"auto"}')
        self.assertEqual(worn.fit_key(), "rose/rose/rose/ribbon,socks,wrap/auto/drops/auto")
        self.assertEqual(worn.pieces()["shoes"], "rose")
        self.assertEqual(worn.pieces()["decoration"], "rose")
        mixed = worn.compose("look", '{"top":"green","add":["belt","cardigan"],"decoration":"daisy"}')
        self.assertEqual(mixed.fit_key(), "rose/green/rose/belt,cardigan,socks/auto/drops/daisy")
        self.assertEqual(mixed.change("outfit", "winter").pieces()["decoration"], "daisy")
        self.assertEqual(mixed.compose("remove", "socks").hair, "floral-long-bob")
        with self.assertRaises(ValueError):
            mixed.compose("look", '{"layers":["belt","ribbon"]}')

    def test_two_app_versions_agree_without_inventing_a_shared_selection(self):
        actions = RuntimeActions()
        legacy = dict(outfit="winter", hair="classic", shoes="gothic", jewels="drops",
                      local=True, section="outfit", proposal=None)
        mixed = dict(MIX, bottom="winter", proposal=None)
        actions.body.report({**BODY, "wardrobe": legacy}, session="one")
        other = dict(BODY, instance="body_test_second", wardrobe=mixed)
        actions.body.report(other, session="two")
        self.assertEqual(actions.body.wardrobe()["status"], "rapporté")
        actions.body.report(dict(other, sequence=2, wardrobe=MIX), session="two")
        self.assertEqual(actions.body.wardrobe()["status"], "ambigu")
        incoming = Incoming("mobile", "Alice", "Mon avis ?", channel="two")
        self.assertEqual(actions.body.wardrobe(incoming)["wearing"]["bottom"], "Culotte sauge")

    async def test_no_active_screen_does_not_prevent_a_catalogue_lookup(self):
        actions = RuntimeActions()
        incoming = Incoming("discord", "Alice", "Ton catalogue ?", channel="700")
        card = {"outfit": "Tenue A", "top": "Haut A", "bottom": "Bas A"}
        actions.wardrobe_views = Mock()
        actions.wardrobe_views.read.return_value = (card, ())
        result = await actions.for_turn(incoming)(json.dumps({**CALL, "value": "catalogue"}))
        state = result["wardrobe"]
        self.assertEqual(state["status"], "inconnu")
        self.assertNotIn("wearing", state)
        self.assertEqual(state["catalogue"]["Tenue"]["Local"], "Tenue A")
        self.assertIn("Cozy hiver", state["catalogue"]["Tenue"])

    def test_unavailable_or_invalid_items_cannot_come_from_the_phone(self):
        for delta in ({"jewels": "set"}, {"jewels": ["drops", "drops"]}, {"layers": ["coat"]},
                      {"layers": "belt"}, {"top": []}, {"bottom": "local", "local": False},
                      {"proposal": ["jewels", "none"]}, {"proposal": ["layers", "auto"]},
                      {"image": "example"}, {"description": "extra"}):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                Wardrobe.parse({**MIX, **delta})

    async def test_real_actions_feed_illustrated_tool_output_without_serializing_pixels(self):
        actions = RuntimeActions()
        self.assertTrue(actions.body.report(BODY, session="phone_thread"))
        source = Incoming("mobile", "Alice", "Et avec la broche ?", channel="phone_thread")
        views = actions.wardrobe_views = Mock()
        images = [("Actuelle", b"\xff\xd8sample-one"), ("Proposée", b"\xff\xd8sample-two")]
        card = {"outfit": "Tenue A", "top": "Haut A", "bottom": "Bas A"}
        views.read.return_value = (card, images)
        tool = ToolActions(runtime_action=actions.for_turn(source))
        call = dict(type="function_call", name="jade_runtime_action", call_id="look",
                    arguments=json.dumps(CALL))
        create = AsyncMock(side_effect=[
            dict(status="completed", output=[call], output_text=""),
            dict(status="completed", output=[], output_text="La broche va bien avec mes boucles.")])
        settings = SimpleNamespace(model="test", reasoning_effort="low", max_completion_tokens=1024)
        chat = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)), settings)
        with patch("src.jade_runtime.responses_chat.event") as audit:
            await chat.complete_with_tools([dict(role="user", content="Et avec la broche ?")], tool)
        views.read.assert_called_once_with(Wardrobe.parse(MIX), "")
        result = create.await_args.kwargs["input"][-1]
        self.assertEqual(result["call_id"], "look")
        content = result["output"]
        state = json.loads(content[0]["text"])["wardrobe"]
        self.assertEqual(state["wearing"]["jewels"], "Boucles rubis")
        self.assertEqual(state["proposal"]["action"], "ajouter")
        self.assertEqual(state["catalogue"]["Hauts"]["Haut Local"], "Haut A")
        self.assertEqual(state["catalogue"]["Bas"]["Bas Local"], "Bas A")
        for i, (label, binary) in enumerate(images):
            self.assertEqual(content[1 + i*2]["text"], label)
            encoded = base64.b64encode(binary).decode("ascii")
            self.assertEqual(content[2 + i*2], dict(type="input_image", detail="low",
                             image_url="data:image/jpeg;base64," + encoded))
            self.assertNotIn(encoded, str(audit.call_args_list))

    async def test_general_and_wardrobe_reads_see_the_actual_selection(self):
        actions = RuntimeActions()
        actions.body.report(BODY, session="phone_thread")
        source = Incoming("mobile", "Alice", "Et là ?", channel="phone_thread")
        frames = [("Actuelle", b"sample")]
        actions.wardrobe_views = Mock()
        actions.wardrobe_views.read.return_value = (None, frames)
        for target in ("", "wardrobe", "dressing", "body_state.wardrobe"):
            result = await actions.for_turn(source)(json.dumps(dict(CALL, target=target)))
            self.assertEqual(result.images, frames)
            self.assertNotIn("sample", json.dumps(result))

    async def test_card_follows_the_worn_material_and_proposal_separately(self):
        actions = RuntimeActions()
        source = Incoming("mobile", "Alice", "Et là ?", channel="phone_thread")
        actions.wardrobe_views = Mock()
        card = {"outfit": "Dessin A", "top": "Panneau haut", "bottom": "Panneau bas"}
        actions.wardrobe_views.read.return_value = (card, ())
        for seq, (top, bottom, part) in enumerate((
                ("local", "local", "outfit"), ("local", "winter", "top"),
                ("winter", "local", "bottom"), ("green", "green", ""), ("base", "green", "")), 1):
            view = dict(MIX, top=top, bottom=bottom, proposal=None)
            actions.body.report(dict(BODY, sequence=seq, wardrobe=view), session=source.channel)
            menu = (await actions.turn_note(source)).catalog()
            for name, description in card.items():
                self.assertEqual(description in menu, part == name)
            self.assertEqual("timide" in menu, bool(part) or top == "base")
        view = dict(MIX, top="green", bottom="green", proposal=["bottom", "local"])
        actions.body.report(dict(BODY, sequence=6, wardrobe=view), session=source.channel)
        state = (await actions.for_turn(source)(json.dumps(CALL)))["wardrobe"]
        self.assertNotIn("visible_local", state)
        self.assertNotIn("attitude", state)
        self.assertEqual(state["proposal"]["would_show_local"], card["bottom"])

    async def test_two_piece_change_follows_the_mobile_frames_and_respects_manual_choices(self):
        actions = RuntimeActions()
        src = Incoming("mobile", "Alice", "Remets le haut puis change le bas", channel="phone_thread")
        body = actions.body
        screen = dict(BODY, canDress=True)
        body.report(screen, session=src.channel)
        body.report(dict(screen, instance="body_test_other"), session="elsewhere")
        action = actions.for_turn(src)
        def change(slot, item):
            return json.dumps(dict(CALL, operation="wardrobe_set", target=slot, value=item))
        def ticket():
            return body.fitting(BODY["instance"], src.channel)
        first = await action(change("top", "base"), call_id="a")
        self.assertEqual(first["status"], "demandé")
        self.assertEqual(first["screens"], 1)
        req = ticket()
        self.assertIsNone(body.fitting("body_test_other", "elsewhere"))
        self.assertIsNone(body.fitting(BODY["instance"], "elsewhere"))
        self.assertEqual(req["before"], "winter/winter/base/cardigan/gothic/drops")
        self.assertEqual(req["after"], "winter/base/base/cardigan/gothic/drops")
        self.assertEqual(await action(change("top", "base"), call_id="a"), first)
        self.assertEqual((await action(change("bottom", "local")))["status"], "demandé")
        self.assertEqual(req, ticket())
        self.assertIn("change_pending", body.wardrobe(src))
        self.assertEqual(body.wardrobe(src)["wearing"]["top"], "Pull crème")
        body.report(dict(screen, sequence=2, wardrobe=dict(MIX, top="base")), session=src.channel)
        self.assertEqual(ticket()["before"], "winter/base/base/cardigan/gothic/drops")
        self.assertEqual(ticket()["after"], "winter/base/local/cardigan/gothic/drops")
        body.report(dict(screen, sequence=3, wardrobe=dict(MIX, bottom="gothic")), session=src.channel)
        self.assertIsNone(ticket())
        self.assertNotIn("change_pending", body.wardrobe(src))
        self.assertEqual((await action(change("top", "unknown")))["status"], "refusé")

    async def test_legacy_off_expired_and_unconfirmed_changes(self):
        actions = RuntimeActions()
        src = Incoming("discord_voice", "Alice", "Reprends la parure", channel="voice")
        body = actions.body
        body.clock = lambda: 10
        cmd = dict(CALL, operation="wardrobe_set", target="outfit", value="local")
        event = dict(BODY, wardrobe=dict(MIX, local=False))
        def change(value):
            return actions.for_turn(src)(json.dumps(dict(cmd, value=value)))
        body.report(event, session="thread")
        self.assertEqual((await change("base"))["status"], "indisponible")
        body.report(dict(event, sequence=2, canDress=True), session="thread")
        self.assertEqual((await change("local"))["status"], "indisponible")
        self.assertEqual((await change("base"))["status"], "demandé")
        body.clock = lambda: 23
        self.assertIsNone(body.fitting(BODY["instance"], "thread"))

    async def test_plain_lookup_and_unavailable_view_remain_text_only(self):
        actions = RuntimeActions()
        actions.body.report(BODY, session="phone_thread")
        source = Incoming("discord_voice", "Alice", "Ta tenue ?", channel="700")
        action = actions.for_turn(source)
        actions.wardrobe_views = Mock()
        actions.wardrobe_views.read.return_value = (None, ())
        simple = await action(json.dumps({**CALL, "target": "state"}))
        self.assertIs(type(simple), dict)
        actions.wardrobe_views.read.assert_called_once_with(Wardrobe.parse(MIX), None)
        absent = await action(json.dumps(CALL))
        self.assertIs(type(absent), dict)
        self.assertIn("Aucun rendu", absent["wardrobe"]["views"])
        self.assertEqual(absent["wardrobe"]["wearing"]["bottom"], "Culotte sauge")

    def test_budget_drops_only_images_never_binary_chunks_or_unpaired_calls(self):
        text = json.dumps({"status": "ok", "wardrobe": {"wearing": "Pull"}})
        call = dict(type="function_call", call_id="look", name="jade_runtime_action", arguments=json.dumps(CALL))
        result = VisualState(dict(type="function_call_output", call_id="look", output=text),
                             [("Vue", b"\xff\xd8" + b"x" * 50_000)] * 5)
        messages = [dict(role="user", content="Montre-moi"), call, result]
        settings = SimpleNamespace(model="test", reasoning_effort="low", max_completion_tokens=2048)
        chat = ResponsesChat(None, settings)
        tight = ContextJournal().begin("mobile", output_tokens=2048, limit=4096)
        answer = chat._arguments(messages, plan=tight)
        self.assertEqual(answer["input"], messages)
        self.assertIs(type(answer["input"][-1]), dict)
        self.assertFalse(tight.pages)
        ample = ContextJournal().begin("mobile", output_tokens=2048)
        answer = chat._arguments(messages, plan=ample)
        self.assertEqual(len(answer["input"][-1]["output"]), 11)
        self.assertEqual(ample.requests[-1]["estimate"] - tight.requests[-1]["estimate"], 5 * 512)
        self.assertLess(ample.requests[-1]["bytes"], 1024)
        self.assertEqual(result["output"], text)
