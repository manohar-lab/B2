# 🤖 JARVIS — Hybrid Voice Assistant

A production-ready, real-time voice assistant that combines **local processing** (fast, low latency) with **cloud intelligence** (advanced reasoning). Think Iron Man's Jarvis, but running on your machine.

---

## ✨ Features

| Feature | Details |
|---------|---------|
| 🎙 **Continuous Listening** | Always-on microphone with Voice Activity Detection |
| 🗣 **Wake Word** | Say **"Hey Jarvis"** to activate |
| 🧠 **Hybrid LLM Routing** | Simple queries → Ollama (local) · Complex → OpenAI (cloud) |
| 🎯 **Intent Classification** | Detects system commands, web actions, memory ops, and chat |
| 💾 **Persistent Memory** | Remembers your name, preferences across sessions |
| 🔊 **Natural TTS** | Microsoft Edge neural voices for human-like speech |
| ⚡ **Non-blocking Pipeline** | asyncio + threading for real-time responsiveness |
| 🛑 **Interrupt Support** | Stop Jarvis mid-response with Ctrl+C |

---

## 📁 Project Structure

```
jarvis/
├── main.py                    # Orchestrator & entry point
├── config/
│   └── settings.py            # Centralized configuration
├── stt/
│   └── whisper_engine.py      # Speech-to-Text (faster-whisper)
├── tts/
│   └── edge_tts_engine.py     # Text-to-Speech (edge-tts + pygame)
├── brain/
│   ├── intent_classifier.py   # Intent detection & entity extraction
│   ├── llm_router.py          # Hybrid LLM routing with failover
│   └── memory.py              # JSON-backed persistent memory
├── actions/
│   ├── system_actions.py      # OS commands (notepad, calc, etc.)
│   ├── web_actions.py         # Browser actions (YouTube, Google, etc.)
│   └── app_actions.py         # Application launchers
├── audio/
│   ├── recorder.py            # Threaded microphone capture
│   └── vad.py                 # Voice Activity Detection (webrtcvad)
├── utils/
│   └── logger.py              # Structured logging
├── requirements.txt
├── .env.example
└── .env
```

---

## 🚀 Quick Start

### 1. Prerequisites

- **Python 3.10+**
- **Microphone** connected and working
- **(Optional)** [Ollama](https://ollama.ai/) running locally with `llama3`
- **(Optional)** OpenAI API key for cloud intelligence

### 2. Install Dependencies

```bash
cd jarvis

# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/macOS

# Install packages
pip install -r requirements.txt
```

> **Note (Windows):** If `PyAudio` fails to install, download the `.whl` from
> [Unofficial Windows Binaries](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio)
> or use `pipwin install pyaudio`.

### 3. Configure

```bash
# Copy and edit the environment file
copy .env.example .env       # Windows
# cp .env.example .env       # Linux/macOS
```

Edit `.env` with your settings:
- **OPENAI_API_KEY** — your OpenAI key (leave blank for Ollama-only mode)
- **WHISPER_MODEL** — `tiny`, `base`, `small`, `medium`, `large-v3`
- **TTS_VOICE** — any [Edge TTS voice](https://speech.platform.bing.com/consumer/speech/synthesize/readaloud/voices/list?trustedclienttoken=6A5AA1D4EAFF4E9FB37E23D68491D6F4)

### 4. Run

```bash
python main.py
```

You'll see:
```
============================================================
  🤖  JARVIS is ONLINE
  🎙  Say "hey jarvis" to activate
  ⛔  Press Ctrl+C to quit
============================================================
```

---

## 🎤 Demo Scenarios

| Say This | What Happens |
|----------|-------------|
| *"Hey Jarvis, open YouTube"* | Opens YouTube in your browser |
| *"Hey Jarvis, what is AI?"* | Routes to LLM, speaks the answer |
| *"Hey Jarvis, search for Python tutorials"* | Google search in browser |
| *"Hey Jarvis, my name is Naveen"* | Stores name in memory |
| *"Hey Jarvis, what is my name?"* | Recalls: "Your name is Naveen." |
| *"Hey Jarvis, open calculator"* | Launches Windows Calculator |
| *"Hey Jarvis, open notepad"* | Launches Notepad |

---

## ⚙️ LLM Routing Logic

```
User Query
    │
    ├── Word count > 50  ──────────────► OpenAI (cloud)
    ├── Contains "explain/analyze/…"  ─► OpenAI (cloud)
    └── Otherwise  ────────────────────► Ollama (local)
         │
         └── Ollama unavailable? ──────► Fallback to OpenAI
```

Both directions have automatic failover.

---

## 🔧 Configuration Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *(empty)* | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | Cloud model |
| `OLLAMA_MODEL` | `llama3` | Local model |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `WHISPER_MODEL` | `base` | STT model size |
| `WHISPER_DEVICE` | `cpu` | `cpu` or `cuda` |
| `WHISPER_COMPUTE_TYPE` | `int8` | Quantization type |
| `TTS_VOICE` | `en-IN-NeerjaNeural` | Edge TTS voice |
| `TTS_RATE` | `+0%` | Speech rate adjustment |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

---

## 🧠 Memory System

Memory is stored in `data/memory.json`:

```json
{
  "user_profile": {
    "name": "Naveen"
  },
  "preferences": {
    "dark mode": "true"
  },
  "conversations": [
    {"role": "user", "content": "What is AI?"},
    {"role": "assistant", "content": "AI is..."}
  ]
}
```

**Upgrade path:** Replace `Memory` class with a vector DB backend (ChromaDB, Pinecone) by implementing the same `store/recall/get_context` interface.

---

## 📜 License

MIT
