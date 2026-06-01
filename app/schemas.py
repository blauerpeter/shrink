"""Pydantic request/response models."""

from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl


class ShortenRequest(BaseModel):
    url: HttpUrl = Field(..., description="The absolute URL to shorten.")


class ShortenResponse(BaseModel):
    slug: str
    short_url: str
    target: str


class StatsResponse(BaseModel):
    slug: str
    target: str
    created_at: str
    clicks: int
    recent_visits: list["Visit"]


class Visit(BaseModel):
    visited_at: str
    referrer: str | None = None
    user_agent: str | None = None


StatsResponse.model_rebuild()
