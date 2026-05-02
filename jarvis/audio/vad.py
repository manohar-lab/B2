"""
Jarvis Voice Assistant - Voice Activity Detection
Uses webrtcvad to segment speech from silence in a streaming fashion.
"""

from collections import deque

import numpy as np

from utils.logger import get_logger

logger = get_logger(__name__)

try:
    import webrtcvad
    HAS_WEBRTCVAD = True
except ImportError:
    HAS_WEBRTCVAD = False
    logger.warning("webrtcvad not installed. Falling back to simple energy-based VAD.")


class VoiceActivityDetector:
    """
    Streaming VAD that accumulates speech frames and returns a complete
    utterance (as raw PCM bytes) once trailing silence exceeds a threshold.
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        frame_duration_ms: int = 30,
        aggressiveness: int = 2,
        silence_threshold: float = 1.5,
        min_speech_duration: float = 0.5,
        ring_buffer_size: int = 10,
    ):
        self.vad = webrtcvad.Vad(aggressiveness) if HAS_WEBRTCVAD else None
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.silence_threshold = silence_threshold
        self.min_speech_duration = min_speech_duration

        # Ring buffer keeps pre-speech frames so we don't clip the start
        self._ring_buffer: deque = deque(maxlen=ring_buffer_size)

        # Internal state
        self._in_speech = False
        self._speech_frames: list[bytes] = []
        self._silence_count = 0

    # ── Public API ─────────────────────────────────────────────────────

    def process_chunk(self, chunk: bytes) -> bytes | None:
        """
        Feed a single audio frame (30 ms of 16-bit PCM).

        Returns:
            Concatenated speech bytes when an utterance ends, else None.
        """
        try:
            if HAS_WEBRTCVAD:
                is_speech = self.vad.is_speech(chunk, self.sample_rate)
            else:
                # Fallback: simple adaptive RMS energy thresholding
                audio_data = np.frombuffer(chunk, dtype=np.int16).astype(np.float32)
                rms = float(np.sqrt(np.mean(np.square(audio_data))))
                
                # Adaptive baseline
                if not hasattr(self, '_baseline_rms'):
                    self._baseline_rms = rms if rms > 1.0 else 10.0
                
                # Update baseline slowly, only if not currently a sudden spike
                if rms < self._baseline_rms * 3:
                    self._baseline_rms = 0.99 * self._baseline_rms + 0.01 * rms
                
                # Highly sensitive threshold
                threshold = self._baseline_rms * 1.5 + 20
                is_speech = rms > threshold
                
                # Failsafe: max utterance duration (e.g. 10 seconds)
                if self._in_speech and len(self._speech_frames) * self.frame_duration_ms > 10000:
                    is_speech = False
        except Exception as e:
            logger.error(f"VAD error: {e}")
            return None

        if not self._in_speech:
            # ── Waiting for speech to begin ────────────────────────────
            self._ring_buffer.append((chunk, is_speech))
            voiced_count = sum(1 for _, s in self._ring_buffer if s)

            if voiced_count > 0.8 * self._ring_buffer.maxlen:
                self._in_speech = True
                self._speech_frames = [f for f, _ in self._ring_buffer]
                self._silence_count = 0
                self._ring_buffer.clear()
                logger.debug("Speech onset detected")
        else:
            # ── Inside a speech segment ────────────────────────────────
            self._speech_frames.append(chunk)

            if not is_speech:
                self._silence_count += 1
                silence_sec = (self._silence_count * self.frame_duration_ms) / 1000.0

                if silence_sec >= self.silence_threshold:
                    speech_sec = (len(self._speech_frames)
                                  * self.frame_duration_ms / 1000.0)
                    if speech_sec >= self.min_speech_duration:
                        logger.debug("Utterance complete (%.1fs speech)", speech_sec)
                        audio = b"".join(self._speech_frames)
                        self.reset()
                        return audio
                    else:
                        # Too short → discard
                        self.reset()
            else:
                self._silence_count = 0

        return None

    def reset(self):
        """Clear all accumulated state."""
        self._in_speech = False
        self._speech_frames.clear()
        self._silence_count = 0
        self._ring_buffer.clear()
