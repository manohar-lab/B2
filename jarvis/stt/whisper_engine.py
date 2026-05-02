"""
Jarvis Voice Assistant - Speech-to-Text Engine
Local transcription using faster-whisper for low-latency STT.
"""

import numpy as np
from faster_whisper import WhisperModel

from config.settings import Settings
from utils.logger import get_logger

logger = get_logger(__name__)


class WhisperEngine:
    """Wrapper around faster-whisper for streaming-friendly transcription."""

    def __init__(self):
        logger.info(
            "Loading Whisper model '%s' (device=%s, compute=%s) …",
            Settings.WHISPER_MODEL,
            Settings.WHISPER_DEVICE,
            Settings.WHISPER_COMPUTE_TYPE,
        )
        self.model = WhisperModel(
            Settings.WHISPER_MODEL,
            device=Settings.WHISPER_DEVICE,
            compute_type=Settings.WHISPER_COMPUTE_TYPE,
        )
        logger.info("Whisper model ready")

    def transcribe(self, audio_bytes: bytes) -> str:
        """
        Transcribe raw 16-bit PCM audio to text.

        Args:
            audio_bytes: Raw PCM bytes (16-bit, mono, 16 kHz).

        Returns:
            Transcribed text string (may be empty).
        """
        # Convert raw PCM → float32 normalized [-1.0, 1.0]
        audio_np = (
            np.frombuffer(audio_bytes, dtype=np.int16)
            .astype(np.float32) / 32768.0
        )

        if len(audio_np) == 0:
            return ""

        segments, info = self.model.transcribe(
            audio_np,
            language="en",
            beam_size=5,
            vad_filter=True,
            without_timestamps=True,
        )

        text = " ".join(seg.text for seg in segments).strip()
        if text:
            logger.info("STT -> \"%s\"  (%.1fs audio, lang_prob=%.2f)",
                         text, info.duration, info.language_probability)
        return text
