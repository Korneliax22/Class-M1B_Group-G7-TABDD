import numpy as np
from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer

client = QdrantClient(url="http://localhost:6333")
encoder = SentenceTransformer("all-MiniLM-L6-v2")
COLLECTION_NAME = "poi_embeddings"


def semantic_search(query_text, city=None, min_stars=None, limit=10):
    """Perform natural language semantic search with optional payload filters."""
    query_vector = encoder.encode(query_text).tolist()

    must_conditions = []
    if city:
        must_conditions.append(models.FieldCondition(key="city", match=models.MatchValue(value=city)))
    if min_stars is not None:
        must_conditions.append(models.FieldCondition(key="stars", range=models.Range(gte=min_stars)))

    q_filter = models.Filter(must=must_conditions) if must_conditions else None

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=q_filter,
        limit=limit,
    ).points

    return [
        {
            "business_id": hit.payload["business_id"],
            "score": round(hit.score, 4),
            "stars": hit.payload["stars"],
        }
        for hit in results
    ]


def recommend_by_favorites(favorite_business_ids, limit=10):
    """Recommend similar POIs by averaging the embedding vectors of a user's favorite places."""
    if not favorite_business_ids:
        return []

    records, _ = client.scroll(
        collection_name=COLLECTION_NAME,
        scroll_filter=models.Filter(
            must=[models.FieldCondition(key="business_id", match=models.MatchAny(any=favorite_business_ids))]
        ),
        with_vectors=True,
        limit=len(favorite_business_ids),
    )

    if not records:
        return []

    # Compute centroid vector representing the user's taste profile
    user_vector = np.mean([rec.vector for rec in records], axis=0).tolist()

    # Query nearest neighbors while excluding already-favorited POIs
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=user_vector,
        query_filter=models.Filter(
            must_not=[models.FieldCondition(key="business_id", match=models.MatchAny(any=favorite_business_ids))]
        ),
        limit=limit,
    ).points

    return [
        {"business_id": hit.payload["business_id"], "score": round(hit.score, 4)}
        for hit in results
    ]


if __name__ == "__main__":
    print("Semantic Search Test:")
    print(semantic_search("Quiet bakery with coffee and free WiFi", city="Philadelphia", min_stars=4.0, limit=3))