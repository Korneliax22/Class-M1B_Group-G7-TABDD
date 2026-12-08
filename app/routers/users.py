from uuid import uuid4

import psycopg2
from fastapi import APIRouter, HTTPException

from app import services
from app.db import mongo, pg
from app.schemas import ActivityCreate, PreferencesUpdate, UserCreate

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("")
def list_users(limit: int = 200):
    return pg.get_all_users(limit)


@router.post("", status_code=201)
def create_user(body: UserCreate):
    user_id = uuid4().hex[:22]  # same length as Yelp ids
    try:
        return pg.create_user(user_id, body.username, body.email, body.preferred_category)
    except psycopg2.errors.UniqueViolation:
        raise HTTPException(409, "Username or email already taken")


@router.get("/{user_id}")
def get_user(user_id: str):
    user = pg.get_user_profile(user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    return user


@router.patch("/{user_id}/preferences")
def update_preferences(user_id: str, body: PreferencesUpdate):
    user = pg.update_user_preferences(user_id, body.preferred_category)
    if user is None:
        raise HTTPException(404, "User not found")
    return user


@router.get("/{user_id}/profile")
def get_profile(user_id: str):
    profile = services.profile(user_id)
    if profile is None:
        raise HTTPException(404, "User not found")
    return profile


@router.get("/{user_id}/favorites")
def get_favorites(user_id: str):
    return pg.get_user_favorites(user_id)


@router.post("/{user_id}/favorites/{business_id}", status_code=201)
def add_favorite(user_id: str, business_id: str):
    try:
        added = pg.add_favorite(user_id, business_id)
    except psycopg2.errors.ForeignKeyViolation:
        raise HTTPException(404, "User or POI not found")
    if added:
        mongo.log_activity(user_id, business_id, "add_favorite")
    return {"added": added}


@router.delete("/{user_id}/favorites/{business_id}")
def remove_favorite(user_id: str, business_id: str):
    return {"removed": pg.remove_favorite(user_id, business_id)}


@router.get("/{user_id}/activity")
def get_activity(user_id: str, limit: int = 30):
    return mongo.get_user_activity(user_id, limit)


@router.post("/{user_id}/activity", status_code=201)
def log_activity(user_id: str, body: ActivityCreate):
    return mongo.log_activity(user_id, body.business_id, body.action)
