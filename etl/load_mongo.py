import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from pymongo import ASCENDING, DESCENDING, MongoClient

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_MONGO_URI = "mongodb://localhost:27017"
DEFAULT_DB_NAME = "tourism_db"


def parse_categories(raw_categories: Any) -> List[str]:
    if not raw_categories:
        return []
    if isinstance(raw_categories, list):
        return [str(c).strip() for c in raw_categories if str(c).strip()]
    return [c.strip() for c in str(raw_categories).split(",") if c.strip()]


def build_geojson_point(lat: Any, lon: Any) -> Optional[Dict[str, Any]]:
    if lat is None or lon is None:
        return None
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return None

    # GeoJSON requires [longitude, latitude] order
    if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
        return None

    return {
        "type": "Point",
        "coordinates": [lon_f, lat_f],
    }


def transform_business(biz: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    business_id = biz.get("business_id")
    if not business_id:
        return None

    location = build_geojson_point(biz.get("latitude"), biz.get("longitude"))

    return {
        "business_id": business_id,
        "name": biz.get("name"),
        "address": biz.get("address"),
        "city": biz.get("city"),
        "state": biz.get("state"),
        "postal_code": biz.get("postal_code"),
        "latitude": biz.get("latitude"),
        "longitude": biz.get("longitude"),
        "location": location,
        "stars": biz.get("stars"),
        "review_count": biz.get("review_count", 0),
        "is_open": biz.get("is_open", 1),
        "categories": biz.get("categories"),
        "categories_list": parse_categories(biz.get("categories")),
        "attributes": biz.get("attributes") if isinstance(biz.get("attributes"), dict) else {},
        "hours": biz.get("hours") if isinstance(biz.get("hours"), dict) else {},
    }


def transform_review(rev: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if not rev.get("business_id") or not rev.get("user_id"):
        return None

    date_val = rev.get("date")
    if not date_val:
        print(f"[WARN] Missing date for review_id={rev.get('review_id')}")
        date_str = None
    else:
        date_str = str(date_val)

    return {
        "review_id": rev.get("review_id"),
        "user_id": rev["user_id"],
        "business_id": rev["business_id"],
        "stars": float(rev.get("stars", 0.0)),
        "useful": int(rev.get("useful", 0) or 0),
        "funny": int(rev.get("funny", 0) or 0),
        "cool": int(rev.get("cool", 0) or 0),
        "text": rev.get("text", ""),
        "date": str(date_val),
    }


def transform_activity(act: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if not act.get("user_id") or not act.get("business_id"):
        return None

    raw_ts = act.get("timestamp")
    if not raw_ts:
        print(f"[WARN] Missing timestamp for user_id={act.get('user_id')}, business_id={act.get('business_id')}")
        ts_str = None
    else:
        ts_str = str(raw_ts)

    return {
        "user_id": act["user_id"],
        "business_id": act["business_id"],
        "action": act.get("action", "view_details"),
        "timestamp": str(act.get("timestamp") or datetime.now(timezone.utc).isoformat()),
    }


def load_json_array(filepath: Path) -> List[Dict[str, Any]]:
    if not filepath.exists():
        print(f"[WARN] File not found: {filepath}")
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON array in file: {filepath}")
    return data


def insert_in_batches(collection, docs: List[Dict[str, Any]], batch_size: int = 2000) -> int:
    if not docs:
        return 0
    total = 0
    for i in range(0, len(docs), batch_size):
        chunk = docs[i : i + batch_size]
        res = collection.insert_many(chunk, ordered=False)
        total += len(res.inserted_ids)
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description="Load data into MongoDB.")
    parser.add_argument(
        "--dataset",
        choices=["dev", "benchmark"],
        default="dev",
        help="Select 'dev' (data_dev folder) or 'benchmark' (data_benchmark folder)",
    )
    parser.add_argument(
        "--data-dir",
        type=str,
        default=None,
        help="Optional custom path to the directory containing JSON files",
    )
    parser.add_argument(
        "--mongo-uri",
        type=str,
        default=DEFAULT_MONGO_URI,
        help="MongoDB connection URI",
    )
    parser.add_argument(
        "--db-name",
        type=str,
        default=DEFAULT_DB_NAME,
        help="Target MongoDB database name",
    )
    parser.add_argument(
        "--create-indexes",
        action="store_true",
        help="Create indexes after loading data",
    )
    args = parser.parse_args()

    data_dir = Path(args.data_dir) if args.data_dir else (BASE_DIR / f"data_{args.dataset}")
    if not data_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {data_dir}")

    print(f"[MongoDB ETL] Loading data from: {data_dir}")

    client = MongoClient(args.mongo_uri)
    db = client[args.db_name]

    poi_col = db["poi_details"]
    reviews_col = db["reviews"]
    activity_col = db["user_activity"]

    poi_col.drop()
    reviews_col.drop()
    activity_col.drop()

    raw_businesses = load_json_array(data_dir / "filtered_businesses.json")
    raw_reviews = load_json_array(data_dir / "filtered_reviews.json")
    raw_activity = load_json_array(data_dir / "synthetic_activity.json")

    poi_docs = [d for b in raw_businesses if (d := transform_business(b)) is not None]
    review_docs = [d for r in raw_reviews if (d := transform_review(r)) is not None]
    activity_docs = [d for a in raw_activity if (d := transform_activity(a)) is not None]

    print(f"[MongoDB ETL] Loaded into poi_details: {insert_in_batches(poi_col, poi_docs)}")
    print(f"[MongoDB ETL] Loaded into reviews: {insert_in_batches(reviews_col, review_docs)}")
    print(f"[MongoDB ETL] Loaded into user_activity: {insert_in_batches(activity_col, activity_docs)}")

    if args.create_indexes:
        poi_col.create_index([("location", "2dsphere")])
        reviews_col.create_index([("business_id", ASCENDING), ("date", DESCENDING)])
        activity_col.create_index([("user_id", ASCENDING), ("timestamp", DESCENDING)])
        print("[MongoDB ETL] Indexes created.")

    client.close()


if __name__ == "__main__":
    main()
