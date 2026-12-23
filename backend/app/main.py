from fastapi import FastAPI

app = FastAPI(title="CartCare API")


@app.get("/health")
def get_health():
    """Liveness check used by the hosting platform."""
    return {"status": "ok"}
