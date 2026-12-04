import os
import time
from typing import Any, Callable, Dict, List

from pymongo import ASCENDING, DESCENDING, MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB_NAME", "tourism_db")
EARTH_RADIUS_KM = 6378.1


def safe_explain(cursor: Any) -> Dict[str, Any]:
    """Calls cursor.explain() in a way compatible with different pymongo versions."""
    try:
        return cursor.explain("executionStats")
    except TypeError:
        return cursor.explain()


def extract_stage_names(plan: Any) -> List[str]:
    """Recursively extracts execution stages from a MongoDB explain plan."""
    stages: List[str] = []
    if isinstance(plan, dict):
        stage = plan.get("stage")
        if stage:
            stages.append(str(stage))
        for key in ("inputStage", "inputStages", "shards"):
            val = plan.get(key)
            if isinstance(val, dict):
                stages.extend(extract_stage_names(val))
            elif isinstance(val, list):
                for item in val:
                    stages.extend(extract_stage_names(item))
    return stages


def run_explain_benchmark(
    run_query_fn: Callable[[], Any],
    get_explain_fn: Callable[[], Dict[str, Any]],
    runs: int = 5,
) -> Dict[str, Any]:
    """Measures average wall-clock execution time and extracts executionStats from explain()."""
    durations_ms: List[float] = []

    for _ in range(runs):
        t0 = time.perf_counter()
        _ = run_query_fn()
        durations_ms.append((time.perf_counter() - t0) * 1000.0)

    explain_doc = get_explain_fn()
    exec_stats = explain_doc.get("executionStats", {})
    winning_plan = exec_stats.get(
        "executionStages",
        explain_doc.get("queryPlanner", {}).get("winningPlan", {}),
    )
    stages = extract_stage_names(winning_plan)

    return {
        "avg_time_ms": round(sum(durations_ms) / len(durations_ms), 3),
        "n_returned": exec_stats.get("nReturned"),
        "total_keys_examined": exec_stats.get("totalKeysExamined"),
        "total_docs_examined": exec_stats.get("totalDocsExamined"),
        "stages": " -> ".join(stages) if stages else "N/A",
    }


def main() -> None:
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    poi_col = db["poi_details"]
    reviews_col = db["reviews"]

    poi_count = poi_col.count_documents({})
    reviews_count = reviews_col.count_documents({})
    if poi_count == 0 or reviews_count == 0:
        raise RuntimeError(
            "Collections are empty! Load the dataset first using: "
            "python etl/load_mongo.py --dataset dev (or --dataset benchmark)"
        )

    print(f"Connected to {DB_NAME} | poi_details: {poi_count} | reviews: {reviews_count}")

    sample_review = reviews_col.find_one({}, {"_id": 0, "business_id": 1})
    sample_business_id = sample_review["business_id"] if sample_review else "MTSW4McQd7CbVtyjqoe9mw"

    sample_poi = poi_col.find_one(
        {"location.type": "Point"},
        {"_id": 0, "location": 1},
    )
    if sample_poi and sample_poi.get("location"):
        lon, lat = sample_poi["location"]["coordinates"]
    else:
        print("No sample POI with a valid location found.")

    max_dist_rad = 5.0 / EARTH_RADIUS_KM

    # Query A: Geo radius search ($nearSphere) -> benefits strongly from 2dsphere index
    def run_geo_query():
        return list(
            poi_col.find(
                {
                    "location": {
                        "$nearSphere": {
                            "$geometry": {"type": "Point", "coordinates": [lon, lat]},
                            "$maxDistance": max_dist_rad,
                        }
                    }
                },
                {"_id": 0, "business_id": 1, "name": 1, "stars": 1},
            ).limit(20)
        )

    def explain_geo_query() -> Dict[str, Any]:
        cursor = (
            poi_col.find(
                {
                    "location": {
                        "$nearSphere": {
                            "$geometry": {"type": "Point", "coordinates": [lon, lat]},
                            "$maxDistance": max_dist_rad,
                        }
                    }
                },
                {"_id": 0, "business_id": 1, "name": 1, "stars": 1},
            )
            .limit(20)
        )
        return safe_explain(cursor)

    # Query B: Reviews for a POI sorted by date desc -> benefits from compound index
    def run_reviews_query():
        return list(
            reviews_col.find({"business_id": sample_business_id}, {"_id": 0})
            .sort([("date", DESCENDING)])
            .limit(20)
        )

    def explain_reviews_query() -> Dict[str, Any]:
        cursor = (
            reviews_col.find({"business_id": sample_business_id}, {"_id": 0})
            .sort([("date", DESCENDING)])
            .limit(20)
        )
        return safe_explain(cursor)

    # Query C: Low selectivity query (is_open == 1 matches most POIs)
    def run_low_selectivity_query():
        return list(
            poi_col.find(
                {"is_open": 1},
                {"_id": 0, "business_id": 1, "name": 1, "stars": 1},
            ).limit(200)
        )

    def explain_low_selectivity_query() -> Dict[str, Any]:
        cursor = (
            poi_col.find(
                {"is_open": 1},
                {"_id": 0, "business_id": 1, "name": 1, "stars": 1},
            )
            .limit(200)
        )
        return safe_explain(cursor)

    for idx_name in ("location_2dsphere", "business_id_1_date_-1", "is_open_1"):
        try:
            poi_col.drop_index(idx_name)
        except Exception:
            pass
        try:
            reviews_col.drop_index(idx_name)
        except Exception:
            pass

    print("\nBASELINE MEASUREMENTS (without target index)")
    try:
        res_geo_before = run_explain_benchmark(run_geo_query, explain_geo_query)
        print(f"[A - Geo $nearSphere] BEFORE -> {res_geo_before}")
    except Exception as exc:
        print(f"[A - Geo $nearSphere] BEFORE failed without 2dsphere index: {exc}")

    res_rev_before = run_explain_benchmark(run_reviews_query, explain_reviews_query)
    print(f"[B - Reviews by business_id + date] BEFORE -> {res_rev_before}")

    res_low_before = run_explain_benchmark(run_low_selectivity_query, explain_low_selectivity_query)
    print(f"[C - Low selectivity is_open=1] BEFORE -> {res_low_before}")

    print("\nCREATING INDEXES")
    poi_col.create_index([("location", "2dsphere")], name="location_2dsphere")
    reviews_col.create_index(
        [("business_id", ASCENDING), ("date", DESCENDING)],
        name="business_id_1_date_-1",
    )
    poi_col.create_index([("is_open", ASCENDING)], name="is_open_1")
    print("Created indexes: location_2dsphere, business_id_1_date_-1, is_open_1.")

    print("\nMEASUREMENTS AFTER INDEX CREATION")
    res_geo_after = run_explain_benchmark(run_geo_query, explain_geo_query)
    print(f"[A - Geo $nearSphere] AFTER  -> {res_geo_after}")

    res_rev_after = run_explain_benchmark(run_reviews_query, explain_reviews_query)
    print(f"[B - Reviews by business_id + date] AFTER  -> {res_rev_after}")

    res_low_after = run_explain_benchmark(run_low_selectivity_query, explain_low_selectivity_query)
    print(f"[C - Low selectivity is_open=1] AFTER  -> {res_low_after}")

    client.close()


if __name__ == "__main__":
    main()
