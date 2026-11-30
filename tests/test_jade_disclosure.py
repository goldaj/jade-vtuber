import unittest

from src.jade_runtime.disclosure import (redact_text, contains_secret, configure_disclosure,
                                        contains_secret_payload)
from src.jade_runtime.config import Settings


class DisclosureTests(unittest.TestCase):
    def test_configured_value_and_recognisable_password(self):
        value = "synthetic-" + "credential-123456"
        configure_disclosure(Settings(api_key=value))
        self.addCleanup(configure_disclosure, Settings())
        self.assertNotIn(value, redact_text("Voici " + value))
        self.assertTrue(contains_secret('mot de passe : "exemple-confidentiel"'))
        self.assertNotIn("exemple-confidentiel", redact_text('password = "exemple-confidentiel"'))
        self.assertEqual(redact_text("Jade consulte ses outils."), "Jade consulte ses outils.")
        pem = "-----BEGIN PRIVATE KEY-----\nfixture\n-----END PRIVATE KEY-----"
        self.assertNotIn("fixture", redact_text(pem))


    def test_decoded_tool_arguments_are_checked(self):
        import json
        self.assertTrue(contains_secret_payload(json.dumps(
            {"query": 'mot de passe : "exemple-confidentiel"', "reason": "test"})))
        self.assertFalse(contains_secret_payload(json.dumps(
            {"query": "comment changer son mot de passe", "reason": "documentation"})))
