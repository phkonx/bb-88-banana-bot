# 🍌 BB-88 Banana Bot

A resilient Telegram chatbot with a personality — *Boss Banana*, a cheerful Chinese street-mentor from Malaysia dishing out advice in a mix of Chinese and English. Built in Python as a fun hands-on study in fault-tolerant AI architecture.

The interesting part isn't the banana. But what's behind making it work and sound natural: a reslilient multi-provider AI backend, and per-user memory that survives even when the bot switches AI providers mid-conversation.

---

## What makes it interesting

**Three-provider failover chain.** The bot doesn't depend on a single AI provider. It tries Google Gemini first, falls through to Groq if that fails, then Cerebras — and only if all three are down does the user see a graceful fallback message. Rate limits, outages, and silently-retired models (all of which happened during development) get handled automatically. No single point of failure.

**Provider-agnostic memory.** Conversation history lives in the bot's own neutral format, not inside any one AI provider. So when the failover chain switches from Gemini to Groq mid-chat, the new provider picks up with full context — the handoff is invisible to the user. The memory *is* what makes the failover seamless.

**Per-user context.** Each user gets their own independent conversation history, keyed by Telegram chat ID. Histories never bleed between users. A sliding window keeps the last several messages so context stays rich while cost and token usage stay bounded.

**Input safety.** Incoming messages are length-capped to protect against oversized pastes blowing past the most context-constrained provider in the chain.

---

## Architecture

```
Telegram message
      │
      ▼
 handle_message ──► per-user history (dict keyed by chat_id)
      │                  │
      │                  ▼
      │            sliding window (last N messages)
      ▼
 handle_response (router)
      │
      ├──► try_gemini    ─┐
      ├──► try_groq       ├─ first success wins; failures fall through
      └──► try_cerebras  ─┘
      │
      ▼
  reply to user
```

Each provider is wrapped in a function with an identical signature — `messages in, string out` — so the router can treat them interchangeably. Internally each one translates the neutral message format into its provider's specific dialect (Gemini uses a different shape than the OpenAI-compatible Groq and Cerebras).

---

## Tech stack

- **Python** (async/await throughout)
- **python-telegram-bot** — Telegram integration
- **Google Gemini**, **Groq**, **Cerebras** — the three AI providers
- **python-dotenv** — secret management

---

## Setup

1. **Clone and enter the project**
   ```bash
   git clone <your-repo-url>
   cd bb-88-banana-bot
   ```

2. **Create a virtual environment and install dependencies**
   ```bash
   python3 -m venv venv
   source venv/bin/activate        # on Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Set up your secrets**

   Copy the example file and fill in your own keys:
   ```bash
   cp .env.example .env
   ```

   Then edit `.env` with your credentials:
   - `TELEGRAM_TOKEN` — from [@BotFather](https://t.me/BotFather) on Telegram
   - `GEMINI_API_KEY` — from [Google AI Studio](https://aistudio.google.com)
   - `GROQ_API_KEY` — from [Groq Console](https://console.groq.com)
   - `CEREBRAS_API_KEY` — from [Cerebras Cloud](https://cloud.cerebras.ai)

   All four providers offer free tiers (no credit card required for Gemini, Groq, and Cerebras).

4. **Run the bot**
   ```bash
   python main.py
   ```

   Then message your bot on Telegram.

---

## Roadmap (v2)

The current build is intentionally scoped to a solid, resilient text bot. Natural next extensions:

- **Long-term memory via running summaries.** Right now memory is a sliding window of recent messages. A v2 would distill older messages into a running per-user summary so details mentioned early in a long conversation persist indefinitely — without unbounded token growth.

- **Persistent storage across restarts.** Memory currently lives in-process and resets when the bot restarts. Moving it to a database would make conversations durable.

- **Multimodal input.** The current pipeline is text-only. Image support would route photos to a vision-capable provider (Gemini); voice support would add a transcription step (speech-to-text) ahead of the existing text pipeline, and optionally text-to-speech on the way out. Both are new branches above the current router rather than changes to it.

- **Webhooks for deployment.** The bot currently uses long-polling, which is ideal for local development. A hosted deployment would switch to webhooks (Telegram pushes updates to a public HTTPS endpoint) for efficiency at scale.

- **Use Python's logging module.** Right now the error handler and provider functions print to the terminal. A production quality project would use Python's logging module instead.
---

## Notes

This project was built as a learning exercise in resilient system design — handling real-world API failures (rate limits, outages, deprecated models) gracefully rather than assuming the happy path. Every failure mode in the failover chain was one encountered during development.
