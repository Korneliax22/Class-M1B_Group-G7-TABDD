import json
import os
from collections import defaultdict
from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer

client = QdrantClient(url="http://localhost:6333")
encoder = SentenceTransformer("all-MiniLM-L6-v2")
COLLECTION_NAME = "poi_embeddings"


def load_data_to_qdrant(data_folder="data_dev", with_indexes=True):
    """Load POIs and reviews, generate 384-d embeddings, and persist them in Qdrant."""
    biz_path = os.path.join(data_folder, "filtered_businesses.json")
    rev_path = os.path.join(data_folder, "filtered_reviews.json")

    with open(biz_path, "r", encoding="utf-8") as f:
        businesses = json.load(f)

    # Group up to 3 most useful visitor reviews per POI (as defined in Part I)
    reviews_by_biz = defaultdict(list)
    if os.path.exists(rev_path):
        with open(rev_path, "r", encoding="utf-8") as f:
            reviews = json.load(f)
        reviews.sort(key=lambda r: r.get("useful", 0), reverse=True)
        for r in reviews:
            b_id = r.get("business_id")
            if len(reviews_by_biz[b_id]) < 3:
                reviews_by_biz[b_id].append(r.get("text", "")[:250])

    if client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)

    # HNSW index configuration (m=16 enabled, m=0 disabled for exact-scan benchmarks)
    hnsw_cfg = models.HnswConfigDiff(m=16, ef_construct=100) if with_indexes else models.HnswConfigDiff(m=0)

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE),
        hnsw_config=hnsw_cfg,
    )

    texts = []
    payloads = []
    for biz in businesses:
        b_id = biz["business_id"]
        name = biz.get("name", "")
        raw_cats = biz.get("categories") or ""
        cat_list = [c.strip() for c in raw_cats.split(",") if c.strip()]
        attrs = biz.get("attributes") or {}
        attr_text = ", ".join([f"{k}: {v}" for k, v in list(attrs.items())[:5]])
        top_revs = " ".join(reviews_by_biz.get(b_id, []))

        combined_text = f"{name}. Categories: {raw_cats}. Attributes: {attr_text}. Highlights: {top_revs}"
        texts.append(combined_text)

        payloads.append({
            "business_id": b_id,
            "city": biz.get("city", ""),
            "categories": cat_list,
            "stars": float(biz.get("stars", 0.0)),
        })

    print(f"Generating 384-d embeddings for {len(texts)} POIs from '{data_folder}'...")
    vectors = encoder.encode(texts, show_progress_bar=True)

    points = [
        models.PointStruct(id=idx, vector=vec.tolist(), payload=pay)
        for idx, (vec, pay) in enumerate(zip(vectors, payloads))
    ]

    # Batch upsert into Qdrant
    batch_size = 500
    for i in range(0, len(points), batch_size):
        client.upsert(collection_name=COLLECTION_NAME, points=points[i : i + batch_size])

    # Create payload indexes for filtered search
    if with_indexes:
        client.create_payload_index(COLLECTION_NAME, "city", models.PayloadSchemaType.KEYWORD)
        client.create_payload_index(COLLECTION_NAME, "stars", models.PayloadSchemaType.FLOAT)
        client.create_payload_index(COLLECTION_NAME, "business_id", models.PayloadSchemaType.KEYWORD)

    print(f"[OK] Loaded {len(points)} points into Qdrant (indexes_enabled={with_indexes}).")


if __name__ == "__main__":
    load_data_to_qdrant(data_folder="data_dev", with_indexes=True)