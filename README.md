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
