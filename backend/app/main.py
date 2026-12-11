from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.routes.applications import router as applications_router
from app.api.v1.routes.incidents import router as incidents_router
from app.api.v1.routes.webhooks import router as webhooks_router

app = FastAPI(
    title="AgentX API",
    description="Autonomous AI Engineering and Incident Response Platform",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(
    applications_router,
    prefix="/api/v1"
)

app.include_router(
    incidents_router,
    prefix="/api/v1"
)

app.include_router(
    webhooks_router,
    prefix="/api/v1"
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
