from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.core.config import get_settings
from app.api.routes import auth, strategies, trades, market, ai, bot

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("AI Trade Platform starting up...")
    yield
    logger.info("AI Trade Platform shutting down...")


app = FastAPI(
    title="AI Trade Platform",
    description="AI-Powered Algorithmic Trading Platform",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth.router, prefix="/api")
app.include_router(strategies.router, prefix="/api")
app.include_router(trades.router, prefix="/api")
app.include_router(market.router, prefix="/api")
app.include_router(ai.router, prefix="/api")
app.include_router(bot.router, prefix="/api")


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "version": "0.1.0"}
