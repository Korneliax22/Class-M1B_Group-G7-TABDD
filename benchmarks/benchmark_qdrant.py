import os
import sys
import time
import numpy as np
from qdrant_client import models

# Allow importing from the etl directory regardless of current working directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from etl.load_qdrant import client, encoder, COLLECTION_NAME, load_data_to_qdrant


def run_benchmark(dataset_folder):
    queries = [
        "Quiet coffee shop with free WiFi to work on a laptop",
        "Romantic Italian restaurant with outdoor seating",
        "Family friendly museum or historic attraction",
        "Traditional local bakery with fresh pastries",
        "Cheap casual food near city center",
    ]
    query_vectors = [encoder.encode(q).tolist() for q in queries]

    search_filter = models.Filter(
        must=[
            models.FieldCondition(key="city", match=models.MatchValue(value="Philadelphia")),
            models.FieldCondition(key="stars", range=models.Range(gte=4.0)),
        ]
    )

    # 1. WITHOUT INDEXES (Brute-force exact vector scan + unindexed payload filter)
    load_data_to_qdrant(data_folder=dataset_folder, with_indexes=False)
    times_no_idx = []
    for _ in range(20):  # 20 iterations x 5 queries = 100 runs
        for q_vec in query_vectors:
            t0 = time.perf_counter()
            client.query_points(
                collection_name=COLLECTION_NAME,
                query=q_vec,
                query_filter=search_filter,
                search_params=models.SearchParams(exact=True),
                limit=10,
            )
            times_no_idx.append((time.perf_counter() - t0) * 1000)

    # 2. WITH INDEXES (HNSW graph index + Keyword/Float payload indexes)
    load_data_to_qdrant(data_folder=dataset_folder, with_indexes=True)
    times_with_idx = []
    for _ in range(20):
        for q_vec in query_vectors:
            t0 = time.perf_counter()
            client.query_points(
                collection_name=COLLECTION_NAME,
                query=q_vec,
                query_filter=search_filter,
                limit=10,
            )
            times_with_idx.append((time.perf_counter() - t0) * 1000)

    print(f"\n=== QDRANT BENCHMARK RESULTS ({dataset_folder}) ===")
    print(f"WITHOUT INDEXES (Exact Scan):    avg = {np.mean(times_no_idx):.3f} ms | p95 = {np.percentile(times_no_idx, 95):.3f} ms")
    print(f"WITH INDEXES (HNSW + Payload):   avg = {np.mean(times_with_idx):.3f} ms | p95 = {np.percentile(times_with_idx, 95):.3f} ms")


if __name__ == "__main__":
    run_benchmark("data_dev")
    run_benchmark("data_benchmark")