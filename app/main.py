"""FastAPI application wiring.

Dependencies (storage, rate limiter) live on ``app.state`` so tests can swap
them via dependency overrides without touching module globals.
"""

from __future__ import annotations

import os

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse

from . import __version__, codec
from .ratelimit import RateLimiter
from .schemas import ShortenRequest, ShortenResponse, StatsResponse
from .storage import Storage


def create_app(storage: Storage | None = None, base_url: str | None = None) -> FastAPI:
    app = FastAPI(
        title="shrink",
        version=__version__,
        description="A URL shortener with click analytics.",
    )
    app.state.storage = storage or Storage(os.getenv("SHRINK_DB", "shrink.db"))
    app.state.base_url = (base_url or os.getenv("SHRINK_BASE_URL", "http://localhost:8000")).rstrip("/")
    app.state.limiter = RateLimiter()

    def get_storage() -> Storage:
        return app.state.storage

    def enforce_rate_limit(request: Request) -> None:
        client = request.client.host if request.client else "unknown"
        if not app.state.limiter.allow(client):
            raise HTTPException(status_code=429, detail="rate limit exceeded")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "version": __version__}

    @app.post(
        "/shorten",
        response_model=ShortenResponse,
        status_code=201,
        dependencies=[Depends(enforce_rate_limit)],
    )
    def shorten(req: ShortenRequest, storage: Storage = Depends(get_storage)) -> ShortenResponse:
        link = storage.create_link(str(req.url))
        slug = codec.encode(link.id)
        return ShortenResponse(
            slug=slug,
            short_url=f"{app.state.base_url}/{slug}",
            target=link.target,
        )

    @app.get("/{slug}")
    def follow(slug: str, request: Request, storage: Storage = Depends(get_storage)):
        link = _resolve(slug, storage)
        storage.record_visit(
            link.id,
            referrer=request.headers.get("referer"),
            user_agent=request.headers.get("user-agent"),
        )
        return RedirectResponse(url=link.target, status_code=307)

    @app.get("/{slug}/stats", response_model=StatsResponse)
    def stats(slug: str, storage: Storage = Depends(get_storage)) -> StatsResponse:
        link = _resolve(slug, storage)
        return StatsResponse(
            slug=slug,
            target=link.target,
            created_at=link.created_at,
            clicks=link.clicks,
            recent_visits=storage.recent_visits(link.id),
        )

    return app


def _resolve(slug: str, storage: Storage):
    try:
        link_id = codec.decode(slug)
    except ValueError:
        raise HTTPException(status_code=404, detail="unknown slug")
    link = storage.get_link(link_id)
    if link is None:
        raise HTTPException(status_code=404, detail="unknown slug")
    return link


app = create_app()
