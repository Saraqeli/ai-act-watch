
from fastapi import FastAPI

app = FastAPI(
    title="AI Act Watch",
    description=(
        "An AI-powered regulatory intelligence "
        "platform for monitoring the EU AI Act."
    ),
    version="0.1.0",
)


@app.get("/")
def root():
    return {
        "message": "Welcome to AI Act Watch!",
        "status": "running",
        "version": "0.1.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AI Act Watch API"
    }
