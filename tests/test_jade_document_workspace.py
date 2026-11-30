import json
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.documents import DocumentService
from src.jade_runtime.messages import Incoming
from src.jade_runtime.runtime_actions import RuntimeActions


class WorkspaceTests(unittest.IsolatedAsyncioTestCase):
    async def test_micro_creates_and_reads_generated_text_without_attachment_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = DocumentService(Path(tmp))
            mic = Incoming("microphone", "Goldaj", "crée un document")
            phone = Incoming("mobile", "Goldaj", "relis le document")
            action = await docs.for_turn(mic)
            self.assertTrue(action.allowed)
            self.assertTrue(action.owner_verified)
            result = await action.create_document(json.dumps({"filename": "plan.txt", "content": "Un plan."}))
            self.assertEqual(result["status"], "created")
            self.assertEqual(result["delivery"], "local_only")
            self.assertEqual(action.attachments, [])
            runtime = RuntimeActions(documents=docs)
            async def call(source, operation, target=""):
                return await runtime.for_turn(source)(json.dumps({"operation": operation,
                    "target": target, "value": "", "offset": 0}))
            self.assertEqual((await call(phone, "document_list"))["items"][0]["id"], result["id"])
            self.assertEqual((await call(phone, "document_read", result["id"]))["text"], "Un plan.")
            other = Incoming("discord", "visitor", "read", account_id="23456")
            self.assertEqual((await call(other, "document_list"))["items"], [])
            self.assertEqual((await call(other, "document_read", result["id"]))["status"], "indisponible")
            denied = await action.create_document(json.dumps({"filename": "notes.txt",
                "content": 'password = "exemple-confidentiel"'}))
            self.assertNotEqual(denied["status"], "created")
            docs.store.prune(now=10**12)
            self.assertEqual(list(Path(tmp).glob("*.source")), [])
