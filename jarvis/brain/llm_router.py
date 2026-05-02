"""
Jarvis Voice Assistant - LLM Router
Hybrid routing: simple queries → Ollama (local), complex → OpenAI (cloud).
Automatic fallback between providers.
"""

from __future__ import annotations

import httpx
from openai import AsyncOpenAI

from config.settings import Settings
from brain.memory import Memory
from utils.logger import get_logger

logger = get_logger(__name__)

# Keywords that signal a "complex" query
_COMPLEX_SIGNALS = [
    "explain", "analyze", "analyse", "compare", "contrast",
    "write code", "debug", "summarize", "summarise", "translate",
    "step by step", "pros and cons", "difference between",
    "in detail", "elaborate", "comprehensive",
]


class LLMRouter:
    """
    Routes queries to local (Ollama) or cloud (OpenAI) LLMs based on
    estimated complexity, with automatic failover.
    """

    def __init__(self, memory: Memory):
        self.memory = memory

        # OpenAI client (if key is available)
        self._openai: AsyncOpenAI | None = None
        if Settings.OPENAI_API_KEY:
            self._openai = AsyncOpenAI(api_key=Settings.OPENAI_API_KEY)
            logger.info("OpenAI client initialised (model=%s)", Settings.OPENAI_MODEL)

        # Ollama endpoint
        self._ollama_url = f"{Settings.OLLAMA_BASE_URL}/api/chat"
        self._ollama_ok: bool | None = None  # lazy probe

    # ── Public API ─────────────────────────────────────────────────────

    async def route_and_respond(self, text: str) -> str:
        """Choose the best LLM and return the response string."""
        complexity = self._assess_complexity(text)
        messages = self._build_messages(text)

        # Strategy: simple → local-first, complex → cloud-first
        if complexity == "simple" and await self._is_ollama_available():
            return await self._try_ollama_then_openai(messages)
        elif self._openai:
            return await self._try_openai_then_ollama(messages)
        elif await self._is_ollama_available():
            return await self._query_ollama(messages)
        else:
            return ("I apologise, but no language model is currently available. "
                    "Please check your Ollama or OpenAI configuration.")

    # ── Complexity heuristic ───────────────────────────────────────────

    @staticmethod
    def _assess_complexity(text: str) -> str:
        text_lower = text.lower()
        if len(text.split()) > Settings.COMPLEXITY_THRESHOLD:
            return "complex"
        if any(sig in text_lower for sig in _COMPLEX_SIGNALS):
            return "complex"
        return "simple"

    # ── Message builder ────────────────────────────────────────────────

    def _build_messages(self, user_text: str) -> list[dict]:
        msgs: list[dict] = [{"role": "system", "content": Settings.SYSTEM_PROMPT}]

        # Inject memory context
        ctx = self.memory.get_context()
        if ctx:
            msgs.append({
                "role": "system",
                "content": f"Known information about the user:\n{ctx}",
            })

        # Recent conversation history (for continuity)
        for turn in self.memory.get_recent_conversations(6):
            msgs.append(turn)

        msgs.append({"role": "user", "content": user_text})
        return msgs

    # ── Provider calls ─────────────────────────────────────────────────

    async def _query_openai(self, messages: list[dict]) -> str:
        logger.info("LLM -> OpenAI (%s)", Settings.OPENAI_MODEL)
        resp = await self._openai.chat.completions.create(
            model=Settings.OPENAI_MODEL,
            messages=messages,
            max_tokens=500,
            temperature=0.7,
        )
        return resp.choices[0].message.content.strip()

    async def _query_ollama(self, messages: list[dict]) -> str:
        logger.info("LLM -> Ollama (%s)", Settings.OLLAMA_MODEL)
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                self._ollama_url,
                json={
                    "model": Settings.OLLAMA_MODEL,
                    "messages": messages,
                    "stream": False,
                },
            )
            resp.raise_for_status()
            return resp.json()["message"]["content"].strip()

    # ── Failover helpers ───────────────────────────────────────────────

    async def _try_ollama_then_openai(self, messages: list[dict]) -> str:
        try:
            return await self._query_ollama(messages)
        except Exception as exc:
            logger.warning("Ollama failed (%s), falling back to OpenAI", exc)
            if self._openai:
                return await self._query_openai(messages)
            return "I'm having trouble reaching the local model right now."

    async def _try_openai_then_ollama(self, messages: list[dict]) -> str:
        try:
            return await self._query_openai(messages)
        except Exception as exc:
            logger.warning("OpenAI failed (%s), falling back to Ollama", exc)
            if await self._is_ollama_available():
                return await self._query_ollama(messages)
            return "I'm unable to process that request at the moment."

    # ── Ollama availability probe ──────────────────────────────────────

    async def _is_ollama_available(self) -> bool:
        if self._ollama_ok is not None:
            return self._ollama_ok
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(Settings.OLLAMA_BASE_URL)
                self._ollama_ok = r.status_code == 200
        except Exception:
            self._ollama_ok = False
        logger.info("Ollama reachable: %s", self._ollama_ok)
        return self._ollama_ok
