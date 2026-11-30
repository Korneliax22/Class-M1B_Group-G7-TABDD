import argparse
import csv
import json
import os
from pathlib import Path
import psycopg2
from psycopg2.extras import execute_values

DSN = os.getenv(
    "POSTGRES_DSN",
    "postgresql://tourism_user:tourism_pass@localhost:5432/tourism_db",
)

# Setting the project root directory (one level above the etl/ folder)
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA_PATH = BASE_DIR / "db" / "postgres" / "schema.sql"


def load_postgres(data_dir: Path, schema_path: Path = DEFAULT_SCHEMA_PATH, dsn: str = DSN):
    if not data_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {data_dir}")

    conn = psycopg2.connect(dsn)
    try:
        with conn.cursor() as cur:
            # 1. Creating tables from the schema
            print(f"[PostgreSQL ETL] Making a diagram with {schema_path}...")
            with open(schema_path, "r", encoding="utf-8") as f:
                cur.execute(f.read())

            # 2. Loading pois_core from filtered_businesses.json
            businesses_path = data_dir / "filtered_businesses.json"
            with open(businesses_path, "r", encoding="utf-8") as f:
                businesses = json.load(f)

            poi_rows = [
                (
                    b["business_id"],
                    b["name"],
                    b["city"],
                    b["state"],
                    float(b["stars"]),
                    int(b["review_count"]),
                    bool(b.get("is_open", 1)),
                )
                for b in businesses
            ]
            execute_values(
                cur,
                """
                INSERT INTO pois_core (business_id, name, city, state, stars, review_count, is_open)
                VALUES %s
                ON CONFLICT (business_id) DO NOTHING;
                """,
                poi_rows,
                page_size=1000,
            )
            print(f"[PostgreSQL ETL] Loaded {len(poi_rows)} records into pois_core.")

            # 3. Loading users from synthetic_users.csv
            users_path = data_dir / "synthetic_users.csv"
            user_rows = []
            with open(users_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    user_rows.append(
                        (
                            row["user_id"],
                            row["username"],
                            row["email"],
                            row["preferred_category"] or None,
                            row["created_at"],
                        )
                    )
            execute_values(
                cur,
                """
                INSERT INTO users (user_id, username, email, preferred_category, created_at)
                VALUES %s
                ON CONFLICT (user_id) DO NOTHING;
                """,
                user_rows,
                page_size=1000,
            )
            print(f"[PostgreSQL ETL] Loaded {len(user_rows)} records into users.")

            # 4. Loading favorites from synthetic_favorites.csv
            favorites_path = data_dir / "synthetic_favorites.csv"
            fav_rows = []
            valid_users = {u[0] for u in user_rows}
            valid_pois = {p[0] for p in poi_rows}

            with open(favorites_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row["user_id"] in valid_users and row["business_id"] in valid_pois:
                        fav_rows.append((row["user_id"], row["business_id"], row["saved_at"]))

            execute_values(
                cur,
                """
                INSERT INTO favorites (user_id, business_id, saved_at)
                VALUES %s
                ON CONFLICT (user_id, business_id) DO NOTHING;
                """,
                fav_rows,
                page_size=1000,
            )
            print(f"[PostgreSQL ETL] Loaded {len(fav_rows)} records into favorites.")

        conn.commit()
        print(f"[PostgreSQL ETL] Completed successfully for the collection: {data_dir.name}!")
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Loading data into PostgreSQL.")
    parser.add_argument(
        "--dataset",
        choices=["dev", "benchmark"],
        default="dev",
        help="Select 'dev' (folder data_dev) or 'benchmark' (folder data_benchmark)",
    )
    args = parser.parse_args()

    selected_dir = BASE_DIR / f"data_{args.dataset}"
    load_postgres(data_dir=selected_dir)