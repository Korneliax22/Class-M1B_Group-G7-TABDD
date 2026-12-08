from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pymongo import DESCENDING, MongoClient

EARTH_RADIUS_KM = 6378.1


class MongoRepository:
    def __init__(self, uri: str = "mongodb://localhost:27017", db_name: str = "tourism_db"):
        """Initializes connection to MongoDB and sets up collection handles."""
        self.uri = uri
        self.db_name = db_name
        self.client = MongoClient(uri)
        self.db = self.client[db_name]

        self.poi_details = self.db["poi_details"]
        self.reviews = self.db["reviews"]
        self.user_activity = self.db["user_activity"]

    def close(self) -> None:
        """Closes the underlying MongoDB client connection."""
        self.client.close()

    # Geographic exploration

    def find_pois_near(
        self,
        lat: float,
        lon: float,
        radius_km: float = 5.0,
        limit: int = 50,
        min_stars: Optional[float] = None,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Finds POIs within radius_km of (lat, lon) using GeoJSON Point and $nearSphere.
        Note: $maxDistance for $nearSphere on a GeoJSON Point is expressed in meters
        (radians are used only for legacy coordinate pairs).
        """
        max_distance_meters = float(radius_km) * 1000

        query: Dict[str, Any] = {
            "location": {
                "$nearSphere": {
                    "$geometry": {
                        "type": "Point",
                        "coordinates": [float(lon), float(lat)],
                    },
                    "$maxDistance": max_distance_meters,
                }
            }
        }

        if min_stars is not None:
            query["stars"] = {"$gte": float(min_stars)}

        if category:
            query["categories_list"] = category

        cursor = self.poi_details.find(query, {"_id": 0}).limit(int(limit))
        return list(cursor)

    # POI details

    def get_poi_details(self, business_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves full POI details document from poi_details."""
        return self.poi_details.find_one({"business_id": business_id}, {"_id": 0})

    def get_pois_by_ids(self, business_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """Retrieves POI detail documents keyed by business_id for a given list of IDs."""
        if not business_ids:
            return {}

        cursor = self.poi_details.find(
            {"business_id": {"$in": business_ids}},
            {"_id": 0},
        )
        return {doc["business_id"]: doc for doc in cursor if "business_id" in doc}

    # Reviews

    def get_reviews_for_poi(
        self,
        business_id: str,
        limit: int = 20,
        skip: int = 0,
    ) -> List[Dict[str, Any]]:
        """Retrieves reviews for a given POI ordered by date descending."""
        cursor = (
            self.reviews.find({"business_id": business_id}, {"_id": 0})
            .sort([("date", DESCENDING)])
            .skip(int(skip))
            .limit(int(limit))
        )
        return list(cursor)

    def add_review(
        self,
        business_id: str,
        user_id: str,
        stars: float,
        text: str,
        pg_repo: Any = None,
    ) -> Dict[str, Any]:
        """
        Inserts a new review into 'reviews'.
        If pg_repo is provided, atomically updates stars and review_count in PostgreSQL
        and mirrors the updated values onto poi_details.
        """
        stars_val = float(stars)
        review_doc: Dict[str, Any] = {
            "review_id": f"rev_{uuid4().hex[:20]}",
            "user_id": user_id,
            "business_id": business_id,
            "stars": stars_val,
            "useful": 0,
            "funny": 0,
            "cool": 0,
            "text": text,
            "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        }

        self.reviews.insert_one(review_doc)
        review_doc.pop("_id", None)

        updated_core = None
        if pg_repo is not None and hasattr(pg_repo, "update_poi_rating_atomic"):
            updated_core = pg_repo.update_poi_rating_atomic(business_id, stars_val)
            if updated_core:
                self.poi_details.update_one(
                    {"business_id": business_id},
                    {
                        "$set": {
                            "stars": float(updated_core["stars"]),
                            "review_count": int(updated_core["review_count"]),
                        }
                    },
                )

        return {
            "review": review_doc,
            "updated_poi_core": updated_core,
        }

    # User activity

    def log_activity(
        self,
        user_id: str,
        business_id: str,
        action: str = "view_details",
    ) -> Dict[str, Any]:
        """Logs a user interaction event in user_activity."""
        activity_doc: Dict[str, Any] = {
            "user_id": user_id,
            "business_id": business_id,
            "action": action,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.user_activity.insert_one(activity_doc)
        activity_doc.pop("_id", None)
        return activity_doc

    def get_user_activity(self, user_id: str, limit: int = 30) -> List[Dict[str, Any]]:
        """Retrieves recent user activity entries sorted by timestamp descending."""
        cursor = (
            self.user_activity.find({"user_id": user_id}, {"_id": 0})
            .sort([("timestamp", DESCENDING)])
            .limit(int(limit))
        )
        return list(cursor)