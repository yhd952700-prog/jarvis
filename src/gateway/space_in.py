"""Shared Space-scoped request body (unique authority, dedup-check-q)."""
from pydantic import BaseModel, Field


class SpaceIn(BaseModel):
    space_id: str = Field(min_length=1, max_length=128)
