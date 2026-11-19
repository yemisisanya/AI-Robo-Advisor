"""FastAPI application.

Run locally:   uvicorn app.main:app --reload
Docs:          http://localhost:8000/docs   (Swagger UI: try every endpoint in the browser)
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.api.docs import API_DESCRIPTION, TAGS
from app.api.routes import router
from app.config import settings
from app.core.data import get_market_data
from app.core.estimation import EstimationError
from app.core.learn import load_topics
from app.core.optimizer import OptimizationError
from app.core.selection import BasketError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("robo-kit")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Load data and content once, before the first request, so real-time calls stay fast.
    start = time.perf_counter()
    get_market_data()
    load_topics()
    log.info("Data loaded in %.2fs", time.perf_counter() - start)
    yield


def require_api_key(
    x_api_key: str | None = Header(default=None, description="Only needed when the server sets ROBO_API_KEY."),
) -> None:
    """Only enforced when ROBO_API_KEY is set."""
    if settings.api_key and x_api_key != settings.api_key:
        raise HTTPException(401, detail={"error": "unauthorized", "message": "Missing or invalid X-API-Key header."})


app = FastAPI(
    title="Robo-Kit API",
    version="1.0.0",
    summary="ETF selection, risk profiling and portfolio optimization for the Robo-Kit prototype.",
    description=API_DESCRIPTION,
    openapi_tags=TAGS,
    contact={"name": "Yemi Awosanya (optimizer and API owner)"},
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


# Domain errors become 422 responses with a message the chat can show the client.
@app.exception_handler(BasketError)
@app.exception_handler(EstimationError)
@app.exception_handler(OptimizationError)
@app.exception_handler(ValueError)
async def domain_error(_: Request, exc: Exception):
    code = {
        BasketError: "invalid_basket",
        EstimationError: "not_enough_data",
        OptimizationError: "optimization_failed",
    }.get(type(exc), "invalid_request")
    return JSONResponse(status_code=422, content={"detail": {"error": code, "message": str(exc)}})


@app.middleware("http")
async def timing(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Response-Time-ms"] = f"{(time.perf_counter() - start) * 1000:.1f}"
    return response


# The API key (when set) protects the API routes; the Swagger page itself always loads.
app.include_router(router, dependencies=[Depends(require_api_key)])


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")
