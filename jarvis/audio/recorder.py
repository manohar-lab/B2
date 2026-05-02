"""
Jarvis Voice Assistant - Audio Recorder
Continuous microphone capture with threaded, non-blocking I/O.
"""

import threading
import queue

import pyaudio

from utils.logger import get_logger

logger = get_logger(__name__)


class AudioRecorder:
    """Captures raw PCM audio from the default microphone in a background thread."""

    def __init__(self, sample_rate: int = 16000, channels: int = 1,
                 chunk_size: int = 480):
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size       # samples per read
        self.audio_queue: queue.Queue[bytes] = queue.Queue(maxsize=500)

        self._pa = pyaudio.PyAudio()
        self._stream = None
        self._thread: threading.Thread | None = None
        self._running = False

    # ── Public API ─────────────────────────────────────────────────────

    def start(self):
        """Open the mic stream and begin background recording."""
        if self._running:
            return
        self._running = True
        default_device = self._pa.get_default_input_device_info()
        logger.info("Using microphone: %s", default_device.get("name", "Unknown"))
        
        self._stream = self._pa.open(
            format=pyaudio.paInt16,
            channels=self.channels,
            rate=self.sample_rate,
            input=True,
            frames_per_buffer=self.chunk_size,
        )
        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()
        logger.info("Microphone recording started  (%d Hz, chunk=%d)",
                     self.sample_rate, self.chunk_size)

    def get_chunk(self, timeout: float = 1.0) -> bytes | None:
        """Block up to *timeout* seconds waiting for the next audio chunk."""
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def stop(self):
        """Gracefully stop recording and release resources."""
        self._running = False
        if self._stream:
            self._stream.stop_stream()
            self._stream.close()
            self._stream = None
        logger.info("Microphone recording stopped")

    def cleanup(self):
        """Full teardown including PyAudio termination."""
        self.stop()
        self._pa.terminate()

    # ── Internals ──────────────────────────────────────────────────────

    def _record_loop(self):
        while self._running:
            try:
                data = self._stream.read(self.chunk_size,
                                         exception_on_overflow=False)
                try:
                    self.audio_queue.put_nowait(data)
                except queue.Full:
                    # Drop oldest to keep queue fresh
                    try:
                        self.audio_queue.get_nowait()
                    except queue.Empty:
                        pass
                    self.audio_queue.put_nowait(data)
            except Exception as exc:
                logger.error("Recording error: %s", exc)
                break
