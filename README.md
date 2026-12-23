# Local AI Chat

A lightweight, **100% private ChatGPT-style desktop app** for your local LLMs. Works on **Windows, Linux (Kali, Ubuntu, etc.), and macOS**, starts only when you launch it (no background bloat at startup), and supports **any** local AI backend.

## Supported Local AI Backends
Switch anytime from **Settings (⚙)** in the app:
- **Ollama** (`http://127.0.0.1:11434`) — auto-starts `ollama serve` on demand and pre-warms your default model
- **LM Studio** (`http://127.0.0.1:1234/v1`)
- **llama.cpp / `llama-server`** (`http://127.0.0.1:8080/v1`)
- **Custom OpenAI-Compatible APIs** — vLLM, KoboldCpp, Jan, LocalAI, Text Generation WebUI, or any custom URL + optional API key

## Features
- **Standalone Native Window:** Runs via `pywebview` (isolated from your main browser tabs/downloads), with automatic `--app` browser fallback if `pywebview` isn't installed.
- **Themes & Customization:** Dark (ChatGPT), Light (Frosted Glass), Midnight Emerald, and Terminal Hacker themes, plus Compact/Normal/Large font sizes.
- **Personas & Model Controls:** Built-in system prompt presets (General, Coding Expert, Security/Kali Analyst, Concise) or custom system prompt + Temperature slider.
- **Productivity Tools:** Attach text/code files (`📎`), search chat history, regenerate responses, copy code blocks with one click, and export chats to Markdown (`.md`).

---

## Quick Start (Windows, Linux / Kali, macOS)

### 1. Clone the repository
```bash
git clone https://github.com/harday44/Local-ai-chat-.git
cd Local-ai-chat-
```

### 2. Install optional native window support
*(Python 3.9+ required; `pywebview` gives a dedicated desktop window instead of a browser window)*
```bash
pip install -r requirements.txt
```

### 3. Create your Desktop / App Menu Shortcut
Run the cross-platform installer once:
```bash
python install.py
```
- **Windows:** Creates `Local AI Chat.lnk` on your Desktop and Start Menu (with `Ctrl+Alt+L` hotkey).
- **Linux / Kali:** Creates `local-ai-chat.desktop` in `~/.local/share/applications/` and `~/Desktop/`.
- **macOS:** Creates `Local AI Chat.command` on your Desktop.

### 4. Configure your Local AI
Click **⚙ Settings** in the bottom-left corner to choose **Ollama**, **LM Studio**, **llama.cpp**, or a **Custom** endpoint, pick your model, and customize your theme/persona.
