# Smart Tourism Platform (TABDD – Polyglot Persistence)

A tourism app for Philadelphia built on three databases, a FastAPI backend and a small React + TypeScript frontend.

| Database | Stores | Used for |
|---|---|---|
| PostgreSQL | users, POI core data (`pois_core`), favorites | profiles, favorites, ratings (source of truth) |
| MongoDB | POI details (GeoJSON), reviews, user activity | geo search (`2dsphere`), reviews, activity history |
| Qdrant | 384-d POI embeddings (all-MiniLM-L6-v2) | natural language search, recommendations |

The databases share `business_id` and `user_id`. The backend joins their results in `app/services.py`.

## Project structure

```
app/            FastAPI backend (main.py, db.py, schemas.py, services.py, routers/)
repositories/   data access: one repository per database
etl/            loaders for each database
benchmarks/     index benchmarks (Part II.B)
db/postgres/    SQL schema
frontend/       React + TypeScript (Vite, Pico.css)
run_etl.py      loads data_dev/ into all three databases
```

## Running the app

Requirements: Docker, Python 3.11, Node.js 22.
The dataset folder `data_dev/` is not in git; get it from the team and put it in the repo root.

```bash
# 1. databases
docker compose up -d

# 2. backend
python -m venv venv
source venv\Scripts\activate
pip install -r requirements.txt
python run_etl.py
uvicorn app.main:app --reload    # run from the repo root

# 3. frontend (second terminal)
cd frontend
npm install
npm run dev
```

- App: http://localhost:5173
- API docs (Swagger): http://localhost:8000/docs
- Qdrant dashboard: http://localhost:6333/dashboard

The frontend uses types generated from the backend's OpenAPI spec (`frontend/src/schema.d.ts`).
After changing the API, regenerate them while the backend is running: `npm run gen:api`.

## Benchmarks

```bash
python benchmarks/benchmark_postgres.py
python benchmarks/benchmark_mongo.py
python benchmarks/benchmark_qdrant.py
```

`benchmark_qdrant.py` reloads the Qdrant collection and leaves it with the `data_benchmark` set.
The same applies if you load the benchmark data into PostgreSQL or MongoDB (`--dataset benchmark`).
Run `python run_etl.py` afterwards to restore the dev data used by the app.
