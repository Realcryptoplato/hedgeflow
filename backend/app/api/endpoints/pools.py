"""Pool scanner endpoints"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.services.pool_scanner import pool_scanner
from app.api.schemas import PoolSearchRequest, PoolResponse, PoolRiskResponse

router = APIRouter()


@router.get("/search", response_model=list[PoolResponse])
async def search_pools(
    query: str = Query(..., min_length=2, description="Search query (e.g., 'ETH/USDC')"),
    min_tvl: float = Query(50000, ge=0, description="Minimum TVL in USD"),
):
    """
    Search for LP pools by token pair or name.

    Returns matching pools with TVL and APR data from DeFiLlama.
    """
    try:
        pools = await pool_scanner.search_pools(
            query=query,
            min_tvl=min_tvl,
        )

        return [PoolResponse(**pool) for pool in pools]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/top", response_model=list[PoolResponse])
async def get_top_pools(
    chain: Optional[str] = Query(None, description="Filter by chain (e.g., 'ethereum')"),
    min_tvl: float = Query(500000, ge=0, description="Minimum TVL in USD"),
    limit: int = Query(20, ge=1, le=100, description="Maximum results"),
):
    """
    Get top pools ranked by APR.

    Filters for established protocols and minimum TVL for safety.
    """
    try:
        pools = await pool_scanner.get_top_pools_by_apr(
            chain=chain,
            min_tvl=min_tvl,
            limit=limit,
        )

        return [PoolResponse(**pool) for pool in pools]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list", response_model=list[PoolResponse])
async def list_pools(
    protocol: Optional[str] = Query(None, description="Filter by protocol"),
    chain: Optional[str] = Query(None, description="Filter by chain"),
    min_tvl: float = Query(100000, ge=0, description="Minimum TVL"),
    limit: int = Query(50, ge=1, le=200, description="Maximum results"),
):
    """
    List pools with optional filters.

    Returns pools sorted by TVL with APR/APY data.
    """
    try:
        pools = await pool_scanner.get_pools(
            protocol=protocol,
            chain=chain,
            min_tvl=min_tvl,
            limit=limit,
        )

        return [PoolResponse(**pool) for pool in pools]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{pool_id}/history")
async def get_pool_history(pool_id: str):
    """
    Get historical TVL and APR data for a pool.

    Returns up to 30 days of historical data points.
    """
    try:
        history = await pool_scanner.get_pool_history(pool_id)

        if not history:
            raise HTTPException(status_code=404, detail="Pool not found")

        return history

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze-risk", response_model=PoolRiskResponse)
async def analyze_pool_risk(
    symbol: str = Query(..., description="Pool symbol (e.g., 'ETH-USDC')"),
    tvl_usd: float = Query(..., gt=0, description="Pool TVL in USD"),
    apy_total: float = Query(..., ge=0, description="Total APY percentage"),
    protocol: str = Query(..., description="Protocol name"),
):
    """
    Analyze risk metrics for a pool.

    Returns risk score and factors with recommendations.
    """
    try:
        risk = await pool_scanner.analyze_pool_risk(
            pool_symbol=symbol,
            tvl_usd=tvl_usd,
            apy_total=apy_total,
            protocol=protocol,
        )

        return PoolRiskResponse(**risk)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/protocols")
async def list_supported_protocols():
    """
    List supported protocols for pool scanning.

    These are vetted protocols considered safe for LP strategies.
    """
    return {
        "protocols": pool_scanner.SUPPORTED_PROTOCOLS,
        "count": len(pool_scanner.SUPPORTED_PROTOCOLS),
    }


@router.get("/protocol/{protocol}/tvl")
async def get_protocol_tvl(protocol: str):
    """
    Get TVL and stats for a specific protocol.
    """
    try:
        data = await pool_scanner.get_protocol_tvl(protocol)

        if not data:
            raise HTTPException(status_code=404, detail="Protocol not found")

        return data

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
