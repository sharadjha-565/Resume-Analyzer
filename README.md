# Resume Analyzer — Netlify + FastAPI

An ATS-style resume analyzer that compares a resume with a job description using skill matching, TF-IDF lexical similarity, Sentence Transformer semantic similarity, and explainable scoring.

## Architecture

```text
Browser
  │
  ▼
Netlify (frontend/)
  │ POST /analyze
  ▼
FastAPI backend
  ├── PDF/DOCX/TXT parser
  ├── Skill extraction
  ├── TF-IDF similarity
  └── Sentence Transformer embeddings
       │
       ▼
  ATS-style score + recommendations
```

## Run locally

Terminal 1:

```bash
pip install -r requirements.txt
uvicorn backend:app --reload
```

Terminal 2: serve `frontend/` with any static server, or open `frontend/index.html` in a browser. The default API URL is `http://localhost:8000`.

## Deploy backend

A simple option is Render. Create a Python web service from this repository and use:

```text
Build command: pip install -r requirements.txt
Start command: uvicorn backend:app --host 0.0.0.0 --port $PORT
```

The included `render.yaml` can also be used as a starting point.

## Deploy frontend to Netlify

1. Push this project to GitHub.
2. In Netlify, import the GitHub repository.
3. Set **Publish directory** to `frontend`.
4. Deploy.
5. After the backend is deployed, edit `frontend/script.js` and change `API_URL` from `http://localhost:8000` to your deployed FastAPI URL, then push again.

For a production setup, replace the permissive CORS configuration in `backend.py` with your exact Netlify domain.

## Score methodology

- Semantic similarity: 35%
- Skill coverage: 30%
- TF-IDF similarity: 15%
- Job keyword coverage: 10%
- Resume section coverage: 10%

This is an **ATS-style heuristic**, not a company's proprietary ATS score.
