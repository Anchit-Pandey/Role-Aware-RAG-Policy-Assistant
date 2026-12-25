# Policy desk: role-aware RAG assistant

## Run
1. `cp .env.example .env` and fill in the values.
2. `docker compose up --build`
3. Open http://localhost:5173 and sign in as `admin`, `hr` or `employee` with DEMO_PASSWORD.
4. As admin, upload PDFs and ask questions.

## Flow
PDF → page-wise chunks → Chroma (vectors) + PostgreSQL (text)
Question → rewrite using chat history → BM25 + vector (RRF) → cross-encoder rerank → cited answer

LangGraph runs the question flow. Role filters apply before retrieval, so restricted text never reaches the model.

## Evaluate
Edit `backend/evaluate.py` with 30+ real questions, then run it inside the api container.

## Limits (good interview topics)
- BM25 is rebuilt per query: fine for a demo, use OpenSearch or Postgres full-text at scale.
- Chroma and Postgres writes are not one transaction.
- Demo users share one password. No OCR, rate limiting or streaming.
