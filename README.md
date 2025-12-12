# TalentScout AI

> AI-powered conversational hiring assistant that conducts intelligent candidate screening through natural language interactions.

TalentScout AI is a full-stack application that automates the initial stages of candidate evaluation using Large Language Models. It collects candidate information through a conversational interface, validates responses in real-time, and provides structured feedback—all while maintaining a professional, engaging experience.

## ✨ Key Features

- **Intelligent Conversation Flow** - Multi-stage screening process (greeting → info collection → experience discussion → closing)
- **Real-time Information Extraction** - LLM-powered extraction of candidate details (name, email, phone, location, experience, position, tech stack)
- **Dynamic Validation** - Context-aware validation with helpful feedback for incomplete or invalid responses
- **Session Management** - Persistent conversation sessions with automatic data storage
- **Modern Glassmorphic UI** - Clean, responsive interface with real-time profile building and progress tracking
- **Privacy-First** - All sensitive data stays in your infrastructure; anonymized session logs

## 🏗️ Architecture

```
┌─────────────────┐
│   Frontend      │  Vanilla JS + Modern CSS
│  (Glassmorphic) │  Real-time chat interface
└────────┬────────┘
         │ REST API
         ↓
┌─────────────────┐
│   FastAPI       │  Python 3.10+
│   Backend       │  CORS-enabled API
└────────┬────────┘
         │
    ┌────┴────┬──────────┬──────────┐
    ↓         ↓          ↓          ↓
┌────────┐ ┌────────┐ ┌─────────┐ ┌─────────┐
│Candidate│ │  LLM   │ │Storage  │ │ Prompts │
│Service  │ │Service │ │Service  │ │ System  │
└────────┘ └────┬───┘ └─────────┘ └─────────┘
                │
                ↓
        ┌───────────────┐
        │  OpenRouter   │  LLM Provider
        │  (or local)   │  (configurable)
        └───────────────┘
```

## 📁 Project Structure

```
ai_app/
├── backend/
│   ├── main.py                 # FastAPI app with endpoints
│   ├── config.py               # Environment configuration
│   ├── models.py               # Pydantic models & schemas
│   ├── prompts.py              # LLM prompt templates
│   ├── requirements.txt        # Python dependencies
│   ├── services/
│   │   ├── candidate_service.py  # Screening logic & state machine
│   │   ├── llm_service.py        # LLM API integration
│   │   └── storage_service.py    # JSON-based session storage
│   ├── utils/
│   │   └── text_processor.py     # Text utilities
│   └── tests/
│       ├── test_main.py          # API endpoint tests
│       └── test_openrouter.py    # LLM integration tests
├── frontend/
│   ├── index.html              # Single-page application
│   ├── css/
│   │   └── styles.css          # Glassmorphic design system
│   └── js/
│       └── app.js              # Chat UI, API calls, state management
├── data/                       # Session storage (auto-created)
├── docker-compose.yml          # Container orchestration
├── Dockerfile                  # Multi-stage build
├── .env                        # Environment variables (create this)
└── README.md                   # You are here
```

## 🚀 Quick Start

### Option 1: Run with Docker (Recommended)

**Prerequisites:**
- Docker 20.10+ 
- Docker Compose v2+

**Steps:**

1. **Clone and configure**
   ```bash
   git clone <your-repo-url>
   cd ai_app
   ```

2. **Create `.env` file in project root**
   ```bash
   cat > .env << 'EOF'
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   LLM_MODEL=openai/gpt-4o-mini
   DEBUG=False
   DATA_DIR=/app/data
   EOF
   ```

3. **Build and run**
   ```bash
   docker compose up --build
   ```

4. **Access the application**
   - Frontend: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Health Check: http://localhost:8000/api/health

5. **View logs**
   ```bash
   # Follow all logs
   docker compose logs -f
   
   # Just the application
   docker compose logs -f talentscout
   ```

6. **Stop and cleanup**
   ```bash
   # Stop containers
   docker compose down
   
   # Remove volumes and data
   docker compose down -v
   ```

### Option 2: Local Development

**Prerequisites:**
- Python 3.10+
- pip 

**Steps:**

1. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. **Configure environment**
   
   Create `.env` in project root:
   ```bash
   OPENROUTER_API_KEY=your_api_key
   LLM_MODEL=openai/gpt 
   DEBUG=True
   DATA_DIR=./data
   ```

4. **Run the server**
   ```bash
   # From project root
   uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. **Access the application**
   - Frontend: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## ⚙️ Configuration

All configuration is managed via environment variables loaded from ` .env `
**Recommended Models:**
- `openai/gpt-4o-mini` - Fast, cost-effective
- `openai/gpt-4o` - Higher quality reasoning
- `anthropic/claude-3.5-sonnet` - Excellent at structured extraction

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Serve frontend application |
| GET | `/api/health` | Health check |
| POST | `/api/sessions` | Create new conversation session |
| POST | `/api/chat` | Send message and get AI response |
| POST | `/api/sessions/{session_id}/close` | End session & get summary |

**Example Session Flow:**

```bash
# 1. Create session
curl -X POST http://localhost:8000/api/sessions

# 2. Send message
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "abc123", "message": "Hi, my name is John Doe"}'

# 3. Close session
curl -X POST http://localhost:8000/api/sessions/abc123/close
```

## 🧪 Testing

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_main.py -v

# Test OpenRouter integration
pytest tests/test_openrouter.py -v
```

## 🗂️ Core Services

### CandidateService
- Manages conversation state machine (greeting → collect_info → discuss_experience → closing)
- Extracts structured data using LLM
- Validates completeness and triggers stage transitions
- Generates contextual responses

### LLMService
- Abstracts LLM provider (OpenRouter)
- Handles API calls with error handling
- Supports multiple models
- Token usage tracking

### StorageService
- JSON-based session persistence
- Anonymized logging (sensitive data excluded from logs)
- Automatic directory creation
- Session lifecycle management


## 🐛 Troubleshooting

**Container won't start:**
```bash
# Check logs
docker compose logs talentscout

# Verify .env file exists
ls -la .env

# Rebuild from scratch
docker compose down -v
docker compose build --no-cache
docker compose up
```

**LLM errors:**
- Verify `OPENROUTER_API_KEY` is valid
- Check model availability at https://openrouter.ai/docs
- Review logs for rate limiting





## 📝 License

This project is provided as-is for evaluation and educational purposes.

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Write tests for new features
4. Submit a pull request



**Built with ❤️ using FastAPI, OpenRouter, and modern web standards.**
