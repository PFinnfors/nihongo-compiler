# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Session Continuity

**Before doing anything else**, read the latest file in `sessions/` to check if we're continuing previous work or starting something new. Session files are named `YYYY-MM-DD.md` - read the most recent one to understand current context, in-progress work, and any blockers or next steps from the previous session.

### `sessions/` - Session History

Chronological record of work sessions. One file per working day.

- **Date-only filename:** `YYYY-MM-DD.md`
- **Append-only** - add entries as you work
- **Format:** What was worked on, decisions made, blockers, next steps

---

## Project Overview

Nihongo Compiler is a Japanese language learning app that applies the "compiler feedback loop" approach to natural language. It treats Japanese sentence construction like writing code — the user writes Japanese in a text editor, hits execute, and a local LLM validates it against structured exercise criteria, returning pass/fail results with structural feedback.

**Core concept:** Programs (YAML exercise files) define a target communicative goal, available constructs, and validation rules. The LLM validates user input on three layers:
1. **Meaning** — does it convey the intended meaning? (test pass/fail)
2. **Grammar** — are particles, verb forms, structure correct? (compiler errors)
3. **Constructs** — does it use the constructs this lesson teaches? (exercise requirements)

Without a program loaded, it works as a general-purpose Japanese validator (free mode).

## Development Commands

### Prerequisites

- Node.js 22+ and npm
- Python 3.12+
- Ollama with `qwen3:14b` model pulled

### Setup (first time)

```bash
# Backend
cd ~/Documents/Projects/nihongo-compiler
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Frontend
cd frontend
npm install

# LLM (if not already done)
ollama pull qwen3:14b
```

### Running

```bash
# Terminal 1: Start Ollama (if not running as a service)
ollama serve

# Terminal 2: Backend API (port 8000)
cd ~/Documents/Projects/nihongo-compiler
.venv/bin/python -m api.app

# Terminal 3: Frontend dev server (port 5174, proxies /api to backend)
cd ~/Documents/Projects/nihongo-compiler/frontend
npm run dev
```

### Service URLs

- Frontend: `http://localhost:5174`
- Backend API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Ollama: `http://localhost:11434`

## Architecture

### Project Structure

```
nihongo-compiler/
├── api/                        # Python FastAPI backend
│   ├── app.py                  # Entry point, CORS, uvicorn
│   ├── routes/
│   │   ├── validate.py         # POST /api/validate
│   │   └── programs.py         # GET /api/programs, GET /api/programs/{id}
│   ├── services/
│   │   ├── compiler.py         # LLM prompt construction + Ollama calls + response parsing
│   │   └── program_loader.py   # YAML file loading + caching
│   └── models/
│       └── schemas.py          # Pydantic request/response models
├── programs/                   # YAML exercise files (the curriculum)
├── frontend/                   # React + Vite + TypeScript
│   └── src/
│       ├── App.tsx             # Main layout and state
│       ├── api.ts              # API client functions
│       ├── types.ts            # TypeScript interfaces
│       └── components/
│           ├── Editor.tsx      # Text canvas + Ctrl+Enter execution
│           ├── Output.tsx      # Validation results display
│           └── ProgramPanel.tsx # Program selector + details + study/hide
├── sessions/                   # Work session history
├── .venv/                      # Python virtual environment
├── .env                        # OLLAMA_BASE_URL, MODEL_NAME
└── requirements.txt
```

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/validate` | POST | Validate Japanese input against optional program criteria |
| `/api/programs` | GET | List all available programs (id, title, level) |
| `/api/programs/{id}` | GET | Get full program details |

### Program File Format (YAML)

Programs live in `programs/` as YAML files. Each defines:
- `id`, `title`, `level` — identification and ordering
- `objective` — what the student is trying to express
- `new_concepts` — structural concepts introduced (with explanations)
- `vocabulary` — words available (japanese, romaji, meaning)
- `reference` — the model sentence (japanese, romaji, english)
- `required_constructs` — what the student must use
- `hints` — structural guidance

### LLM Configuration

- Model served via Ollama, configured in `.env`
- Default: `qwen3:14b` (strong Japanese, fits RTX 4090 24GB with headroom)
- System prompts use XML-tagged structure optimized for Qwen model family (see `qwen2.5-system-prompting-research.md` in Desktop/Research)
- Generation params: temperature 0.4, top_p 0.9, repeat_penalty 1.05 (tuned for consistent validation, not creative output)
- The compiler service (`api/services/compiler.py`) constructs validation prompts and parses structured JSON responses

### Frontend

- Vite dev server proxies `/api` requests to the backend (configured in `vite.config.ts`)
- Dark theme with monospace font, code-editor aesthetic
- Tokyo Night color palette

## Key Files

- `api/services/compiler.py` — Core validation logic and LLM prompt engineering
- `api/services/program_loader.py` — YAML curriculum loading
- `api/models/schemas.py` — All data models (shared contract between frontend and backend)
- `programs/*.yaml` — The curriculum itself
- `frontend/src/components/Editor.tsx` — Main user interaction surface
- `frontend/src/components/ProgramPanel.tsx` — Program selection and study/hide toggle

## Adding New Programs

Create a new YAML file in `programs/` following the existing pattern. The program loader picks up all `*.yaml` files automatically. Programs are sorted by `level` in the UI. Use sequential numbering in filenames (e.g., `008-next-lesson.yaml`).
