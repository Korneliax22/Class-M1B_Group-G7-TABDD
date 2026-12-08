from app.db import mongo, pg, qdrant


def hydrate(hits):
    """hits = [{"business_id": ..., "score": ...}, ...] in ranking order (e.g. from Qdrant)."""
    ids = [h["business_id"] for h in hits]
    core = pg.get_pois_by_ids(ids)
    details = mongo.get_pois_by_ids(ids)

    result = []
    for hit in hits:
        bid = hit["business_id"]
        if bid not in core:
            continue
        d = details.get(bid, {})
        result.append({
            **core[bid],
            "score": hit.get("score"),
            "address": d.get("address"),
            "categories_list": d.get("categories_list", []),
            "latitude": d.get("latitude"),
            "longitude": d.get("longitude"),
        })
    return result


def poi_details(business_id, user_id=None):
    core = pg.get_poi_core(business_id)
    if core is None:
        return None

    details = mongo.get_poi_details(business_id) or {}
    reviews = mongo.get_reviews_for_poi(business_id, limit=10)

    if user_id:
        mongo.log_activity(user_id, business_id, "view_details")

    # core goes last so PostgreSQL (source of truth for stars/review_count) wins
    return {**details, **core, "reviews": reviews}


def search(q, city=None, min_stars=None, limit=10):
    hits = qdrant.semantic_search(q, city=city, min_stars=min_stars, limit=limit)
    return hydrate(hits)


def recommend(user_id, limit=10):
    user = pg.get_user_profile(user_id)
    if user is None:
        return None

    favorite_ids = pg.get_user_favorite_ids(user_id)
    if favorite_ids:
        strategy = "favorites"
        hits = qdrant.recommend_by_favorites(favorite_ids, limit=limit * 2)
    elif user["preferred_category"]:
        # cold start: no favorites yet, so search by the category from the profile
        strategy = "preferred_category"
        hits = qdrant.semantic_search(user["preferred_category"], limit=limit * 2)
    else:
        return {"strategy": "none", "items": []}

    # skip places the user has recently looked at (we asked Qdrant for 2x more to have spare ones)
    seen = {a["business_id"] for a in mongo.get_user_activity(user_id, limit=50)}
    hits = [h for h in hits if h["business_id"] not in seen][:limit]

    return {"strategy": strategy, "items": hydrate(hits)}


def profile(user_id):
    user = pg.get_user_profile(user_id)
    if user is None:
        return None

    favorites = pg.get_user_favorites(user_id)
    activity = mongo.get_user_activity(user_id, limit=30)

    # activity logs only keep business_id, names come from PostgreSQL
    names = pg.get_pois_by_ids(list({a["business_id"] for a in activity}))
    for a in activity:
        a["name"] = names.get(a["business_id"], {}).get("name")

    return {**user, "favorites": favorites, "activity": activity}
