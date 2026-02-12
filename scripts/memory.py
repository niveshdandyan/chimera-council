"""Immune memory persistence for the Chimera Council.

Stores successful response patterns for future reference.
Uses a simple JSON file at ~/.chimera-council/memory.json.
"""

import json
import os
import time
from pathlib import Path

MEMORY_DIR = Path.home() / ".chimera-council"
MEMORY_FILE = MEMORY_DIR / "memory.json"
MAX_MEMORIES = 100


def _ensure_dir():
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)


def load_memories() -> list:
    """Load all stored memory cells."""
    _ensure_dir()
    if not MEMORY_FILE.exists():
        return []
    try:
        with open(MEMORY_FILE, "r") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, IOError):
        return []


def save_memory(prompt: str, memory_cell: dict, mode: str = "full") -> None:
    """Store a memory cell from a successful Chimera run."""
    _ensure_dir()
    memories = load_memories()

    entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prompt_summary": prompt[:200],
        "mode": mode,
        "cell": memory_cell,
    }
    memories.append(entry)

    # Keep only last N memories
    if len(memories) > MAX_MEMORIES:
        memories = memories[-MAX_MEMORIES:]

    with open(MEMORY_FILE, "w") as f:
        json.dump(memories, f, indent=2)


def find_relevant_memories(prompt: str, limit: int = 3) -> list:
    """Find memory cells that might be relevant to the current prompt.

    Simple keyword overlap for now — could be enhanced with embeddings.
    """
    memories = load_memories()
    if not memories:
        return []

    prompt_words = set(prompt.lower().split())

    scored = []
    for mem in memories:
        cell = mem.get("cell", {})
        prompt_type = cell.get("prompt_type", "")
        key_insight = cell.get("key_insight", "")
        mem_words = set(
            (mem.get("prompt_summary", "") + " " + prompt_type + " " + key_insight)
            .lower().split()
        )
        overlap = len(prompt_words & mem_words)
        if overlap > 0:
            scored.append((overlap, mem))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in scored[:limit]]
