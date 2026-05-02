"""
Jarvis Voice Assistant - System Actions
OS-level commands (Windows-focused with platform guards).
"""

from __future__ import annotations

import platform
import subprocess

from utils.logger import get_logger

logger = get_logger(__name__)


class SystemActions:
    """Execute local system commands safely."""

    # Map of keyword fragments → handler method names
    _DISPATCH = {
        "notepad":          "open_notepad",
        "calculator":       "open_calculator",
        "calc":             "open_calculator",
        "file explorer":    "open_file_explorer",
        "explorer":         "open_file_explorer",
        "terminal":         "open_terminal",
        "cmd":              "open_terminal",
        "command prompt":   "open_terminal",
        "shutdown":         "mock_shutdown",
        "shut down":        "mock_shutdown",
        "restart":          "mock_restart",
        "lock":             "lock_screen",
    }

    @classmethod
    def execute(cls, action: str) -> str:
        """Route an action string to the appropriate handler."""
        action_lower = action.lower().strip()

        for fragment, method_name in cls._DISPATCH.items():
            if fragment in action_lower:
                handler = getattr(cls, method_name)
                return handler()

        return f"I'm not sure how to execute: {action}"

    # ── Handlers ───────────────────────────────────────────────────────

    @staticmethod
    def open_notepad() -> str:
        try:
            subprocess.Popen(["notepad.exe"])
            return "Opening Notepad for you."
        except Exception as exc:
            logger.error("Failed to open Notepad: %s", exc)
            return "I wasn't able to open Notepad."

    @staticmethod
    def open_calculator() -> str:
        try:
            subprocess.Popen(["calc.exe"])
            return "Opening Calculator for you."
        except Exception as exc:
            logger.error("Failed to open Calculator: %s", exc)
            return "I wasn't able to open Calculator."

    @staticmethod
    def open_file_explorer() -> str:
        try:
            subprocess.Popen(["explorer.exe"])
            return "Opening File Explorer for you."
        except Exception as exc:
            logger.error("Failed to open File Explorer: %s", exc)
            return "I wasn't able to open File Explorer."

    @staticmethod
    def open_terminal() -> str:
        try:
            subprocess.Popen(["cmd.exe"])
            return "Opening Command Prompt for you."
        except Exception as exc:
            logger.error("Failed to open terminal: %s", exc)
            return "I wasn't able to open the terminal."

    @staticmethod
    def mock_shutdown() -> str:
        logger.info("MOCK shutdown triggered — no actual shutdown")
        return ("Shutdown command received. For safety, this is a simulated "
                "shutdown. The system will not actually shut down.")

    @staticmethod
    def mock_restart() -> str:
        logger.info("MOCK restart triggered — no actual restart")
        return ("Restart command received. For safety, this is a simulated "
                "restart. The system will not actually restart.")

    @staticmethod
    def lock_screen() -> str:
        if platform.system() != "Windows":
            return "Screen lock is only supported on Windows currently."
        try:
            subprocess.run(
                ["rundll32.exe", "user32.dll,LockWorkStation"], check=True
            )
            return "Locking the screen now."
        except Exception as exc:
            logger.error("Failed to lock screen: %s", exc)
            return "I wasn't able to lock the screen."
