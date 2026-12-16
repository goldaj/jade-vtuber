"""Synthetic voice decisions; no network, audio or real transcripts."""
import unittest

from src.jade_runtime.voice_decision import ConversationTurnDecider
from src.jade_runtime.group_context import voice_addressee


class VoiceDecisionTests(unittest.TestCase):
    def test_voice_addressee_and_unknown_remain_distinct(self):
        from types import SimpleNamespace
        members = [SimpleNamespace(id=1, display_name="Lou"), SimpleNamespace(id=2, display_name="Alex")]
        for text, expected in (("Dis Jade tu peux m'aider ?", "jade"),
                               ("Jade, tu connais Alex ?", "jade"),
                               ("Alex, tu penses quoi de Jade ?", "other"),
                               ("Lou, on passe à la suite ?", "group"),
                               ("Je parle du projet Jade.", "group"),
                               ("Cette pierre est en jade.", "group")):
            self.assertEqual(voice_addressee(text, members, speaker=1), expected, text)

    def setUp(self):
        self.now = 100.0
        self.policy = ConversationTurnDecider(clock=lambda: self.now, ttl=120,
                                               follow_up_seconds=30, max_sessions=2)
        self.session = "a" * 32

    def decide(self, text, *, session=None, speaker=1, participants=1, **kwargs):
        return self.policy.decide(session or self.session, speaker, text,
                                  authorized=kwargs.pop("authorized", True),
                                  consent_confirmed=kwargs.pop("consent_confirmed", True),
                                  participant_count=participants, **kwargs)

    def test_private_solo_accepts_normal_speech_without_any_name(self):
        for text in ("Salut", "Tu penses quoi de ça ?", "Et pourquoi ?", "Oui", "Attends"):
            with self.subTest(text=text):
                self.assertTrue(self.decide(text).should_reply)

    def test_noise_invalid_input_and_apartes_are_ignored(self):
        for text in ("", "...", "euh", "HUM", "!", "[musique]", "Je pense tout haut", "Ce n'est pas pour toi"):
            with self.subTest(text=text):
                self.assertFalse(self.decide(text).should_reply)
        self.assertEqual(self.decide("bonjour", authorized=False).reason, "not_authorized")
        self.assertEqual(self.decide("bonjour", consent_confirmed=False).reason, "not_authorized")
        self.assertEqual(self.decide("bonjour", is_bot=True).reason, "not_authorized")
        self.assertFalse(self.decide("a" * 4001).should_reply)

    def test_denied_turn_never_creates_a_session(self):
        self.decide("private test words", authorized=False)
        self.assertEqual(len(self.policy._sessions), 0)

    def test_silence_and_resume_are_session_specific(self):
        first = self.decide("bonjour")
        self.assertTrue(first.should_reply)
        self.assertEqual(self.decide("Arrête de parler !").reason, "muted")
        self.assertFalse(self.policy.mark_replied(self.session, first.turn_id))
        self.assertEqual(self.decide("Tu peux m'aider ?").reason, "muted")
        self.assertTrue(self.decide("Salut", session="b" * 32).should_reply)
        self.assertEqual(self.decide("Tu peux reprendre").reason, "resumed")
        self.assertTrue(self.decide("Et pourquoi ?").should_reply)

    def test_muted_sessions_survive_ttl_and_capacity_pressure(self):
        self.assertEqual(self.decide("silence").reason, "muted")
        self.assertEqual(self.decide("silence", session="b" * 32).reason, "muted")
        self.now += 1000
        self.assertEqual(self.decide("bonjour").reason, "muted")
        self.assertEqual(self.decide("bonjour", session="c" * 32).reason, "session_capacity")
        self.assertEqual(self.decide("reprends").reason, "resumed")
        self.assertTrue(self.decide("bonjour").should_reply)

    def test_group_requires_trusted_address_or_is_sampled_including_followups(self):
        self.assertEqual(self.decide("silence", participants=2).reason, "ambiguous_group")
        self.assertEqual(self.decide("Quel temps fait-il ?", participants=2).reason,
                         "group_sampled_out")
        addressed = self.decide("Tu peux m'aider ?", participants=2, direct_address=True)
        self.assertTrue(addressed.should_reply)
        self.assertFalse(self.decide("Et pourquoi ?", participants=2).should_reply)
        self.assertTrue(self.policy.mark_replied(self.session, addressed.turn_id))
        # Context does not bypass group sampling (20% in the live application).
        self.assertFalse(self.decide("Et pourquoi ?", participants=2).should_reply)
        self.assertFalse(self.decide("Et pourquoi ?", participants=2, speaker=2).should_reply)
        self.now += 31
        self.assertFalse(self.decide("Et pourquoi ?", participants=2).should_reply)

    def test_answers_require_an_addressed_delivered_adjacent_exchange(self):
        def ask():
            first = self.decide("Jade, aide-moi.", participants=3, direct_address=True)
            self.assertTrue(self.policy.mark_replied(self.session, first.turn_id, cue="time"))

        ask()
        self.assertEqual(self.decide("Demain à huit heures.", participants=3).reason, "dialogue_answer")
        self.assertFalse(self.decide("Demain à huit heures.", participants=3).should_reply)
        ask()
        self.assertFalse(self.decide("Demain.", participants=3, speaker=2).should_reply)
        self.assertFalse(self.decide("Demain.", participants=3).should_reply)
        ask()
        self.assertFalse(self.decide("Demain.", participants=3, other_address=True).should_reply)
        self.assertFalse(self.decide("Demain.", participants=3).should_reply)
        ask()
        self.now += 13
        self.assertFalse(self.decide("Demain.", participants=3).should_reply)
        ask()
        self.policy.revoke(self.session)
        self.assertFalse(self.decide("Demain.", participants=3).should_reply)
        self.policy.group_reply_probability = 1
        spontaneous = self.decide("Je regarde les options.", participants=3)
        self.policy.mark_replied(self.session, spontaneous.turn_id, cue="time")
        self.policy.group_reply_probability = 0
        self.assertFalse(self.decide("Demain.", participants=3).should_reply)

    def test_completed_questions_and_ordinary_group_participation(self):
        from unittest.mock import Mock
        self.policy.group_reply_probability = .20
        self.policy.rng = Mock()
        self.policy.rng.random.side_effect = [.19, .20]
        for text in ("C'est bon, j'ai trouvé !", "On a déjà réglé, merci.", "Problème résolu.",
                     "Ah merci, j’ai la réponse.", "Laisse tomber."):
            self.assertEqual(self.decide(text, participants=3).reason, "resolved", text)
        self.assertTrue(self.decide("C'est résolu !").should_reply)
        self.assertTrue(self.decide("C'est résolu !", participants=3, direct_address=True).should_reply)
        self.policy.rng.random.assert_not_called()
        self.assertTrue(self.decide("J'ai trouvé, mais tu peux vérifier ?", participants=3).should_reply)
        self.assertFalse(self.decide("Je regarde les options.", participants=3).should_reply)

    def test_answer_shapes_dont_retain_the_text_or_guess_open_questions(self):
        from src.jade_runtime.group_context import answers_reply, reply_cue
        for question, answer in (
            ("Bien sûr ! Pour quand ?", "Demain à huit heures."),
            ("Quelle heure ?", "Vers 18h30"),
            ("On y va quand ?", "Vers dix heures trente."),
            ("Je peux continuer ?", "Je veux bien."),
            ("Tu t'en charges ?", "Oui"),
            ("Ça te va ?", "Avec plaisir"),
            ("On continue ?", "Oui, vas-y !"),
            ("Combien ?", "Cinq minutes"),
            ("Tu préfères lequel ?", "Le premier"),
            ("Quelle option ?", "B"),
            ("Je préfère le vert.", "Et toi, tu en penses quoi ?"),
        ):
            cue = reply_cue(question)
            self.assertTrue(answers_reply(cue, answer), (cue, answer))
            self.assertFalse(answers_reply(cue, "J'ai entendu parler de ça."))
            self.assertFalse(answers_reply(cue, "Oui, Alex, j'arrive !"))
        self.assertFalse(answers_reply(reply_cue("Tu viens ? Finalement je pars."), "Oui"))
        self.assertFalse(answers_reply(reply_cue("Qui a dit oui ?"), "Oui"))
        self.assertFalse(answers_reply(reply_cue("Quel jour ?"), "demain ?"))
        self.assertFalse(answers_reply(reply_cue("Pour quand ?"), "demain à"))
        self.assertFalse(answers_reply(reply_cue("Pour quand ?"), "ce"))

    def test_session_revoke_expiry_and_capacity_forget_prior_context(self):
        first = self.decide("Tu peux m'aider ?", participants=2, direct_address=True)
        self.assertTrue(self.policy.mark_replied(self.session, first.turn_id))
        self.policy.revoke(self.session)
        self.assertFalse(self.decide("Et pourquoi ?", participants=2).should_reply)
        self.decide("bonjour", session="b" * 32)
        self.decide("bonjour", session="c" * 32)
        self.assertLessEqual(len(self.policy._sessions), 2)
        self.now += 121
        self.decide("bonjour", session="d" * 32)
        self.assertEqual(len(self.policy._sessions), 1)

    def test_late_or_unknown_response_cannot_start_followup(self):
        accepted = self.decide("bonjour", participants=2, direct_address=True)
        self.assertFalse(self.policy.mark_replied(self.session, "unknown"))
        self.now += 121
        self.assertFalse(self.policy.mark_replied(self.session, accepted.turn_id))
        self.assertFalse(self.decide("Et pourquoi ?", participants=2).should_reply)

    def test_transcript_is_not_retained_in_session_state(self):
        marker = "phrases synthétiques confidentielles"
        self.assertTrue(self.decide(marker).should_reply)
        self.assertNotIn(marker, repr(self.policy._sessions))
        state = self.policy._sessions[self.session]
        self.assertNotIn(marker, str(vars(state)))


if __name__ == "__main__":
    unittest.main()
