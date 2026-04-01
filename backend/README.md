# Fake News Detector Backend

Multi-agent fake news detection system using LangGraph and Google Gemini.

## Features

- **Claim Extraction**: Automatically extracts verifiable claims from text
- **Multi-Source Search**: Uses DuckDuckGo, Tavily, and Google Fact Check API
- **Evidence Gathering**: Scrapes and analyzes sources for supporting/refuting evidence
- **Confidence Scoring**: Provides detailed confidence scores with explanations

## Installation

```bash
# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install package
pip install -e .

# For development
pip install -e ".[dev]"
```

## Configuration

Create a `.env` file with your API keys:

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key  # Optional
GOOGLE_FACTCHECK_API_KEY=your_google_api_key  # Optional
```

## Running

```bash
uvicorn app.main:app --reload --port 8000
```

## API Endpoints

- `POST /api/v1/verify` - Submit content for verification (async)
- `GET /api/v1/verify/{id}` - Get verification result
- `POST /api/v1/verify/sync` - Synchronous verification
- `GET /api/v1/history` - Get verification history
