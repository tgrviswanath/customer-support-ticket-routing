# Project 06 - Customer Support Ticket Routing

Microservice NLP project that classifies support tickets into categories and routes them to the correct department using TF-IDF + LinearSVC (fast, CPU) or fine-tuned BERT (accurate, GPU optional).

## Architecture

```
Frontend :3000  →  Backend :8000  →  NLP Service :8001
  React/MUI        FastAPI/httpx      FastAPI/BERT or TF-IDF
```

## Local Run

```bash
# Terminal 1 - NLP Service
cd nlp-service && python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt

# Train TF-IDF only (fast, CPU, ~5 seconds)
python train.py --stage tfidf

# OR train BERT (slow, GPU recommended, ~5-10 min)
python train.py --stage bert

uvicorn app.main:app --reload --port 8001

# Terminal 2 - Backend
cd backend && python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 3 - Frontend
cd frontend && npm install && npm start
```

## Docker

```bash
docker-compose up --build
```

## Stack

| Layer | Tools |
|-------|-------|
| NLP Service | HuggingFace Transformers (BERT), TF-IDF + LinearSVC (fallback) |
| Backend | FastAPI, httpx |
| Frontend | React, MUI, Recharts |

## Categories & Routing

| Category  | Department           | Priority | SLA   |
|-----------|----------------------|----------|-------|
| billing   | Finance Team         | high     | 4h    |
| technical | Tech Support Team    | high     | 2h    |
| account   | Account Management   | medium   | 8h    |
| shipping  | Logistics Team       | medium   | 6h    |
| returns   | Returns & Refunds    | low      | 24h   |

## Two-Stage Training

- **Stage 1 (tfidf)** — TF-IDF + LinearSVC, runs in seconds on CPU, good baseline
- **Stage 2 (bert)** — Fine-tuned `bert-base-uncased`, higher accuracy, GPU recommended
- Service auto-detects which model is available and uses BERT if present, TF-IDF as fallback
