"""Dormant local-only mission planning protocol, schema version 1.

An untrusted model may propose a finite ordered recipe, never grant permission,
choose a provider, set a price, invoke a tool, or execute arbitrary code.
Only the trusted composition root supplies the local backend and native actions.
A local_only declaration is a contract, not an OS/network sandbox.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Protocol

PLAN_VERSION = 1
MAX_GOAL = 500
MAX_STEPS = 8
MAX_PLAN_BYTES = 8192
MAX_LOCAL_OUTPUT_BYTES = 1800
MAX_LOCAL_OUTPUT_TOKENS = 512
PLAN_TIMEOUT_SECONDS = 60
LOCAL_STEP_TIMEOUT_SECONDS = 300
LOCAL_REASON = "local.reason"
_REVISION = re.compile(r"[a-zA-Z0-9_.:-]{1,100}\Z")


class LocalMissionBackend(Protocol):
    local_only: bool
    revision: str

    async def propose_plan(self, goal: str, *, actions: tuple[str, ...],
                           max_steps: int, max_output_tokens: int) -> str: ...

    async def reason(self, goal: str, instruction: str, *,
                     checkpoints: tuple[tuple[str, str], ...],
                     max_output_tokens: int) -> str: ...


def local_backend_revision(backend) -> str:
    revision = getattr(backend, "revision", None)
    if (getattr(backend, "local_only", False) is not True
            or not isinstance(revision, str) or not _REVISION.fullmatch(revision)
            or not callable(getattr(backend, "propose_plan", None))
            or not callable(getattr(backend, "reason", None))):
        raise ValueError("explicit versioned local-only mission adapter required")
    return revision


@dataclass(frozen=True)
class RecipeStep:
    action: str
    instruction: str = ""


@dataclass(frozen=True)
class MissionRecipe:
    steps: tuple[RecipeStep, ...]
    max_seconds: int

    def canonical(self) -> str:
        return json.dumps({"version": PLAN_VERSION, "max_seconds": self.max_seconds,
                           "steps": [{"action": x.action, "instruction": x.instruction}
                                     for x in self.steps]},
                          ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def parse_recipe(raw, allowed_actions) -> MissionRecipe:
    """Strict JSON from the future local planner; bounds are server-owned."""
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_PLAN_BYTES:
        raise ValueError("invalid recipe size")
    def unique_fields(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate recipe field")
            result[key] = value
        return result
    data = json.loads(raw, object_pairs_hook=unique_fields)
    if (type(data) is not dict or set(data) != {"version", "steps", "max_seconds"}
            or type(data["version"]) is not int or data["version"] != PLAN_VERSION
            or type(data["max_seconds"]) is not int or not 30 <= data["max_seconds"] <= 3600
            or type(data["steps"]) is not list or not 1 <= len(data["steps"]) <= MAX_STEPS):
        raise ValueError("invalid recipe envelope")
    result = []
    for row in data["steps"]:
        if (type(row) is not dict or set(row) != {"action", "instruction"}
                or not isinstance(row["action"], str) or row["action"] not in allowed_actions
                or not isinstance(row["instruction"], str)):
            raise ValueError("unregistered or invalid recipe step")
        instruction = row["instruction"].strip()
        if row["action"] == LOCAL_REASON:
            if not 1 <= len(instruction) <= 500:
                raise ValueError("invalid local reasoning instruction")
        elif instruction:
            raise ValueError("native action accepts no arbitrary parameters")
        result.append(RecipeStep(row["action"], instruction))
    return MissionRecipe(tuple(result), data["max_seconds"])
