"""Helpers for historical pre-v1.4.0 release tests whose target workflows were retired or consolidated in v1.4.0.

Workflows kept untouched in v1.4.0 are always read from the live ``workflows/`` directory.
Workflows retired or consolidated in v1.4.0 are read from the immutable ``v1.3.5`` git tag
so historical builder & evidence regression tests remain valid without blocking v1.4.0 cleanup.
"""
from __future__ import annotations

import json
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / "workflows"
MIGRATION_V140 = json.loads((ROOT / "tools" / "workflow_migration_v140.json").read_text(encoding="utf-8"))
KEPT_UNTOUCHED: frozenset[str] = frozenset(MIGRATION_V140["kept_untouched"])


@lru_cache(maxsize=512)
def git_v135_bytes(rel_workflow: str) -> bytes:
    key = rel_workflow.replace("\\", "/").removeprefix("workflows/")
    return subprocess.check_output(["git", "show", f"v1.3.5:workflows/{key}"], cwd=str(ROOT))


def read_release_bytes(rel_workflow: str) -> bytes:
    key = rel_workflow.replace("\\", "/").removeprefix("workflows/")
    if key in KEPT_UNTOUCHED:
        return (WORKFLOWS / key).read_bytes()
    return git_v135_bytes(key)


def read_release_text(rel_workflow: str) -> str:
    return read_release_bytes(rel_workflow).decode("utf-8")


def read_release_json(rel_workflow: str) -> dict[str, Any]:
    return json.loads(read_release_text(rel_workflow))


@lru_cache(maxsize=1)
def v135_workflow_keys() -> tuple[str, ...]:
    raw = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", "v1.3.5", "workflows"],
        cwd=str(ROOT),
        text=True,
        encoding="utf-8",
    )
    return tuple(sorted(line.strip().replace("\\", "/").removeprefix("workflows/") for line in raw.splitlines() if line.strip().endswith(".json")))
