from app.db import mongo, pg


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
