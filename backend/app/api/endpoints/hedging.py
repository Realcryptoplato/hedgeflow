"""Hedging calculation endpoints"""
from fastapi import APIRouter, HTTPException
from app.core.hedging import HedgingEngine, LPPosition, MarketTrend as CoreMarketTrend
from app.api.schemas import (
    HedgePlanRequest,
    HedgePlanResponse,
    HedgePhase,
    RebalanceSignalRequest,
    RebalanceSignalResponse,
    DeltaCurveResponse,
    ILCurveResponse,
    MarketTrend,
)

router = APIRouter()


def _map_trend(trend: MarketTrend) -> CoreMarketTrend:
    """Map API trend enum to core enum"""
    return CoreMarketTrend(trend.value)


@router.post("/plan", response_model=HedgePlanResponse)
async def create_hedge_plan(request: HedgePlanRequest):
    """
    Generate a complete hedging plan for an LP position.

    Returns phased entry points with hedge sizes, stop-losses,
    and estimated IL reduction.
    """
    try:
        engine = HedgingEngine()

        lp_position = LPPosition(
            pair=request.pair,
            lower_tick=request.lower_tick,
            upper_tick=request.upper_tick,
            capital=request.capital,
            entry_price=request.entry_price,
            current_price=request.current_price,
        )

        plan = engine.create_hedge_plan(
            lp_position,
            trend=_map_trend(request.trend),
        )

        return HedgePlanResponse(
            pair=request.pair,
            lower_tick=request.lower_tick,
            upper_tick=request.upper_tick,
            capital=request.capital,
            trend=request.trend,
            phases=[HedgePhase(**phase) for phase in plan.phases],
            total_hedge_notional=plan.total_hedge_notional,
            net_delta=plan.net_delta,
            estimated_il_reduction=plan.estimated_il_reduction,
        )

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/rebalance-signal", response_model=RebalanceSignalResponse)
async def get_rebalance_signal(request: RebalanceSignalRequest):
    """
    Calculate whether hedge rebalancing is needed.

    Compares current hedge position against target delta-neutral position
    and returns action recommendation.
    """
    try:
        engine = HedgingEngine()

        lp_position = LPPosition(
            pair=request.pair,
            lower_tick=request.lower_tick,
            upper_tick=request.upper_tick,
            capital=request.capital,
            entry_price=request.entry_price,
            current_price=request.current_price,
        )

        signal = engine.calculate_rebalance_signal(
            lp_position,
            current_hedge=request.current_hedge,
            trend=_map_trend(request.trend),
            threshold=request.threshold,
        )

        return RebalanceSignalResponse(**signal)

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/delta-curve", response_model=DeltaCurveResponse)
async def get_delta_curve(
    lower_tick: float,
    upper_tick: float,
    num_points: int = 50,
):
    """
    Get delta curve data for visualization.

    Returns price points and corresponding delta values
    across the LP range.
    """
    if lower_tick >= upper_tick:
        raise HTTPException(
            status_code=400,
            detail="lower_tick must be less than upper_tick",
        )

    engine = HedgingEngine()
    curve_data = engine.calculate_delta_curve(
        lower_tick=lower_tick,
        upper_tick=upper_tick,
        num_points=min(num_points, 100),
    )

    return DeltaCurveResponse(**curve_data)


@router.get("/il-curve", response_model=ILCurveResponse)
async def get_il_curve(
    entry_price: float,
    price_range_pct: float = 0.5,
    num_points: int = 50,
):
    """
    Get impermanent loss curve data for visualization.

    Shows IL percentage at various price deviations from entry.
    """
    if entry_price <= 0:
        raise HTTPException(
            status_code=400,
            detail="entry_price must be positive",
        )

    engine = HedgingEngine()
    curve_data = engine.calculate_il_curve(
        entry_price=entry_price,
        price_range_pct=min(price_range_pct, 1.0),
        num_points=min(num_points, 100),
    )

    return ILCurveResponse(**curve_data)


@router.get("/calculate-delta")
async def calculate_delta(
    lower_tick: float,
    upper_tick: float,
    current_price: float,
):
    """
    Calculate delta for a specific price point.

    Returns the equivalent ETH exposure at the given price
    within the LP range.
    """
    if lower_tick >= upper_tick:
        raise HTTPException(
            status_code=400,
            detail="lower_tick must be less than upper_tick",
        )

    engine = HedgingEngine()

    lp_position = LPPosition(
        pair="GENERIC",
        lower_tick=lower_tick,
        upper_tick=upper_tick,
        capital=10000,  # Placeholder
        entry_price=current_price,
        current_price=current_price,
    )

    delta = engine.calculate_delta(lp_position)
    relative_position = lp_position.relative_position

    return {
        "delta": delta,
        "relative_position": round(relative_position, 4),
        "position_description": (
            "top of range" if relative_position > 0.8
            else "upper range" if relative_position > 0.5
            else "mid range" if relative_position > 0.3
            else "lower range" if relative_position > 0.1
            else "bottom of range"
        ),
        "is_in_range": lp_position.is_in_range,
    }


@router.get("/calculate-il")
async def calculate_il(
    entry_price: float,
    current_price: float,
):
    """
    Calculate impermanent loss between two prices.

    Returns IL as a percentage (negative value).
    """
    if entry_price <= 0 or current_price <= 0:
        raise HTTPException(
            status_code=400,
            detail="Prices must be positive",
        )

    engine = HedgingEngine()
    il = engine.calculate_impermanent_loss(entry_price, current_price)

    return {
        "entry_price": entry_price,
        "current_price": current_price,
        "price_change_pct": round((current_price / entry_price - 1) * 100, 2),
        "il_percent": round(il * 100, 4),
        "il_description": (
            "minimal" if abs(il) < 0.01
            else "low" if abs(il) < 0.03
            else "moderate" if abs(il) < 0.05
            else "high" if abs(il) < 0.10
            else "severe"
        ),
    }
