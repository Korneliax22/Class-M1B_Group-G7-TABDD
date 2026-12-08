import os

from repositories.mongo_repository import MongoRepository
from repositories.postgres_repository import PostgresRepository
from repositories import qdrant_repository as qdrant  # loads the MiniLM model on import

POSTGRES_DSN = os.getenv(
    "POSTGRES_DSN", "postgresql://tourism_user:tourism_pass@localhost:5432/tourism_db"
)
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "tourism_db")

# one instance of each repository for the whole app
pg = PostgresRepository(POSTGRES_DSN)
mongo = MongoRepository(MONGO_URI, MONGO_DB)
