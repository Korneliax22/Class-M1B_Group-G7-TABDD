from typing import Optional

from pydantic import BaseModel


class UserCreate(BaseModel):
    username: str
    email: str
    preferred_category: Optional[str] = None


class PreferencesUpdate(BaseModel):
    preferred_category: Optional[str] = None
