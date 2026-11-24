from fastapi import FastAPI

app = FastAPI(
    title="Brightleaf Market Operations Platform",
    version="0.1.0",
    description="Multi-store retail operations and reconciliation platform"
)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "brightleaf-api"}
