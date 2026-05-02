"""
Jarvis Voice Assistant - Web Actions
Browser-based actions: open sites, perform searches.
"""

from __future__ import annotations

import urllib.parse
import webbrowser

from utils.logger import get_logger

logger = get_logger(__name__)


class WebActions:
    """Open websites and perform web searches."""

    _SITES = {
        "youtube":  "https://www.youtube.com",
        "google":   "https://www.google.com",
        "github":   "https://github.com",
        "twitter":  "https://twitter.com",
        "reddit":   "https://www.reddit.com",
        "wikipedia": "https://www.wikipedia.org",
    }

    @classmethod
    def execute(cls, action: str, query: str = "") -> str:
        """
        Execute a web action.

        Args:
            action: The matched keyword (e.g. 'open youtube', 'search for').
            query:  Additional query text extracted by the intent classifier.
        """
        action_lower = action.lower().strip()

        # ── Direct site open ───────────────────────────────────────────
        for site_name, url in cls._SITES.items():
            if site_name in action_lower:
                return cls._open_url(url, site_name.title())

        # ── Google search ──────────────────────────────────────────────
        if "search" in action_lower or "google" in action_lower:
            return cls.google_search(query)

        # ── Generic URL ────────────────────────────────────────────────
        if query and ("go to" in action_lower or "open website" in action_lower
                      or "browse" in action_lower):
            url = query if query.startswith("http") else f"https://{query}"
            return cls._open_url(url, query)

        return f"I'm not sure which site to open for: {action} {query}"

    # ── Helpers ────────────────────────────────────────────────────────

    @staticmethod
    def google_search(query: str) -> str:
        """Perform a Google search for *query*."""
        if not query:
            return "What would you like me to search for?"
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.google.com/search?q={encoded}"
        try:
            webbrowser.open(url)
            logger.info("Google search: %s", query)
            return f"Searching Google for \"{query}\"."
        except Exception as exc:
            logger.error("Failed to open browser: %s", exc)
            return "I wasn't able to open the browser for your search."

    @staticmethod
    def _open_url(url: str, label: str) -> str:
        try:
            webbrowser.open(url)
            logger.info("Opened %s → %s", label, url)
            return f"Opening {label} for you."
        except Exception as exc:
            logger.error("Failed to open %s: %s", label, exc)
            return f"I wasn't able to open {label}."
