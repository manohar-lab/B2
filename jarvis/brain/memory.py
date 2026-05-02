"""
Jarvis Voice Assistant - Memory Module
JSON-backed persistent memory with conversation history.
Designed with a clear upgrade path to vector DB.
"""

from __future__ import annotations

import json
from pathlib import Path

from config.settings import Settings
from utils.logger import get_logger

logger = get_logger(__name__)

_DEFAULT_DATA = {
    "user_profile": {},
    "preferences": {},
    "conversations": [],
}


class Memory:
    """
    Persistent, JSON-backed memory store.

    Sections:
        user_profile  – key/value pairs (name, age, etc.)
        preferences   – key/value pairs (likes, dislikes, etc.)
        conversations – chronological list of {role, content} dicts
    """

    def __init__(self):
        self._path: Path = Settings.MEMORY_FILE
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self.data: dict = self._load()

    # ── Persistence ────────────────────────────────────────────────────

    def _load(self) -> dict:
        if self._path.exists():
            try:
                with open(self._path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                logger.info("Memory loaded from %s", self._path)
                return data
            except Exception as exc:
                logger.error("Failed to load memory: %s", exc)
        return json.loads(json.dumps(_DEFAULT_DATA))  # deep copy

    def save(self):
        """Flush current state to disk."""
        with open(self._path, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, indent=2, ensure_ascii=False)

    # ── Profile & Preferences ──────────────────────────────────────────

    def store(self, key: str, value: str, category: str = "user_profile"):
        """Store a key-value pair in the given category."""
        if category not in self.data:
            self.data[category] = {}
        self.data[category][key] = value
        self.save()
        logger.info("Memory stored: [%s] %s = %s", category, key, value)

    def recall(self, key: str, category: str = "user_profile") -> str | None:
        """Retrieve a value by key from the given category."""
        return self.data.get(category, {}).get(key)

    # ── Conversation History ───────────────────────────────────────────

    def add_conversation(self, role: str, content: str):
        """Append a message to conversation history (capped at 100)."""
        self.data.setdefault("conversations", []).append(
            {"role": role, "content": content}
        )
        self.data["conversations"] = self.data["conversations"][-100:]
        self.save()

    def get_recent_conversations(self, n: int = 10) -> list[dict]:
        """Return the last *n* conversation turns."""
        return self.data.get("conversations", [])[-n:]

    # ── Context Builder (for LLM) ──────────────────────────────────────

    def get_context(self) -> str:
        """Build a plaintext summary of stored knowledge for LLM context."""
        lines: list[str] = []

        profile = self.data.get("user_profile", {})
        if profile:
            lines.append("User profile:")
            for k, v in profile.items():
                lines.append(f"  • {k}: {v}")

        prefs = self.data.get("preferences", {})
        if prefs:
            lines.append("User preferences:")
            for k, v in prefs.items():
                lines.append(f"  • {k}: {v}")

        return "\n".join(lines) if lines else ""
