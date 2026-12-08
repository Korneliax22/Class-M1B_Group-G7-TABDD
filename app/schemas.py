from typing import Literal, Optional

from pydantic import BaseModel, Field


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
