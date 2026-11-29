"""Owner decision: missions and routines stay dormant until local AI is ready.

This is a source-controlled release lock, not a setting, environment override,
or LLM tool. Synthetic tests may construct the standalone engine directly.
"""
import re

MISSIONS_ENABLED = False

_PAUSED_COMMAND = re.compile(
    r"(?:!jade-(?:mission|routine)(?:\s+.*)?|"
    r"(?:jade[,\s]+)?(?:lance\s+le\s+diagnostic\s+en\s+arrière[- ]plan|liste\s+les\s+missions)[.!]?)",
    re.I | re.S,
)


def is_mission_command(text):
    return isinstance(text, str) and _PAUSED_COMMAND.fullmatch(text.strip()) is not None
