import time
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.gateway.routers import admin, public
from backend.platform.config import get_settings
from backend.platform.errors import DomainError, NotFoundError
from backend.platform.logging import configure_logging, event
from sqlalchemy import text
from backend.db_handler.session import SessionFactory

settings = get_settings()
configure_logging()
app = FastAPI(title="CricVerse API", version="v1")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
app.include_router(public.router, prefix=settings.api_prefix)
app.include_router(admin.router, prefix=settings.api_prefix)

@app.middleware("http")
async def trace_id(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-Id", str(uuid.uuid4()))
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Trace-Id"] = trace_id
    event("http_request", trace_id=trace_id, method=request.method, path=request.url.path, status=response.status_code, duration_ms=round((time.perf_counter() - started) * 1000, 2))
    return response

@app.exception_handler(DomainError)
async def domain_error(request: Request, exc: DomainError):
    return JSONResponse(status_code=404 if isinstance(exc, NotFoundError) else 400, content={"code": exc.__class__.__name__, "message": str(exc), "trace_id": request.headers.get("X-Trace-Id", "generated")})

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    async with SessionFactory() as session:
        await session.execute(text("SELECT 1"))
    return {"status": "ready"}
