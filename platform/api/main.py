from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from platform.api.routes import router

app = FastAPI(
    title="Brightleaf Market Operations Platform",
    version="0.1.0",
    description="Multi-store retail operations and reconciliation platform"
)

# Enable CORS for frontend development and dashboard access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "brightleaf-api"}


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "brightleaf-api"}
