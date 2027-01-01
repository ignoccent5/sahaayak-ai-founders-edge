# SahaayakAI — Founder's Edge GenAI Copilot

Always-on GenAI co-founder and operations prototype for underserved Indian founders (Telugu, Hindi, and English).

## Features
- **Idea Pressure-Tester:** Deterministic unit economics, margin flags, break-even units, runway, and compliance checklist.
- **Vernacular Pitch Builder:** Generates a 30-second pitch in Telugu (`te`), Hindi (`hi`), or English (`en`).
- **Inventory & Reorder Alerts:** Tracks SKUs in SQLite and flags low stock.
- **Basic PII Guardrail:** Redacts Aadhaar-like, PAN-like, and phone numbers before storing/processing text notes.

## Run Locally
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app.seed_demo
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000` for the web UI or `http://127.0.0.1:8000/docs` for OpenAPI docs.

## Run Tests
```bash
pytest -q
```
