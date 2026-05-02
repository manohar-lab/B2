"""
Jarvis Voice Assistant - Text-to-Speech Engine
Natural voice synthesis using edge-tts with async playback via pygame.
"""

import asyncio
from pathlib import Path

import edge_tts

from config.settings import Settings
from utils.logger import get_logger

logger = get_logger(__name__)


class EdgeTTSEngine:
    """
    Converts text to speech using Microsoft Edge TTS and plays it back
    using pygame mixer.  Supports mid-response interrupts.
    """

    def __init__(self):
        self.voice = Settings.TTS_VOICE
        self.rate = Settings.TTS_RATE
        self.volume = Settings.TTS_VOLUME
        self._is_speaking = False
        self._output_file: Path = Settings.AUDIO_CACHE_DIR / "response.mp3"
        Settings.AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self._init_pygame()

    # ── Pygame bootstrap ───────────────────────────────────────────────

    @staticmethod
    def _init_pygame():
        """Initialize pygame mixer once."""
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            logger.debug("pygame mixer initialized")
        except Exception as exc:
            logger.warning("pygame mixer init failed: %s", exc)

    # ── Public API ─────────────────────────────────────────────────────

    async def speak(self, text: str):
        """Synthesize *text* and play the resulting audio."""
        if not text:
            return

        self._is_speaking = True
        try:
            logger.info("TTS -> synthesizing %d chars with voice %s",
                         len(text), self.voice)

            communicate = edge_tts.Communicate(
                text=text,
                voice=self.voice,
                rate=self.rate,
                volume=self.volume,
            )
            await communicate.save(str(self._output_file))

            # Play in a thread so the event loop stays free
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(None, self._play_audio)

        except Exception as exc:
            logger.error("TTS error: %s", exc)
        finally:
            self._is_speaking = False

    def stop(self):
        """Interrupt playback immediately."""
        self._is_speaking = False
        try:
            import pygame
            if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
                logger.info("TTS playback interrupted")
        except Exception:
            pass

    @property
    def is_speaking(self) -> bool:
        return self._is_speaking

    # ── Internals ──────────────────────────────────────────────────────

    def _play_audio(self):
        """Blocking playback (runs inside executor thread)."""
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init()

            pygame.mixer.music.load(str(self._output_file))
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                if not self._is_speaking:
                    pygame.mixer.music.stop()
                    break
                pygame.time.wait(50)
        except Exception as exc:
            logger.error("Audio playback error: %s", exc)
        finally:
            try:
                import pygame
                pygame.mixer.music.unload()
            except Exception:
                pass
