"""
Jarvis Voice Assistant - Application Actions
Higher-level application launchers (Windows-focused).
"""

from __future__ import annotations

import subprocess

from utils.logger import get_logger

logger = get_logger(__name__)


class AppActions:
    """Launch desktop applications by name."""

    # Mapping of app keywords → (executable, display_name)
    _APPS: dict[str, tuple[str, str]] = {
        "vscode":       ("code", "Visual Studio Code"),
        "vs code":      ("code", "Visual Studio Code"),
        "visual studio code": ("code", "Visual Studio Code"),
        "chrome":       ("chrome", "Google Chrome"),
        "firefox":      ("firefox", "Firefox"),
        "edge":         ("msedge", "Microsoft Edge"),
        "word":         ("winword", "Microsoft Word"),
        "excel":        ("excel", "Microsoft Excel"),
        "powerpoint":   ("powerpnt", "Microsoft PowerPoint"),
        "paint":        ("mspaint", "Microsoft Paint"),
        "spotify":      ("spotify", "Spotify"),
    }

    @classmethod
    def execute(cls, app_name: str) -> str:
        """Try to launch an application by keyword match."""
        app_lower = app_name.lower().strip()

        for keyword, (exe, display) in cls._APPS.items():
            if keyword in app_lower:
                return cls._launch(exe, display)

        return f"I don't know how to open: {app_name}"

    @staticmethod
    def _launch(executable: str, display_name: str) -> str:
        try:
            subprocess.Popen(
                [executable],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info("Launched %s (%s)", display_name, executable)
            return f"Opening {display_name} for you."
        except FileNotFoundError:
            logger.warning("%s not found on PATH", executable)
            return f"{display_name} doesn't appear to be installed."
        except Exception as exc:
            logger.error("Failed to launch %s: %s", display_name, exc)
            return f"I wasn't able to open {display_name}."
