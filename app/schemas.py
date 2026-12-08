from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

# ---- request bodies ----


class UserCreate(BaseModel):
    username: str
    email: str
    preferred_category: Optional[str] = None


class PreferencesUpdate(BaseModel):
    preferred_category: Optional[str] = None


class ReviewCreate(BaseModel):
    user_id: str
    stars: int = Field(ge=1, le=5)
    text: str = Field(min_length=1)


class ActivityCreate(BaseModel):
    business_id: str
    action: Literal["view_details", "map_click", "semantic_search_hit"]


# ---- responses ----
# Fields that are not declared here are dropped from the response (e.g. Mongo "location").


class UserOut(BaseModel):
    user_id: str
    username: str
    email: str
    preferred_category: Optional[str]
    created_at: datetime


class PoiOut(BaseModel):
    business_id: str
    name: str
    city: str
    state: str
    stars: float
    review_count: int
    is_open: bool
    # filled only by some endpoints (search/recommendations/geo)
    score: Optional[float] = None
    address: Optional[str] = None
    categories_list: list[str] = []
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class FavoriteOut(PoiOut):
    saved_at: datetime


class ReviewOut(BaseModel):
    review_id: str
    user_id: str
    stars: float
    text: str
    date: str


class PoiDetailOut(PoiOut):
    postal_code: Optional[str] = None
    attributes: dict[str, Any] = {}
    hours: dict[str, str] = {}
    reviews: list[ReviewOut]


class ActivityOut(BaseModel):
    business_id: str
    action: str
    timestamp: str
    name: Optional[str] = None


class ProfileOut(UserOut):
    favorites: list[FavoriteOut]
    activity: list[ActivityOut]


class RecommendationsOut(BaseModel):
    strategy: str
    items: list[PoiOut]


class RatingOut(BaseModel):
    stars: float
    review_count: int


class ReviewCreatedOut(BaseModel):
    review: ReviewOut
    updated_poi_core: Optional[RatingOut]
