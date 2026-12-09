# job-feed-starter

A small Python job feed that cleans `data/jobs.json` (325 fictional job posts), filters fresher roles, and serves search results over HTTP.

## Run tests

```bash
pip install pytest
pytest -q
```

To include the HTTP endpoint test:

```bash
pip install -r requirements.txt pytest
pytest -q
```

## Run the API locally

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

Query examples:

- `GET /jobs?city=Pune&q=analyst` (fresher roles only by default, sorted newest first)
- `GET /jobs?city=bangalore` (handles city aliases and case-insensitive input)
- `GET /jobs?city=Pune&fresher_only=false` (includes non-fresher roles)

## Deploy

- **Vercel:** Import the GitHub repo directly; Vercel detects `app.py` (`app = FastAPI(...)`) and `requirements.txt`.
- **Render / Railway:** Build command `pip install -r requirements.txt`, start command `uvicorn app:app --host 0.0.0.0 --port $PORT`.
