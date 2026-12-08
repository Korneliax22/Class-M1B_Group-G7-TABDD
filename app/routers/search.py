from typing import Optional

from fastapi import APIRouter, HTTPException

from app import services

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search")
def search(q: str, city: Optional[str] = None, min_stars: Optional[float] = None, limit: int = 10):
    return services.search(q, city, min_stars, limit)


@router.get("/recommendations/{user_id}")
def recommendations(user_id: str, limit: int = 10):
    result = services.recommend(user_id, limit)
    if result is None:
        raise HTTPException(404, "User not found")
    return result
