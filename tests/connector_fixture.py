"""Fresh, initialized local databases for timed application routing tests."""
from functools import lru_cache
from pathlib import Path
import tempfile

from src.jade_runtime.assets import load_prompt
from src.jade_runtime.cognitive_identity import CognitiveIdentity
from src.jade_runtime.cost_guard import CostGuard
from src.jade_runtime.cross_channel import CrossChannelContinuity
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.reminders import ReminderStore
from src.jade_runtime.runtime_actions import RuntimeActions


@lru_cache(maxsize=1)
def _blank_databases():
    # Build these from scratch before timing each connector. No user DB or
    # credentials are read. Only blank schemas and the shipped base prompt
    # are reused, never data written by a different test.
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        memory = MemoryStore(root / "memory.sqlite3")
        CognitiveIdentity(memory, load_prompt(Path(__file__).resolve().parents[1]))
        CrossChannelContinuity(memory)
        RuntimeActions(memory)
        CostGuard(memory.path)
        ReminderStore(root / "jade-reminders.sqlite3")
        return {p.name: p.read_bytes() for p in root.glob("*.sqlite3")}


def connector_paths(directory):
    root = Path(directory)
    for name, data in _blank_databases().items():
        with (root / name).open("xb") as db:
            db.write(data)
    return dict(memory_db_path=str(root / "memory.sqlite3"), document_dir=str(root / "documents"))
