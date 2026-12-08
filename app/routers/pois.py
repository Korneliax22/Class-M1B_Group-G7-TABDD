from typing import Optional

from fastapi import APIRouter, HTTPException

from app import services
from app.db import mongo, pg
from app.schemas import PoiDetailOut, PoiOut, ReviewCreate, ReviewCreatedOut, ReviewOut

router = APIRouter(prefix="/api", tags=["pois"])


@router.get("/pois", response_model=list[PoiOut])
def list_pois(city: Optional[str] = None, min_stars: float = 0.0, only_open: bool = False, limit: int = 50):
    return pg.filter_pois(city, min_stars, only_open, limit)


@router.get("/pois/{business_id}", response_model=PoiDetailOut)
def get_poi(business_id: str, user_id: Optional[str] = None):
    poi = services.poi_details(business_id, user_id)
    if poi is None:
        raise HTTPException(404, "POI not found")
    return poi


@router.get("/pois/{business_id}/reviews", response_model=list[ReviewOut])
def get_reviews(business_id: str, limit: int = 20, skip: int = 0):
    return mongo.get_reviews_for_poi(business_id, limit, skip)


@router.post("/pois/{business_id}/reviews", status_code=201, response_model=ReviewCreatedOut)
def add_review(business_id: str, body: ReviewCreate):
    # MongoDB has no foreign keys, so we check in PostgreSQL that both sides exist
    if pg.get_poi_core(business_id) is None:
        raise HTTPException(404, "POI not found")
    if pg.get_user_profile(body.user_id) is None:
        raise HTTPException(404, "User not found")
    # insert into Mongo, then atomic UPDATE of stars/review_count in PostgreSQL
    return mongo.add_review(business_id, body.user_id, body.stars, body.text, pg_repo=pg)


@router.get("/geo/nearby", response_model=list[PoiOut])
def nearby(
    lat: float,
    lon: float,
    radius_km: float = 2.0,
    min_stars: Optional[float] = None,
    category: Optional[str] = None,
    limit: int = 50,
):
    return mongo.find_pois_near(lat, lon, radius_km, limit, min_stars, category)
