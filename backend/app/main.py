
from fastapi import FastAPI

app = FastAPI(
    title="AgentX API",
    description="Autonomous AI Engineering and Incident Response Platform",
    version="0.1.0",
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to AgentX API",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "AgentX Backend",
    }