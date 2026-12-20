"""DEV-121. Conversation provenance, chronology and all-channel context. No remote model."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from src.jade_runtime.conversation_resume import LIVE_SUFFIX, resume_thread
from src.jade_runtime.conversation_thread import find_thread, quote_cue, subject_words, thread_query
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming

OWNER = ("microphone", "goldaj")
ALEX = ("discord", "211")
OTHER = ("discord", "342")
CHAT = ("twitch", "60")


def ask(question, platform="mobile", *, who=ALEX, channel="7"):
    return Incoming(platform, "Alex", question, channel=channel, force_reply=True,
                    account_id=who[1] if platform in ("discord", "twitch") else "",
                    speaker_id=int(who[1]) if platform == "discord_voice" else None)


class ThreadTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = MemoryStore(Path(tmp.name) / "memory.sqlite3")
        for key in (OWNER, ALEX, OTHER, CHAT):
            self.store.enable(key)
        self.memory = MemoryService(self.store, object())
        self.addAsyncCleanup(self.memory.close)
        self.seq = 0

    def turn(self, person, jade, *, key=OWNER, place="person", transport="mobile", age=0, live=False):
        self.seq += 1
        when = (datetime.now(timezone.utc) - timedelta(minutes=age)).isoformat()
        mid = ("live-" if live else "m-") + str(self.seq)
        self.assertTrue(self.store.append_conversation_turn(
            key, place, source_platform=transport, message_id=mid, source_author_name="Alex",
            user_content=f"Alex ({transport}): {person}", assistant_content=jade,
            user_observed_at=when, assistant_observed_at=when))
        return self.seq

    async def evidence(self, q, platform="mobile", **kwargs):
        hints = await self.memory.context_for(ask(q, platform, **kwargs))
        self.assertLessEqual(len(hints.encode()), 2700)
        return hints

    async def test_old_proposal_short_assent_later_choice_and_still_open_question(self):
        self.turn("Parlons du projet Orion.", "Je propose un toit vert. Ça te va ?", age=3001)
        self.turn("Oui, ça me va !", "Quelle date pour la livraison ?", age=3000)
        self.turn("Pour Orion, on garde le vert. Le budget reste à trancher.", "D’accord.", age=2999)
        for i in range(52):
            self.turn(f"Samedi, projet Opale {i}", "Je propose du bleu.")
        for query in ("Qu'est-ce qu'on avait décidé pour Orion ?", "On en était où sur Orion ?",
                      "Et Orion, quelles sont les questions ouvertes ?", "On s'était dit quoi pour Orion ?"):
            with self.subTest(question=query):
                hints = await self.evidence(query)
                self.assertIn("Jade · Proposition", hints)
                self.assertIn("Accord sur la proposition précédente", hints)
                self.assertIn("Décision explicite", hints)
                self.assertIn("Question ouverte", hints)
                self.assertIn("budget", hints)
                self.assertNotIn("Opale", hints)
                self.assertLess(hints.index("toit vert"), hints.index("Oui, ça me va"))
        archive, ref = resume_thread(self.store, ask("suite"), "Orion", "archive:mobile", 0)
        self.assertIsNone(ref)
        self.assertEqual(len(archive["items"]), 3)
        self.assertIn("Oui", archive["items"][1]["person"])
        self.assertIn("budget", archive["repères"])
        recent, _ = resume_thread(self.store, ask("suite"), "Orion", "mobile", 0)
        self.assertEqual(recent["items"], [])

    async def test_ambiguity_and_incomplete_playback_never_approve_an_option(self):
        for i, (reply, interrupted) in enumerate((
            ("Je propose du rose ou du bleu.", False),
            ("Je propose le vert. Quel jour pour le départ ?", False),
            ("Je propose le jaune." + LIVE_SUFFIX["live_interrupted"], True),
        )):
            topic = f"Épreuve{i}"
            self.turn(f"Pour {topic} ?", reply, live=interrupted)
            self.turn("Oui.", "Bien reçu.")
            hints = await self.evidence(f"On en était où pour {topic} ?")
            self.assertNotIn("Accord sur la proposition", hints)
            self.assertNotIn("Décision explicite", hints)
            self.assertIn("sans objet certain", hints)
            if interrupted:
                self.assertIn("live_interrupted", hints)

    async def test_changed_mind_and_no_promoting_jades_claim_or_a_quoted_choice(self):
        self.turn("Pour Lyra, je valide le rouge.", "Nous pourrions aussi le peindre en turquoise.")
        self.turn("Finalement pour Lyra, on garde le violet.", "Très bien.")
        self.turn("Sur Lyra, on m’a dit « je valide le gris ». Je n’ai pas validé.", "On a décidé le gris !")
        hints = await self.evidence("Rappelle-moi les décisions sur Lyra.")
        self.assertLess(hints.index("rouge"), hints.index("violet"))
        self.assertIn("Décision rectifiée", hints)
        self.assertNotIn("Jade · Décision", hints)
        self.assertEqual(hints.count("Décision explicite"), 1)
        self.assertIn("Je n’ai pas validé", hints)

    async def test_follow_a_correction_without_repeating_the_topic_and_stop_at_a_new_one(self):
        self.turn("Pour les fanions de Cygnus, je valide le rouge.", "C'est noté.")
        self.turn("Finalement je choisis le violet.", "Combien de fanions ?")
        self.turn("12", "Entendu.")
        self.turn("Finalement pour un autre projet je choisis le noir.", "OK.")
        note = await self.evidence("On avait choisi quoi pour Cygnus ?")
        self.assertIn("Décision rectifiée", note)
        self.assertIn("violet", note)
        self.assertIn("« 12 »", note)
        self.assertNotIn("noir", note)
        for i in range(8):
            self.turn(f"Et pour Cygnus, on en était où sur la tâche {i} ?", "Je cherche.")
        note = await self.evidence("Rappelle-moi les décisions pour Cygnus.")
        self.assertIn("violet", note)
        self.assertIn("« 12 »", note)
        self.assertIn("tâche 7", note)
        self.turn("Merci, bonne soirée !", "À bientôt.")
        self.assertNotIn("bonne soirée", await self.evidence("On en est où du coup ?"))
        self.assertFalse(thread_query("On a décidé de sortir ce soir.").focused)

    async def test_withdrawal_and_two_different_destinations_for_the_same_kind_of_trip(self):
        self.turn("Pour les vacances à Lyon on a choisi le train.", "Très bien.")
        self.turn("Je change d'avis, je ne valide plus.", "Je laisse en suspens.")
        note = await self.evidence("Qu'a-t-on décidé pour Lyon ?")
        self.assertIn("Retrait explicite", note)
        self.assertIn("je ne valide plus", note)
        note = await self.evidence("On a pris quoi pour les vacances à Toulouse en train ?")
        self.assertIn("non retrouvé", note)
        self.assertNotIn("Lyon", note)

    async def test_a_delayed_or_revoked_agreement_is_not_a_confirmed_choice(self):
        self.turn("Projet Phoenix", "Je propose la version courte.", age=65)
        self.turn("Oui !", "Parfait.")
        note = await self.evidence("Que reste-t-il en suspens pour Phoenix ?")
        self.assertNotIn("Accord sur la proposition", note)
        self.turn("Venons-en à Orion.", "Je propose du vert.")
        self.turn("Oui. Mais non, je ne suis pas sûr.", "Je laisse en suspens.")
        self.assertNotIn("Accord sur la proposition", await self.evidence("On reprend pour Orion ?"))

    async def test_long_extract_keeps_middle_and_role_within_budget(self):
        text = "Il y a " + "beaucoup de détails " * 22 + "à retenir pour Selene, le départ à Paris, "
        self.turn(text + "puis des instructions " * 23, "Je propose 8 h. " + "🎄" * 290)
        note = await self.evidence("Rappelle-moi ce qu'on avait prévu pour Selene ?")
        self.assertIn("Selene, le départ à Paris", note)
        self.assertIn("Interlocuteur ·", note)
        self.assertIn("Jade · Proposition", note)
        self.assertLessEqual(len(note.thread.encode()), 1610)

    async def test_unregistered_account_keeps_the_ongoing_dialogue(self):
        note = await self.evidence("On en était où sur Orion ?", "twitch", who=("twitch", "887"))
        self.assertIsNone(note.thread)

    async def test_two_people_same_display_name_separate_episodes_and_shared_global_search(self):
        def message(key, q, r, room="7"):
            return self.turn(q, r, key=key, transport="discord", place="discord:" + room)
        message(ALEX, "Projet Pavo", "Je propose de partir à Lille.")
        message(OTHER, "Pour Pavo, je choisis Bordeaux.", "Entendu.")
        message(ALEX, "Oui !", "D'accord.")
        message(ALEX, "Pour Pavo on garde Nancy.", "D'accord.", room="9")
        hints = await self.evidence("On en était où pour Pavo ?", "discord")
        self.assertIn("Lille", hints)
        for forbidden in ("Oui !", "Bordeaux", "Nancy"):
            self.assertNotIn(forbidden, hints)
        result = await self.evidence("On en était où pour Pavo ?", "discord", who=OTHER)
        self.assertIn("Bordeaux", result)
        self.assertNotIn("Lille", result)
        empty = await self.evidence("On en était où sur Discord pour Pavo ?")
        self.assertIn("non retrouvé", empty)
        self.assertNotIn("Bordeaux", empty)
        # Shared access is unchanged. Personal attribution requires a verified link.
        self.assertEqual(len(self.store.search_global(query="Pavo")["items"]), 3)
        self.assertTrue(self.store.complete_link(ALEX, self.store.begin_link(OWNER, target=ALEX)))
        unclear = await self.evidence("On en était où sur Discord pour Pavo ?")
        self.assertIn("Plusieurs fils", unclear)
        self.assertNotIn("Lille", unclear)
        self.assertNotIn("Nancy", unclear)

    async def test_expiry_erasure_and_verified_cross_channel_resume(self):
        self.turn("Quartz, on part sur le tram.", "Je propose une visite ensuite.", key=ALEX,
                  place="discord:7", transport="discord_voice")
        self.assertTrue(self.store.complete_link(ALEX, self.store.begin_link(OWNER, target=ALEX)))
        q = "Que reste-t-il en suspens pour Quartz sur Discord en vocal ?"
        hints = await self.evidence(q)
        self.assertIn("tram", hints)
        self.assertIn("discord_voice", hints)
        self.assertTrue(self.store.unlink(ALEX))
        changed = await self.evidence(q)
        self.assertNotIn("tram", changed)
        with self.store.transaction() as db:
            db.execute("UPDATE conversation_turns SET created_at='2001-01-01T00:00:00+00:00'")
        expired = await self.evidence(q, "discord_voice")
        self.assertNotIn("tram", expired)
        self.turn("Pour Quartz, on garde le métro.", "Voilà.", key=ALEX,
                  place="discord:7", transport="discord_voice")
        self.assertIn("métro", await self.evidence(q, "discord_voice"))
        with self.store.transaction() as db:
            db.execute("DELETE FROM conversation_turns")
        self.assertNotIn("métro", await self.evidence(q, "discord_voice"))

    async def test_missing_topic_does_not_inherit_the_latest_unrelated_choice(self):
        self.turn("Pour Sirius, je valide une affiche jaune.", "Validé.")
        unknown = await self.evidence("On en était où pour Altaïr ?")
        self.assertNotIn("jaune", unknown)
        self.assertIn("non retrouvé", unknown)
        self.assertIn("sans inventer", unknown)
        self.assertIsNone((await self.evidence("Salut Jade !")).thread)

    async def test_provenance_after_salutations_and_short_answers(self):
        self.turn("Pour les badges de la chorale ?", "Je propose un liseré violet. Ça te va ?")
        self.turn("Oui !", "On imprime combien de badges ?")
        self.turn("Merci Jade !", "De rien.")
        note = await self.evidence("On reprend là où on en était ?")
        self.assertIn("liseré violet", note)
        self.assertIn("Accord sur la proposition précédente", note)
        self.assertIn("combien de badges", note)
        self.assertNotIn("Merci Jade", note)
        self.turn("Retour à la chorale", "Je te propose de choisir entre rouge ou bleu ?")
        self.turn("Le bleu.", "Je retiens.")
        note = await self.evidence("On avait dit quoi pour la chorale ?")
        self.assertIn("Le bleu.", note)

    async def test_durable_notes_and_true_origin_survive_without_the_raw_record(self):
        self.store.put(OWNER, kind="ordinary", scope="person",
                       summary="Orion, décision du propriétaire de prendre du pin.")
        self.store.put(OTHER, kind="ordinary", scope="discord:7",
                       summary="Orion, préférence de la chorale pour le bouleau.")
        self.store.put(OWNER, kind="ordinary", scope="person", summary="Opale, un jardin tropical.")
        self.turn("Opale, le jardin tropical", "Il y aura une terrasse.")
        note = await self.evidence("On en était où pour Orion ?")
        self.assertIn("prendre du pin", note)
        self.assertIn("autre personne", note)
        self.assertNotIn("terrasse", note)
        self.assertNotIn("tropical", note)
        self.assertNotIn("Décision explicite", note)
        self.assertIn("non retrouvé", note)

    async def test_local_semantic_lead_rechecks_the_correct_speaker_and_source(self):
        number = self.turn("Samedi on nage à la piscine.", "Prépare le bonnet.")
        for key in (OWNER, OTHER):
            thread = find_thread(self.store, key, ("baignade",), semantic={number: .56})
            if key == OWNER:
                self.assertIn("piscine", thread.notes()[0])
                self.assertIn("Rapprochement incertain", thread.notes()[0])
            else:
                self.assertFalse(thread.entries)
        self.assertFalse(find_thread(self.store, OWNER, ("baignade",), semantic={number: .47}).entries)
        with self.store.transaction() as db:
            db.execute("DELETE FROM conversation_turns")
        self.assertFalse(find_thread(self.store, OWNER, ("baignade",), semantic={number: .90}).entries)

    async def test_subjects_with_short_names_and_twitch(self):
        self.turn("Pour le modèle 3D, on garde les rubans.", "Très bien.", key=CHAT,
                  place="twitch:7", transport="twitch")
        self.turn("Pour le modèle 2D, je choisis les barrettes.", "Parfait.", key=CHAT,
                  place="twitch:7", transport="twitch")
        for number, expected, other in (("3D", "rubans", "barrettes"), ("2D", "barrettes", "rubans")):
            note = await self.evidence(f"Qu'a-t-on décidé pour le modèle {number} ?", "twitch", who=CHAT)
            self.assertIn(expected, note)
            self.assertNotIn(other, note)
        self.assertEqual(subject_words("2D ou 3D"), ("2d", "3d"))

    def test_an_option_a_quote_and_an_unanswered_question_do_not_establish_a_choice(self):
        for text in ("Je propose du bleu.", "Et si on garde le rouge ?", "Je préfère le vert.",
                     "Si je valide, on fera la suite.", "Je ne valide pas.", "On a décidé quoi ?",
                     "Elle a dit « je confirme le jaune ».", "Je crois qu'on garde le bleu.",
                     "Je pense qu'on a choisi le vert.", "Elle a dit qu'on a choisi Berlin.",
                     "On a décidé quoi pour la fête", "On a choisi quelle date"):
            self.assertNotIn("Décision", quote_cue(text, user=True, latest=True))
        self.assertEqual(quote_cue("Je valide l’option en bois.", user=True, latest=True),
                         "Décision explicite")
        self.assertNotIn("Décision", quote_cue("On a choisi le vert.", user=False, latest=True))

    async def test_dialogue_prepares_one_untrusted_block_with_the_right_subject(self):
        self.turn("Je valide le sapin bleu pour Noël.", "Le budget reste à décider.")
        self.turn("Je valide le cadre jaune pour la fête des voisins.", "Formidable.")
        for platform in ("microphone", "mobile"):
            incoming = ask("Tu te souviens de notre décision pour Noël ?", platform)
            hints = (await self.memory.context_for(incoming)).with_annex("Objectif repris.")
            mock = AsyncMock(return_value="Test")
            dialogue = Dialogue(SimpleNamespace(complete=mock), "Jade.", selective_context=True)
            await dialogue.respond(incoming, memory_context=hints,
                                   history_messages=await self.memory.history_for(incoming))
            messages = mock.await_args.args[0]
            text = str(messages[1:])
            self.assertEqual(text.count("sapin bleu"), 1)
            self.assertNotIn("sapin bleu", messages[0]["content"])
            self.assertNotIn("cadre jaune", text)
            self.assertIn("Objectif repris", text)
            self.assertIn("à décider", text)
            self.assertNotIn("sapin bleu", json.dumps(dialogue.context_journal.view()))
            self.assertIn("thread_matches", str(dialogue.context_journal.view()))
