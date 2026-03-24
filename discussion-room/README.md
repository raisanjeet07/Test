# Discussion Room — Expert Review

An interactive discussion room where AI expert personas ask deep, probing questions to stress-test your ideas and decisions.

## How It Works

1. **Present your topic** — Describe a decision, architecture choice, or idea you want evaluated.
2. **Experts ask questions** — AI personas with different expertise areas ask pointed, expert-level questions about your decision.
3. **You respond** — Answer their questions, and they'll dig deeper based on your answers.
4. **Multi-round discussion** — The conversation goes back and forth, with experts building on your answers to uncover blind spots.

## Expert Personas

| Expert | Role | Focus Area |
|--------|------|------------|
| Priya Sharma | Security Architect | Attack vectors, token security, compliance |
| Alex Chen | System Design Lead | Scale, failure modes, architectural trade-offs |
| Marcus Johnson | Senior Backend Engineer | Implementation edge cases, migration, testing |
| Sarah Kim | Senior Product Manager | User impact, business metrics, conversion |
| Jordan Rivera | DevOps/SRE Lead | Operations, monitoring, incident response |

## Setup

### Prerequisites
- Python 3.10+
- An OpenAI API key

### Installation

```bash
cd discussion-room/backend
pip install -r requirements.txt
```

### Configuration

Set your OpenAI API key as an environment variable:

```bash
export OPENAI_API_KEY=sk-your-key-here
```

Optionally set the model (defaults to `gpt-4o-mini`):

```bash
export OPENAI_MODEL=gpt-4o
```

### Running

```bash
cd discussion-room/backend
python app.py
```

Then open http://localhost:8000 in your browser.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/personas` | List all expert personas |
| POST | `/api/discussions` | Create a new discussion (triggers initial expert questions) |
| GET | `/api/discussions` | List all discussions |
| GET | `/api/discussions/{id}` | Get a specific discussion with full message history |
| POST | `/api/discussions/{id}/respond` | Send your reply (triggers next round of expert questions) |
| POST | `/api/discussions/{id}/ask-specific` | Ask specific experts to weigh in |

## Example Flow

**You:** "I want to implement JWT-based authentication for my e-commerce platform"

**Priya (Security):** "If a user's JWT access token is stolen, how will you invalidate it before it expires? Since JWTs are stateless, you can't revoke them without adding server-side state — doesn't that defeat the purpose of going stateless?"

**Alex (System Design):** "When your auth service goes down for 30 seconds during peak traffic, every service that needs to validate tokens will fail. How are you planning to handle token validation in a degraded state?"

**Marcus (Backend):** "When a user is in the middle of a multi-step checkout and their access token expires between step 2 and step 3, how does your refresh flow work without losing the cart state?"

You answer, and they dig deeper...
