"""Optional local multilingual search, CPU only. The model never downloads here."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from threading import Lock

from .context_assets import MODEL_REVISION, cache_dir, verified
from .recall_signals import source_rows

LOG = logging.getLogger("jade.recall")
VERSION = "minilm-mean-128-v1:" + MODEL_REVISION
MIN_SCORE = .60
MAX_INDEX = 4096


class Encoder:
    def __init__(self, path):
        import numpy as np
        import onnxruntime as rt
        from tokenizers import Tokenizer
        self.np = np
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=128)
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        options = rt.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.session = rt.InferenceSession(str(path / "encoder.onnx"), sess_options=options,
                                           providers=["CPUExecutionProvider"])

    def encode(self, texts):
        np = self.np
        batch = self.tokenizer.encode_batch([text[:2500] for text in texts])
        mask = np.array([s.attention_mask for s in batch], dtype=np.int64)
        states = self.session.run(None, {
            "input_ids": np.array([s.ids for s in batch], dtype=np.int64),
            "attention_mask": mask, "token_type_ids": np.zeros_like(mask),
        })[0]
        features = (states * mask[:, :, None].astype(np.float32)).sum(1)
        features /= np.maximum(mask.sum(1, keepdims=True), 1)
        return features / np.maximum(np.linalg.norm(features, axis=1, keepdims=True), 1e-8)


class SemanticIndex:
    def __init__(self, ledger, encoder):
        self.ledger, self.encoder = ledger, encoder
        self.task = None
        self.dirty = False
        self.disabled = False
        self._lock = Lock()
        self._matrix = None

    @classmethod
    def open(cls, ledger):
        path = cache_dir()
        if not ledger or not all(verified(path, name) for name in ("tokenizer.json", "encoder.onnx")):
            return None
        try:
            return cls(ledger, Encoder(path))
        except Exception:
            LOG.warning("Moteur sémantique indisponible, rappel lexical conservé", exc_info=True)
            return None

    def _sources(self):
        return source_rows(datetime.now(timezone.utc), self.ledger.retention_days)

    def update(self, limit=8):
        """Encode off the event loop and outside any transaction. Recheck at write."""
        query, args = self._sources()
        with self.ledger.store.transaction() as db:
            batch = db.execute(f"""SELECT ref,text_value FROM ({query}) q
                LEFT JOIN recall_vectors v ON v.memory_id=q.ref
                WHERE v.version IS NULL OR v.version<>?
                ORDER BY priority DESC,created DESC LIMIT ?""", (*args, VERSION, limit)).fetchall()
        if not batch:
            # Deletion can be the only mutation. Drop stale rankings even
            # when no replacement row needs encoding, off the audio loop.
            with self._lock:
                self._matrix = None
            return 0
        vectors = self.encoder.encode([r["text_value"] for r in batch])
        query, args = self._sources()
        with self.ledger.store.transaction() as db:
            db.executemany(f"""INSERT OR REPLACE INTO recall_vectors(memory_id,version,embedding)
                SELECT ref,?,? FROM ({query}) WHERE ref=? AND text_value=?""",
                [(VERSION, vector.astype("<f4").tobytes(), *args, row["ref"], row["text_value"])
                 for row, vector in zip(batch, vectors)])
        with self._lock:
            self._matrix = None
        return len(batch)

    def _vectors(self):
        np = self.encoder.np
        with self._lock:
            if self._matrix is None:
                query, args = self._sources()
                with self.ledger.store.transaction() as db:
                    rows = db.execute(f"""SELECT ref,embedding FROM ({query}) q
                        JOIN recall_vectors v ON v.memory_id=q.ref
                        WHERE version=? AND length(embedding)=1536
                        ORDER BY priority DESC, created DESC LIMIT ?""",
                        (*args, VERSION, MAX_INDEX)).fetchall()
                if not rows:
                    return (), None
                vectors = np.frombuffer(b"".join(row["embedding"] for row in rows), dtype="<f4")
                self._matrix = tuple(row["ref"] for row in rows), vectors.reshape((-1, 384))
            return self._matrix

    def nearest(self, question, *, limit=6, thread=None):
        """Only IDs and scores. The caller must reload authoritative, unexpired rows."""
        if self.disabled or not question.strip():
            return {}
        try:
            refs, vectors = self._vectors()
            if not refs:
                return {}
            vector = self.encoder.encode([question])[0]
            scores = self.encoder.np.einsum("ij,j->i", vectors, vector)
            ranked = scores.argsort()[::-1]
            if thread is not None:
                # Reuse this embedding. A weaker paraphrase is only a lead
                # for a verified thread, never a global memory match.
                turns = []
                for i in ranked:
                    if refs[i].startswith("turn:"):
                        turns.append(i)
                        if len(turns) == 2:
                            break
                if (turns and scores[turns[0]] >= .46 and
                        (len(turns) == 1 or scores[turns[0]] - scores[turns[1]] >= .08)):
                    thread[int(refs[turns[0]][5:])] = float(scores[turns[0]])
            return {refs[i]: float(scores[i]) for i in ranked[:limit]
                    if scores[i] >= MIN_SCORE}
        except Exception:
            self.disabled = True
            LOG.warning("Rappel lexical conservé après erreur du moteur local", exc_info=True)
            return {}

    def schedule(self):
        self.dirty = True
        if not self.disabled and (self.task is None or self.task.done()):
            self.task = asyncio.create_task(self._run(), name="jade-recall-index")

    async def _run(self):
        try:
            total = 0
            while not self.disabled:
                self.dirty = False
                changed = await asyncio.to_thread(self.update)
                if not changed and not self.dirty:
                    break
                total += changed
                await asyncio.sleep(.08)
            LOG.info("Index sémantique local prêt, entrées actualisées=%d", total)
        except Exception:
            self.disabled = True
            LOG.warning("Indexation suspendue, rappel lexical conservé", exc_info=True)

    async def close(self):
        self.disabled = True
        if self.task is not None:
            await self.task
