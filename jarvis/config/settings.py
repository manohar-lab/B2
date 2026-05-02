"""
Jarvis Voice Assistant - Configuration Settings
Centralized configuration with environment variable support.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application-wide configuration."""

    # ── Paths ──────────────────────────────────────────────────────────
    BASE_DIR = Path(__file__).parent.parent
    MEMORY_FILE = BASE_DIR / "data" / "memory.json"
    AUDIO_CACHE_DIR = BASE_DIR / "data" / "audio_cache"
    LOG_DIR = BASE_DIR / "logs"

    # ── Audio ──────────────────────────────────────────────────────────
    SAMPLE_RATE = 16000
    CHANNELS = 1
    CHUNK_DURATION_MS = 30          # VAD frame duration (10, 20, or 30 ms)
    CHUNK_SIZE = int(SAMPLE_RATE * CHUNK_DURATION_MS / 1000)  # 480 samples

    # ── VAD ────────────────────────────────────────────────────────────
    VAD_AGGRESSIVENESS = 2          # 0 (least) to 3 (most aggressive)
    SILENCE_THRESHOLD = 1.5         # seconds of silence → end of utterance
    MIN_SPEECH_DURATION = 0.5       # ignore speech shorter than this
    PRE_SPEECH_BUFFER_SIZE = 10     # ring-buffer frames kept before speech

    # ── Wake Word ──────────────────────────────────────────────────────
    WAKE_WORD = "hey jarvis"
    WAKE_WORD_TIMEOUT = 10.0        # seconds to listen after wake word

    # ── STT (faster-whisper) ───────────────────────────────────────────
    WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
    WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
    WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

    # ── TTS (edge-tts) ────────────────────────────────────────────────
    TTS_VOICE = os.getenv("TTS_VOICE", "en-IN-NeerjaNeural")
    TTS_RATE = os.getenv("TTS_RATE", "+0%")
    TTS_VOLUME = os.getenv("TTS_VOLUME", "+0%")

    # ── LLM ────────────────────────────────────────────────────────────
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    COMPLEXITY_THRESHOLD = 50       # word-count boundary for routing

    # ── System ─────────────────────────────────────────────────────────
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # ── Personality ────────────────────────────────────────────────────
    SYSTEM_PROMPT = (
        "You are Jarvis, an advanced AI assistant inspired by the iconic AI "
        "from Iron Man. Your personality traits:\n"
        "- Polite and slightly formal\n"
        "- Concise (1-3 sentences unless asked for detail)\n"
        "- Helpful, proactive, and intelligent\n"
        "- Occasionally witty but never sarcastic\n"
        "If you know the user's name, use it naturally."
    )

    @classmethod
    def ensure_dirs(cls):
        """Create required directories if they don't exist."""
        cls.MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        cls.AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cls.LOG_DIR.mkdir(parents=True, exist_ok=True)
