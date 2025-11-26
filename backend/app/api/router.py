"""API Router - combines all endpoint routes"""
from fastapi import APIRouter
from .endpoints import hedging, simulation, pools, prices, positions

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(
    hedging.router,
    prefix="/hedging",
    tags=["Hedging"],
)

api_router.include_router(
    simulation.router,
    prefix="/simulation",
    tags=["Simulation"],
)

api_router.include_router(
    pools.router,
    prefix="/pools",
    tags=["Pools"],
)

api_router.include_router(
    prices.router,
    prefix="/prices",
    tags=["Prices"],
)

api_router.include_router(
    positions.router,
    prefix="/positions",
    tags=["Positions"],
)
