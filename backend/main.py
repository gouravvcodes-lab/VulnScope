from fastapi import FastAPI

from targets import router as targets_router
from scans import router as scans_router
from findings import router as findings_router
from dashboard import router as dashboard_router

app = FastAPI(title="VulnScope API")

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
