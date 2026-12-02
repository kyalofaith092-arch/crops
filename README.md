# CropDoc website

CropDoc is a FastAPI website backed by PostgreSQL. It uses the keyword diagnosis engine from `crops.py`, stores its knowledge base in a `crop_problems` table, and records diagnoses in a `diagnoses` table.

## Run locally

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Open `http://127.0.0.1:8000`.

By default the app uses SQLite in `cropdoc.db`. This lets you develop locally without cloud credentials.

## Connect Neon

1. Create a project at [Neon](https://neon.tech/).
2. In the Neon dashboard, open **Connect** and copy the connection string. Use the pooled connection option if available, and keep `sslmode=require` in the URI.
3. Copy `.env.example` to `.env`.
4. Replace the example `DATABASE_URL` with the Neon connection string.
5. Start the app. It creates the required tables and seeds `crop_problems` on startup.

The SQL in `schema.sql` documents the tables the app creates. You can run it in Neon’s SQL Editor instead if you prefer to create them manually. Keep `.env` private; never put the database connection string in frontend code or commit it to source control.

## API

- `GET /` — web interface
- `POST /api/diagnose` — diagnose a problem
- `GET /api/history?limit=20` — recent diagnoses
- `GET /docs` — interactive Swagger API documentation
