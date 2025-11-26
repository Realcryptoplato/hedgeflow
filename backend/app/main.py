"""
HedgeFlow Agent - FastAPI Application

DeFi LP Hedge Cloud Agent for automated hedging strategies
in concentrated LP pools using perpetual futures.
"""
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.api.router import api_router
from app.db.session import engine
from app.db.init_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - startup and shutdown events"""
    # Startup
    print(f"Starting {settings.app_name} v{settings.app_version}")
    await init_db(engine)
    print("Database initialized")
    yield
    # Shutdown
    await engine.dispose()
    print("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="""
    ## HedgeFlow Agent API

    DeFi LP Hedge Cloud Agent for automated delta-neutral hedging strategies.

    ### Features

    * **Hedging Calculations** - Convex delta matching, IL calculations, phased entry plans
    * **Monte Carlo Simulations** - Risk analysis, VaR/CVaR, scenario testing
    * **Pool Scanner** - Discover and analyze LP pools across protocols
    * **Price Oracles** - Real-time prices from Coingecko
    * **Position Tracking** - Manage and monitor LP positions with alerts

    ### Key Concepts

    - **Delta**: ETH exposure ranging from 0.3 (top of range) to 1.0 (bottom)
    - **IL**: Impermanent loss = 2*sqrt(ratio) - ratio - 1
    - **4-Phase Entry**: Tranched hedge entries at 25% allocation each
    """,
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/")
async def root():
    """Root endpoint - API info"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "DeFi LP Hedge Cloud Agent",
        "docs": "/docs",
        "api": settings.api_prefix,
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "timestamp": datetime.utcnow().isoformat(),
        "environment": settings.environment,
    }


@app.get("/api/v1")
async def api_info():
    """API version info"""
    return {
        "version": "1.0",
        "endpoints": {
            "hedging": f"{settings.api_prefix}/hedging",
            "simulation": f"{settings.api_prefix}/simulation",
            "pools": f"{settings.api_prefix}/pools",
            "prices": f"{settings.api_prefix}/prices",
            "positions": f"{settings.api_prefix}/positions",
        },
    }


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.debug else "An unexpected error occurred",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )
