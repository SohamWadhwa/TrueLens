# Fake News Detection System

A multi-agent AI system for detecting fake news and verifying claims using LangGraph, Google Gemini 2.5 Flash, and multiple search sources.

## Features

- **Multi-Agent Architecture**: Uses LangGraph to orchestrate specialized AI agents
- **Claim Extraction**: Automatically identifies verifiable factual claims from text
- **Multi-Source Search**: Searches DuckDuckGo, Tavily, and Google Fact Check API
- **Evidence Analysis**: Gathers and analyzes evidence from multiple sources
- **Confidence Scoring**: Provides verdicts with explained confidence scores
- **Modern UI**: React + Tailwind CSS frontend with dark mode support

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     React + Tailwind Frontend               │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI Backend                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                  LangGraph Workflow                   │   │
│  │  Claim Extractor → Web Searcher → Evidence Gatherer  │   │
│  │         ↓              ↓               ↓              │   │
│  │              Verifier (Orchestrator) ← Scorer         │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## Tech Stack

**Backend:**
- Python 3.11+
- FastAPI
- LangGraph
- LangChain + Google Gemini 2.5 Flash
- SQLAlchemy (async) + SQLite

**Frontend:**
- React 18
- Tailwind CSS
- Vite
- Axios

**Tools & APIs:**
- Google Gemini 2.5 Flash (LLM)
- DuckDuckGo Search (unlimited, free)
- Tavily Search (1000/month free)
- Google Fact Check API (10,000/day free)

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- API Keys:
  - Google AI Studio API Key (for Gemini)
  - Tavily API Key (optional, for enhanced search)
  - Google Fact Check API Key (optional)

### Setup

1. **Clone and setup backend:**

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -e .

# Copy environment file
copy .env.example .env  # Windows
# cp .env.example .env  # Linux/Mac

# Edit .env with your API keys
```

2. **Setup frontend:**

```bash
cd frontend
npm install
```

3. **Configure API Keys:**

Edit `backend/.env`:
```env
GEMINI_API_KEY=your_google_ai_api_key
TAVILY_API_KEY=your_tavily_key  # Optional
GOOGLE_FACTCHECK_API_KEY=your_factcheck_key  # Optional
```

### Running Locally

**Terminal 1 - Backend:**
```bash
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

Open http://localhost:5173 in your browser.

### Using Docker

```bash
# Set environment variables
export GEMINI_API_KEY=your_key
export TAVILY_API_KEY=your_key  # Optional
export GOOGLE_FACTCHECK_API_KEY=your_key  # Optional

# Build and run
docker-compose up --build
```

Open http://localhost in your browser.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/verify` | POST | Submit text for async verification |
| `/api/verify/sync` | POST | Submit text for sync verification (waits) |
| `/api/verify/{id}` | GET | Get verification status/results |
| `/api/history` | GET | Get verification history |
| `/api/history/{id}` | DELETE | Delete verification |
| `/health` | GET | Health check |

## How It Works

1. **Claim Extraction**: Gemini 2.5 Flash identifies verifiable factual claims from input text
2. **Web Search**: For each claim, searches DuckDuckGo and Google Fact Check API
3. **Evidence Gathering**: Scrapes top search results, analyzes content relevance
4. **Verdict Generation**: Analyzes evidence, generates confidence score and explanation
5. **Re-search (optional)**: If confidence is low, re-searches with Tavily for better results

## Verdicts

| Verdict | Description |
|---------|-------------|
| **True** | Claim is accurate and well-supported |
| **False** | Claim is inaccurate or fabricated |
| **Misleading** | Contains truth but presented deceptively |
| **Partially True** | Some aspects true, others false |
| **Unverifiable** | Cannot determine due to lack of evidence |

## Rate Limits

Free tier sustainable capacity: ~30-50 verifications/day

| Service | Free Limit |
|---------|-----------|
| Gemini 2.5 Flash | 15 RPM, 1M tokens/day |
| DuckDuckGo | Unlimited (unofficial) |
| Tavily | 1,000/month |
| Google Fact Check | 10,000/day |

## Project Structure

```
v2/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph agents
│   │   ├── api/             # FastAPI routes
│   │   ├── db/              # Database layer
│   │   ├── llm/             # Gemini client
│   │   ├── models/          # Pydantic schemas
│   │   ├── tools/           # Search & scraping tools
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── hooks/           # Custom hooks
│   │   ├── pages/           # Page components
│   │   └── services/        # API client
│   └── package.json
└── docker-compose.yml
```

## License

MIT
