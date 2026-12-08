from uuid import uuid4

import psycopg2
from fastapi import APIRouter, HTTPException

from app.db import pg
from app.schemas import PreferencesUpdate, UserCreate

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
