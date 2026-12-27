
# AI Act Watch

An AI-powered regulatory intelligence platform
designed to help organizations monitor,
understand and navigate the European Union
Artificial Intelligence Act.

## Project Goals

- Monitor official EU AI Act publications.
- Detect regulatory developments.
- Search legal documents.
- Provide AI-powered answers with citations.
- Track regulatory deadlines.

## Technology Stack

- Python
- FastAPI
- PostgreSQL (planned)
- Qdrant (planned)
- Sentence Transformers (planned)
- Docker (planned)

## Current Status

Version 0.1.0

- [x] Initial FastAPI application
- [x] Health check endpoint
- [ ] EU AI Act document ingestion
- [ ] Regulatory change detection
- [ ] Semantic search
- [ ] RAG question answering

## Running Locally

Clone the repository:

    git clone YOUR_REPOSITORY_URL

Create a virtual environment:

    python -m venv .venv

Activate it on Windows:

    .venv\Scripts\Activate.ps1

Install dependencies:

    python -m pip install -r requirements.txt

Start the API:

    fastapi dev app/main.py

Open the documentation:

    http://127.0.0.1:8000/docs

## Disclaimer

AI Act Watch is an educational software project.
It does not provide legal advice or certify
regulatory compliance.
