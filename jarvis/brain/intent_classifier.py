"""
Jarvis Voice Assistant - Intent Classifier
Rule-based intent detection with entity extraction.
"""

from __future__ import annotations

from utils.logger import get_logger

logger = get_logger(__name__)


# ── Intent constants ───────────────────────────────────────────────────
SYSTEM_CONTROL = "system_control"
WEB_ACTION = "web_action"
MEMORY_STORE = "memory_store"
MEMORY_RECALL = "memory_recall"
GENERAL_CHAT = "general_chat"


class IntentClassifier:
    """
    Keyword-based intent classifier.

    Returns a tuple of (intent_label, entities_dict).
    Designed to be replaced by an ML model later if needed.
    """

    # Keywords grouped by intent (order matters — first match wins)
    _PATTERNS: dict[str, list[str]] = {
        MEMORY_STORE: [
            "my name is", "call me", "i like", "i prefer",
            "my favorite", "remember that", "remember my",
        ],
        MEMORY_RECALL: [
            "what is my name", "what's my name", "do you remember",
            "what do you know about me", "who am i",
        ],
        SYSTEM_CONTROL: [
            "open notepad", "open calculator", "open calc",
            "open file explorer", "open explorer", "open terminal",
            "open cmd", "open command prompt", "shutdown", "shut down",
            "restart", "lock screen", "lock the screen",
        ],
        WEB_ACTION: [
            "open youtube", "open google", "open website",
            "google search", "search for", "search google",
            "browse", "go to",
        ],
    }

    def classify(self, text: str) -> tuple[str, dict]:
        """
        Classify user *text* into an intent with extracted entities.

        Returns:
            (intent_label, entities_dict)
        """
        text_lower = text.lower().strip()

        for intent, keywords in self._PATTERNS.items():
            for kw in keywords:
                if kw in text_lower:
                    entities = self._extract_entities(intent, kw, text_lower)
                    logger.info("Intent -> %s  (matched '%s')", intent, kw)
                    return intent, entities

        logger.info("Intent -> %s  (no keyword match)", GENERAL_CHAT)
        return GENERAL_CHAT, {}

    # ── Entity extraction helpers ──────────────────────────────────────

    @staticmethod
    def _extract_entities(intent: str, keyword: str, text: str) -> dict:
        entities: dict = {}

        if intent == MEMORY_STORE:
            if "my name is" in text or "call me" in text:
                marker = "my name is" if "my name is" in text else "call me"
                name = text.split(marker, 1)[1].strip().rstrip(".!?")
                entities["user_name"] = name.title()
            elif "i like" in text or "i prefer" in text:
                marker = "i like" if "i like" in text else "i prefer"
                entities["preference"] = text.split(marker, 1)[1].strip()
            elif "my favorite" in text:
                entities["preference"] = text.split("my favorite", 1)[1].strip()

        elif intent == SYSTEM_CONTROL:
            entities["action"] = keyword

        elif intent == WEB_ACTION:
            remainder = text.split(keyword, 1)[1].strip().rstrip(".!?")
            entities["action"] = keyword
            entities["query"] = remainder

        return entities
