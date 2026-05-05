# Creator — Personal AI SaaS Factory 🏭

Your personal AI-powered SaaS company. Describe a product idea, and Creator will validate it, design the UI, let you pick the tech stack, build the full product, and deploy it live — all through Telegram or Discord.

## Architecture

```
💡 Your Idea → 🔍 Validate → 🎨 Design → 🔧 Plan → 🔨 Build → ✅ Approve → 🚀 Deploy
                                                                              
× Multiple products simultaneously
```

**6 Layers:**
- **Layer 0** — Telegram / Discord bot interface
- **Layer 1** — Commander Agent (LangGraph orchestrator)
- **Layer 2** — Specialist Agents (UI, Backend, AI, Data, QA)
- **Layer 3** — Infrastructure provisioners (Auth, Billing, DB)
- **Layer 4** — DevOps Agent (GitHub, Vercel, Netlify)
- **Layer 5** — Project memory store (pgvector)

## Quick Start

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- A Telegram bot token (from [@BotFather](https://t.me/BotFather))

### 1. Clone & Configure

```bash
cp .env.example .env
# Edit .env — at minimum set TELEGRAM_BOT_TOKEN
```

### 2. Start Infrastructure

```bash
# CPU only (works everywhere)
docker compose up -d

# With NVIDIA GPU acceleration
docker compose --profile gpu up -d
```

This starts: PostgreSQL, Redis, Ollama, LiteLLM, and Langfuse.

### 3. Pull a Local Model

```bash
docker exec creator-ollama ollama pull llama3.1:8b
docker exec creator-ollama ollama pull deepseek-coder-v2
```

### 4. Start the Agent Server

```bash
cd apps/agent-server
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### 5. Start the Telegram Bot

```bash
cd apps/telegram-bot
pip install -e .
python bot.py
```

### 6. Open Telegram and send `/start` to your bot 🚀

## LLM Configuration

**Default: Ollama (local, free, private)**

Cloud providers are opt-in. Set API keys via the bot:
```
/apikey anthropic sk-ant-...
/apikey openai sk-...
/model claude
```

## Project Structure

```
Creator/
├── apps/
│   ├── agent-server/       # FastAPI — Agent orchestration engine
│   ├── telegram-bot/       # Telegram bot interface
│   └── discord-bot/        # Discord bot interface (Phase 3)
├── config/
│   └── litellm_config.yaml # LLM provider routing
├── templates/              # SaaS starter templates
├── docker-compose.yml      # Local infrastructure
└── .env.example            # Environment configuration
```

## License

MIT
