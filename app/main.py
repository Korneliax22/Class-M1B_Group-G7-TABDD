from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import mongo, pg, qdrant
from app.routers import pois, search, users

app = FastAPI(title="Smart Tourism API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(pois.router)
app.include_router(search.router)


@app.get("/api/health", response_model=dict[str, str])
def health():
    checks = {
        "postgres": lambda: len(pg.get_all_users(limit=1)),
        "mongodb": lambda: mongo.client.admin.command("ping"),
        "qdrant": lambda: qdrant.client.get_collection(qdrant.COLLECTION_NAME).points_count,
    }
    result = {}
    for name, check in checks.items():
        try:
            check()
            result[name] = "ok"
        except Exception as e:
            result[name] = f"error: {e}"
    return result
