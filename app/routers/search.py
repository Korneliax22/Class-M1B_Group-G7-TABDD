from typing import Optional

from fastapi import APIRouter, HTTPException

from app import services
from app.schemas import PoiOut, RecommendationsOut

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search", response_model=list[PoiOut])
def search(q: str, city: Optional[str] = None, min_stars: Optional[float] = None, limit: int = 10):
    return services.search(q, city, min_stars, limit)


@router.get("/recommendations/{user_id}", response_model=RecommendationsOut)
def recommendations(user_id: str, limit: int = 10):
    result = services.recommend(user_id, limit)
    if result is None:
        raise HTTPException(404, "User not found")
    return result
