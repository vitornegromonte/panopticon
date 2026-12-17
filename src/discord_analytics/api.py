"""FastAPI application for the dashboard and its JSON API."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .schemas import EvalHealth, MemberDetail, Network, Overview, ScorePoint
from .services import AnalyticsService


def get_service() -> AnalyticsService:
    """Build the query service for one request."""
    return AnalyticsService(get_settings().database_path)


ServiceDep = Annotated[AnalyticsService, Depends(get_service)]


def create_app() -> FastAPI:
    """Build the dashboard app. Disable docs because the data is sensitive."""
    settings = get_settings()
    static_dir = Path(settings.static_dir)
    app = FastAPI(
        title="Discord Analytics",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.middleware("http")
    async def no_store(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    @app.get("/member", include_in_schema=False)
    def member_page(
        id: str | None = None,
        days: int | None = None,
    ) -> RedirectResponse:
        """Keep old member links working. The dashboard opens the member panel."""
        params = {}
        if days is not None:
            params["days"] = days
        if id is not None:
            params["member"] = id
        return RedirectResponse(f"/?{urlencode(params)}" if params else "/")

    @app.get("/network", include_in_schema=False)
    def network_page() -> RedirectResponse:
        """Keep old network links working. The dashboard has a network section."""
        return RedirectResponse("/#network")

    @app.get("/api/overview", response_model=Overview)
    def overview(
        service: ServiceDep,
        days: int = Query(30, ge=1, le=365),
    ) -> Overview:
        return service.overview(days)

    @app.get("/api/member/{user_id}", response_model=MemberDetail)
    def member(
        user_id: str,
        service: ServiceDep,
        days: int = Query(30, ge=1, le=365),
    ) -> MemberDetail:
        detail = service.member(user_id, days)
        if detail is None:
            raise HTTPException(
                status_code=404,
                detail={"error": "member_not_found", "user_id": user_id},
            )
        return detail

    @app.get("/api/member/{user_id}/scores", response_model=list[ScorePoint])
    def member_scores(user_id: str, service: ServiceDep) -> list[ScorePoint]:
        return service.score_history(user_id)

    @app.get("/api/network", response_model=Network)
    def network(
        service: ServiceDep,
        days: int = Query(30, ge=1, le=365),
    ) -> Network:
        return service.network(days)

    @app.get("/api/eval-health", response_model=EvalHealth)
    def eval_health(service: ServiceDep) -> EvalHealth:
        return service.eval_health()

    return app
