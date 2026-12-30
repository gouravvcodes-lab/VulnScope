import hmac
import settings
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from database import check_database

from targets import router as targets_router
from scans import router as scans_router
from findings import router as findings_router
from dashboard import router as dashboard_router

app = FastAPI(title="VulnScope API", docs_url=None if settings.DEMO_MODE else "/docs",
              redoc_url=None if settings.DEMO_MODE else "/redoc",
              openapi_url=None if settings.DEMO_MODE else "/openapi.json")

app.include_router(targets_router)
app.include_router(scans_router)
app.include_router(findings_router)
app.include_router(dashboard_router)


@app.get("/")
def home():
    return {"message": "VulnScope Backend is Running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/ready")
def readiness():
    if not check_database():
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "database": "unavailable"}
        )

    return {"status": "ready", "database": "connected"}

from auth import router as auth_router
app.include_router(auth_router)

from reports import router as reports_router
app.include_router(reports_router)

from fastapi.exceptions import RequestValidationError


@app.exception_handler(RequestValidationError)
async def safe_validation_error(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {
                    "loc": list(error["loc"]),
                    "msg": error["msg"],
                    "type": error["type"]
                }
                for error in exc.errors()
            ]
        }
    )


@app.middleware("http")
async def security_headers(request, call_next):
    if settings.DEMO_MODE and request.url.path not in ("/health", "/ready"):
        supplied = request.headers.get("X-VulnScope-Proxy-Key", "")
        if not hmac.compare_digest(supplied.encode(), settings.PROXY_KEY.encode()):
            response = JSONResponse(status_code=403, content={"detail": "Access through the demo website."})
        else:
            response = await call_next(request)
    else:
        response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"

    return response
