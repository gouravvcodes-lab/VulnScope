from scans import router as scans_router
from targets import router as targets_router
from database import check_database
from fastapi import FastAPI

app = FastAPI(title="VulnScope API")

@app.get("/")
def home():
    return {"message": "VulnScope Backend is Running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/dashboard")
def dashboard():
    return {
        "status": "online",
        "database": "Connected" if check_database() else "Not connected",
        "findings": [
            {"title": "Session Cookie Configuration", "severity": "High", "fix": "Review Secure and HttpOnly cookie settings."},
            {"title": "Content Security Policy", "severity": "Medium", "fix": "Configure an appropriate security policy."},
            {"title": "Referrer Policy", "severity": "Low", "fix": "Configure a suitable Referrer-Policy header."}
        ]
    }


app.include_router(targets_router)


app.include_router(scans_router)

