"""
╔══════════════════════════════════════════════════════════════════════╗
║  JARVIS — Hybrid Voice Assistant                                     ║
║  Real-time speech pipeline with local + cloud intelligence           ║
╚══════════════════════════════════════════════════════════════════════╝

Main orchestrator:  mic → VAD → STT → Intent → Action/LLM → TTS → speaker
"""

from __future__ import annotations

import asyncio
import signal
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from config.settings import Settings
from utils.logger import get_logger

from audio.recorder import AudioRecorder
from audio.vad import VoiceActivityDetector
from stt.whisper_engine import WhisperEngine
from tts.edge_tts_engine import EdgeTTSEngine
from brain.intent_classifier import (
    IntentClassifier,
    SYSTEM_CONTROL, WEB_ACTION, MEMORY_STORE, MEMORY_RECALL, GENERAL_CHAT,
)
from brain.memory import Memory
from brain.llm_router import LLMRouter
from actions.system_actions import SystemActions
from actions.web_actions import WebActions
from actions.app_actions import AppActions
from ui.overlay import JarvisUI

logger = get_logger("jarvis.main")


class Jarvis:
    """
    Main orchestrator for the Jarvis voice assistant.

    State machine:
        IDLE       → listening for wake word
        LISTENING  → wake word heard, capturing command
        PROCESSING → running intent + action/LLM pipeline
        SPEAKING   → TTS playback in progress
    """

    def __init__(self):
        Settings.ensure_dirs()

        logger.info("=" * 60)
        logger.info("  JARVIS initialising ...")
        logger.info("=" * 60)

        # ── Components ─────────────────────────────────────────────────
        self.recorder = AudioRecorder(
            sample_rate=Settings.SAMPLE_RATE,
            channels=Settings.CHANNELS,
            chunk_size=Settings.CHUNK_SIZE,
        )
        self.vad = VoiceActivityDetector(
            sample_rate=Settings.SAMPLE_RATE,
            frame_duration_ms=Settings.CHUNK_DURATION_MS,
            aggressiveness=Settings.VAD_AGGRESSIVENESS,
            silence_threshold=Settings.SILENCE_THRESHOLD,
            min_speech_duration=Settings.MIN_SPEECH_DURATION,
            ring_buffer_size=Settings.PRE_SPEECH_BUFFER_SIZE,
        )
        self.stt = WhisperEngine()
        self.tts = EdgeTTSEngine()
        self.intent_classifier = IntentClassifier()
        self.memory = Memory()
        self.llm = LLMRouter(self.memory)
        self.ui = JarvisUI()

        # Thread pool for blocking STT work
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="jarvis")

        # State
        self._running = False
        self._awaiting_command = False
        self._wake_time: float = 0.0

        logger.info("All subsystems ready")

    # ══════════════════════════════════════════════════════════════════
    #  MAIN LOOP
    # ══════════════════════════════════════════════════════════════════

    async def run(self):
        """Start the assistant event loop."""
        self._running = True
        self.ui.start()
        self.recorder.start()

        logger.info("[MIC] Jarvis is online. Say \"%s\" to begin.",
                     Settings.WAKE_WORD)
        print("\n" + "=" * 60)
        print(f"  [JARVIS] is ONLINE")
        print(f"  [MIC] Say \"{Settings.WAKE_WORD}\" to activate")
        print(f"  [STOP] Press Ctrl+C to quit")
        print("=" * 60 + "\n")

        try:
            while self._running:
                # Non-blocking: get next audio chunk
                chunk = await asyncio.get_running_loop().run_in_executor(
                    self._executor, self.recorder.get_chunk, 0.5
                )
                if chunk is None:
                    continue

                # Feed VAD
                utterance = self.vad.process_chunk(chunk)
                if utterance is None:
                    # Check wake-word timeout
                    if (self._awaiting_command
                            and time.time() - self._wake_time > Settings.WAKE_WORD_TIMEOUT):
                        logger.info("Wake-word timeout — returning to idle")
                        self._awaiting_command = False
                        self.ui.set_state("IDLE")
                    continue

                # ── We have a complete utterance ───────────────────────
                await self._handle_utterance(utterance)

        except asyncio.CancelledError:
            logger.info("Main loop cancelled")
        finally:
            self._shutdown()

    # ══════════════════════════════════════════════════════════════════
    #  UTTERANCE PIPELINE
    # ══════════════════════════════════════════════════════════════════

    async def _handle_utterance(self, audio_bytes: bytes):
        """Full pipeline: STT → intent → action/LLM → TTS."""

        # 1. Speech-to-Text (run in thread to avoid blocking)
        loop = asyncio.get_running_loop()
        text = await loop.run_in_executor(
            self._executor, self.stt.transcribe, audio_bytes
        )

        if not text:
            return

        text_lower = text.lower().strip()

        # 2. Wake-word gate
        if not self._awaiting_command:
            wake_words = [Settings.WAKE_WORD, "hey jarvis", "okay jarvis", "ok jarvis", "hi jarvis", "jarvis"]
            found_wake_word = None
            for w in wake_words:
                if w in text_lower:
                    found_wake_word = w
                    break
                    
            if found_wake_word:
                self._awaiting_command = True
                self._wake_time = time.time()
                # Extract command after wake word (if any)
                after_wake = text_lower.split(found_wake_word, 1)[1].strip()
                after_wake = after_wake.lstrip(" ,.?!")
                if after_wake:
                    text = after_wake
                else:
                    logger.info("Wake word detected - listening for command ...")
                    print("  [WAIT] Listening ...")
                    self.ui.set_state("LISTENING")
                    await self.tts.speak("Yes? How can I help you?")
                    return
            else:
                # No wake word and not in command mode -> ignore
                return

        # Reset wake timer on every recognised command
        self._wake_time = time.time()
        self.ui.set_state("THINKING")

        logger.info("Command: \"%s\"", text)
        print(f"  [YOU]: {text}")

        # 3. Classify intent
        intent, entities = self.intent_classifier.classify(text)

        # 4. Execute
        response = await self._dispatch(intent, entities, text)

        # 5. Respond
        logger.info("Response: \"%s\"", response)
        print(f"  [JARVIS]: {response}")

        # Store conversation
        self.memory.add_conversation("user", text)
        self.memory.add_conversation("assistant", response)

        # 6. Speak
        self.ui.set_state("SPEAKING")
        await self.tts.speak(response)
        self.ui.set_state("LISTENING")

    # ══════════════════════════════════════════════════════════════════
    #  INTENT DISPATCH
    # ══════════════════════════════════════════════════════════════════

    async def _dispatch(self, intent: str, entities: dict, raw_text: str) -> str:
        """Route an intent to the correct handler."""

        if intent == SYSTEM_CONTROL:
            action = entities.get("action", raw_text)
            return SystemActions.execute(action)

        elif intent == WEB_ACTION:
            action = entities.get("action", "")
            query = entities.get("query", "")
            return WebActions.execute(action, query)

        elif intent == MEMORY_STORE:
            return self._handle_memory_store(entities)

        elif intent == MEMORY_RECALL:
            return self._handle_memory_recall()

        elif intent == GENERAL_CHAT:
            return await self.llm.route_and_respond(raw_text)

        return "I'm not sure how to handle that."

    # ── Memory helpers ─────────────────────────────────────────────────

    def _handle_memory_store(self, entities: dict) -> str:
        if "user_name" in entities:
            name = entities["user_name"]
            self.memory.store("name", name)
            return f"Noted. I'll remember your name, {name}."

        if "preference" in entities:
            pref = entities["preference"]
            self.memory.store(pref, "true", category="preferences")
            return f"Got it, I've noted that you like {pref}."

        return "I'll remember that."

    def _handle_memory_recall(self) -> str:
        name = self.memory.recall("name")
        if name:
            return f"Your name is {name}."

        return "I don't have your name stored yet. What should I call you?"

    # ══════════════════════════════════════════════════════════════════
    #  LIFECYCLE
    # ══════════════════════════════════════════════════════════════════

    def _shutdown(self):
        """Clean up all resources."""
        logger.info("Shutting down Jarvis …")
        self._running = False
        self.tts.stop()
        self.recorder.cleanup()
        self._executor.shutdown(wait=False)
        logger.info("Jarvis offline.")


# ══════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════

def main():
    jarvis = Jarvis()

    # Graceful Ctrl+C handling
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    def _signal_handler():
        logger.info("Interrupt received")
        jarvis._running = False

    try:
        if sys.platform != "win32":
            loop.add_signal_handler(signal.SIGINT, _signal_handler)
            loop.add_signal_handler(signal.SIGTERM, _signal_handler)
    except NotImplementedError:
        pass  # Windows — handled by KeyboardInterrupt below

    try:
        loop.run_until_complete(jarvis.run())
    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt — exiting")
        jarvis._running = False
    finally:
        loop.close()


if __name__ == "__main__":
    main()
