"""Offline Discord text checks; no bot login or paid API calls."""
import asyncio
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from src.jade_runtime.config import Settings
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.discord_text import DiscordText, parse_discord_message
from src.jade_runtime.discord_text_policy import DiscordTextPolicy


def msg(text, *, author_id=7, name="Alice", channel=10, guild=1,
        ident=100, bot=False, mentions=(), reference=None):
    return SimpleNamespace(
        id=ident, content=text,
        author=SimpleNamespace(id=author_id, display_name=name, bot=bot),
        channel=SimpleNamespace(id=channel),
        guild=(None if guild is None else SimpleNamespace(id=guild)),
        mentions=mentions, reference=reference,
    )


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class FixedRandom:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


def prime_group(policy, channel=10):
    """Observe two verified speakers without triggering unsolicited sampling."""
    previous_rate = policy.auto_rate
    policy.auto_rate = 0
    try:
        for uid in (901, 902):
            event = msg("Préambule", author_id=uid, ident=uid, channel=channel)
            policy.observe(event, parse_discord_message(event), own_user_id=42)
    finally:
        policy.auto_rate = previous_rate


class TextPolicyTests(unittest.IsolatedAsyncioTestCase):
    def test_ignore_chatter_but_pass_context_to_explicit_ping(self):
        policy = DiscordTextPolicy(auto_rate=0)
        prime_group(policy)
        idle = msg("On se retrouve demain.", ident=1)
        self.assertIsNone(policy.observe(idle, parse_discord_message(idle), own_user_id=42))
        ping = msg("<@42> Tu en penses quoi ?", ident=2,
                   mentions=[SimpleNamespace(id=42)])
        selected = policy.observe(ping, parse_discord_message(ping), own_user_id=42)
        self.assertTrue(selected.force_reply)
        self.assertTrue(selected.direct_request)
        self.assertEqual(selected.context[-1], "Alice : On se retrouve demain.")
        self.assertEqual(selected.text, "<@42> Tu en penses quoi ?")

    def test_other_channels_are_isolated_and_name_requires_word_boundaries(self):
        policy = DiscordTextPolicy(auto_rate=0)
        a = msg("Secret du salon 10", ident=1, channel=10)
        policy.observe(a, parse_discord_message(a), own_user_id=42)
        b = msg("Bonjour Jade !", ident=2, channel=11)
        selected = policy.observe(b, parse_discord_message(b), own_user_id=42)
        self.assertEqual(selected.context, ())
        prime_group(policy)
        c = msg("Jadette était là", ident=3, channel=10)
        self.assertIsNone(policy.observe(c, parse_discord_message(c), own_user_id=42))

    def test_memory_commands_are_selected_without_jade_mention(self):
        policy = DiscordTextPolicy(auto_rate=0)
        for num, text in enumerate(
            ("!jade-memoire", "!jade-memoire activer",
             "!jade-memoire delier", "!jade-memoire etat"), start=1
        ):
            with self.subTest(text=text):
                source = msg(text, ident=num)
                self.assertTrue(policy.observe(
                    source, parse_discord_message(source),
                    own_user_id=42).force_reply)
        prime_group(policy)
        invalid = msg("!jade-memoire inventer", ident=100)
        self.assertIsNone(policy.observe(
            invalid, parse_discord_message(invalid), own_user_id=42))

    def test_identity_confirmation_code_never_enters_discord_context(self):
        policy = DiscordTextPolicy(auto_rate=0)
        prime_group(policy)
        code = "v1.twitch.6001.somethingSecret12345678901234567890"
        command = msg("!jade-memoire   CONFIRMER " + code, ident=333)
        selected = policy.observe(command, parse_discord_message(command),
                                  own_user_id=42)
        self.assertTrue(selected.force_reply)
        later = msg("<@42> Question suivante ?", ident=334,
                    mentions=[SimpleNamespace(id=42)])
        followup = policy.observe(later, parse_discord_message(later),
                                  own_user_id=42)
        self.assertIsNotNone(followup)
        self.assertNotIn(code, str(followup.context))
        self.assertIn("[code masqué]", str(followup.context))

    def test_direct_requests_are_distinct_from_ambient_group_participation(self):
        policy = DiscordTextPolicy(auto_rate=0)
        msg_dm = msg("Bonjour", guild=None)
        direct = policy.observe(msg_dm, parse_discord_message(msg_dm), own_user_id=42)
        self.assertTrue(direct.direct_request)
        self.assertTrue(direct.private_channel)

    def test_dm_and_reply_to_jade_are_direct(self):
        policy = DiscordTextPolicy(auto_rate=0)
        dm = msg("Salut", ident=1, guild=None)
        self.assertTrue(policy.observe(dm, parse_discord_message(dm), own_user_id=42).force_reply)
        quoted = msg("Et là ?", ident=2,
                     reference=SimpleNamespace(resolved=SimpleNamespace(
                         author=SimpleNamespace(id=42)), message_id=999))
        self.assertTrue(policy.observe(quoted, parse_discord_message(quoted), own_user_id=42).force_reply)

    def test_followup_only_after_successful_written_reply_and_same_speaker(self):
        clock = FakeClock()
        policy = DiscordTextPolicy(auto_rate=0, clock=clock)
        prime_group(policy)
        direct = msg("Jade, une question", ident=10)
        selected = policy.observe(direct, parse_discord_message(direct), own_user_id=42)
        self.assertTrue(selected.force_reply)
        question = msg("Et ensuite ?", ident=11)
        self.assertIsNone(policy.observe(question, parse_discord_message(question), own_user_id=42))
        policy.note_sent("10", source_message_id="10", sent_message_id=500)
        clock.now += 1
        # Follow-ups in a group remain sampled; use a deterministic 100% sample.
        policy.auto_rate = 1
        next_msg = msg("Et ensuite ?", ident=12)
        self.assertTrue(policy.observe(next_msg, parse_discord_message(next_msg), own_user_id=42).force_reply)
        policy.auto_rate = 0
        other = msg("Et moi ?", author_id=8, ident=13)
        self.assertIsNone(policy.observe(other, parse_discord_message(other), own_user_id=42))
        clock.now += 91
        later = msg("Et après ?", ident=14)
        self.assertIsNone(policy.observe(later, parse_discord_message(later), own_user_id=42))
        reply = msg("Précise", ident=15, reference=SimpleNamespace(message_id=500, resolved=None))
        self.assertTrue(policy.observe(reply, parse_discord_message(reply), own_user_id=42).force_reply)

    def test_adjacent_answer_and_resolved_question_in_group(self):
        clock = FakeClock()
        policy = DiscordTextPolicy(auto_rate=0, clock=clock)
        prime_group(policy)

        def post(text, ident=11, author_id=7):
            event = msg(text, ident=ident, author_id=author_id)
            return policy.observe(event, parse_discord_message(event), own_user_id=42)

        def ask():
            post("Jade, aide-moi.", ident=10)
            policy.note_sent("10", source_message_id="10", sent_message_id=500, sent_text="On continue ?")

        ask()
        self.assertTrue(post("Oui, vas-y !").direct_request)
        self.assertIsNone(post("Oui, vas-y !"))
        ask()
        self.assertIsNone(post("Oui", author_id=8))
        self.assertIsNone(post("Oui"))
        ask()
        clock.now += 46
        self.assertIsNone(post("Oui"))
        policy.auto_rate = 1
        self.assertIsNone(post("Ah, c'est bon j'ai trouvé."))
        self.assertTrue(post("Jade, j'ai trouvé mais tu peux vérifier ?").direct_request)

    def test_random_questions_are_rate_limited_and_bots_cannot_initiate(self):
        clock = FakeClock()
        policy = DiscordTextPolicy(auto_rate=1, cooldown_seconds=180,
                                   clock=clock, rng=FixedRandom(0))
        prime_group(policy)
        a = msg("Comment ça marche ?", ident=1)
        selected_a = policy.observe(a, parse_discord_message(a), own_user_id=42)
        self.assertTrue(selected_a.force_reply)
        self.assertFalse(selected_a.direct_request)
        b = msg("Pourquoi ?", ident=2)
        self.assertIsNone(policy.observe(b, parse_discord_message(b), own_user_id=42))
        clock.now += 181
        c = msg("Est-ce possible ?", ident=3, bot=True)
        self.assertIsNone(policy.observe(c, parse_discord_message(c), own_user_id=42))
        d = msg("Combien ?", ident=4)
        self.assertTrue(policy.observe(d, parse_discord_message(d), own_user_id=42).force_reply)
        policy0 = DiscordTextPolicy(auto_rate=0)
        prime_group(policy0)
        self.assertIsNone(policy0.observe(d, parse_discord_message(d), own_user_id=42))

    def test_large_messages_and_state_are_bounded(self):
        policy = DiscordTextPolicy(auto_rate=0, max_channels=2)
        for i in range(8):
            message = msg("Message " + str(i), ident=i, channel=10)
            policy.observe(message, parse_discord_message(message), own_user_id=42)
        ping = msg("Jade ?", ident=9, channel=10)
        selected = policy.observe(ping, parse_discord_message(ping), own_user_id=42)
        self.assertEqual(len(selected.context), 6)
        self.assertTrue(all(len(item) <= 320 for item in selected.context))
        huge = msg("Jade " + "a" * 1201, ident=10)
        self.assertIsNone(policy.observe(huge, parse_discord_message(huge), own_user_id=42))
        for channel in (20, 30):
            m = msg("hello", ident=channel, channel=channel)
            policy.observe(m, parse_discord_message(m), own_user_id=42)
        self.assertEqual(len(policy.channels), 2)
        self.assertNotIn("10", policy.channels)

    async def test_discord_send_is_written_with_no_ping_and_acknowledges_reply(self):
        class Sent:
            id = 700

        sent = SimpleNamespace(send=AsyncMock(return_value=Sent()))
        fake = SimpleNamespace(AllowedMentions=SimpleNamespace(none=lambda: "disabled"))
        connector = DiscordText("test", AsyncMock(), send_enabled=True, auto_rate=0)
        connector.client = SimpleNamespace(get_channel=lambda _: sent)
        message = msg("Salut Jade", ident=101)
        connector.policy.observe(message, parse_discord_message(message), own_user_id=42)
        with patch.dict("sys.modules", {"discord": fake}):
            self.assertTrue(await connector.send_chat("10", "Réponse <@everyone>",
                                                       source_message_id="101"))
        self.assertEqual(sent.send.await_args.kwargs["allowed_mentions"], "disabled")
        self.assertEqual(connector.policy.channels["10"].last_reply_author, 7)
        self.assertIn(700, connector.policy.channels["10"].sent_ids)

    async def test_dm_reply_uses_only_verified_incoming_channel_on_cache_miss(self):
        target = SimpleNamespace(id=900, send=AsyncMock(
            return_value=SimpleNamespace(id=42)))
        connector = DiscordText("test", AsyncMock(), send_enabled=True)
        connector.client = SimpleNamespace(get_channel=lambda channel_id: None)
        received = parse_discord_message(msg(
            "Bonjour Jade", guild=None, channel=900, author_id=41))
        self.assertTrue(received.private_channel)
        connector._remember_dm_channel(received, target)
        fake = SimpleNamespace(AllowedMentions=SimpleNamespace(none=lambda: "none"))
        with patch.dict("sys.modules", {"discord": fake}):
            self.assertTrue(await connector.send_chat("900", "Bonjour."))
            self.assertFalse(await connector.send_chat("901", "Interdit."))
        target.send.assert_awaited_once()
        self.assertEqual(len(connector._dm_channels), 1)
        connector._remember_dm_channel(parse_discord_message(
            msg("Message en salon", guild=1, channel=901)), target)
        self.assertEqual(len(connector._dm_channels), 1)

    async def test_text_reply_can_span_multiple_discord_messages(self):
        target = SimpleNamespace(send=AsyncMock(return_value=SimpleNamespace(id=99)))
        fake = SimpleNamespace(AllowedMentions=SimpleNamespace(none=lambda: "disabled"))
        connector = DiscordText("test", AsyncMock(), send_enabled=True)
        connector.client = SimpleNamespace(get_channel=lambda _: target)
        with patch.dict("sys.modules", {"discord": fake}):
            self.assertTrue(await connector.send_chat("10", "Mot " * 1000))
        self.assertGreater(target.send.await_count, 1)
        for call in target.send.await_args_list:
            self.assertLessEqual(len(call.args[0]), 1800)

    async def test_context_only_appears_for_selected_turn(self):
        class Backend:
            def __init__(self):
                self.calls = []

            async def complete(self, messages):
                self.calls.append(messages)
                return "Une réponse"

        backend = Backend()
        dialogue = Dialogue(backend, "Tu es Jade.")
        direct = msg("Jade, réponds.", ident=1)
        policy = DiscordTextPolicy(auto_rate=0)
        previous = msg("Le sujet était les étoiles", ident=2)
        policy.observe(previous, parse_discord_message(previous), own_user_id=42)
        incoming = policy.observe(direct, parse_discord_message(direct), own_user_id=42)
        reply = await dialogue.respond(incoming)
        self.assertEqual(reply.text, "Une réponse")
        self.assertTrue(any("étoiles" in entry["content"] for entry in backend.calls[0]))


class ConfigTests(unittest.TestCase):
    def test_default_spontaneous_participation_is_thirty_percent(self):
        self.assertEqual(Settings().discord_text_auto_rate, 0.20)
        self.assertEqual(Settings().discord_voice_auto_rate, 0.20)
        self.assertEqual(Settings().reply_probability, 0.30)
        self.assertEqual(DiscordTextPolicy().auto_rate, 0.20)
        self.assertEqual(DiscordText("test", AsyncMock()).policy.auto_rate, 0.20)

    def test_discord_text_bounds(self):
        Settings(discord_text_auto_rate=0, discord_text_cooldown_seconds=30).validate()
        with self.assertRaises(ValueError):
            Settings(discord_text_auto_rate=1.1).validate()
        with self.assertRaises(ValueError):
            Settings(discord_text_cooldown_seconds=29).validate()
