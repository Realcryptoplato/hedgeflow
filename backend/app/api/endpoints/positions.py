"""Position management endpoints"""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.db.session import get_db
from app.models.position import Position, PositionStatus as DBPositionStatus, MarketTrend as DBMarketTrend
from app.core.hedging import HedgingEngine, LPPosition, MarketTrend as CoreMarketTrend
from app.api.schemas import (
    LPPositionCreate,
    LPPositionUpdate,
    LPPositionResponse,
    MarketTrend,
    PositionStatus,
)

router = APIRouter()


def _map_trend_to_db(trend: MarketTrend) -> DBMarketTrend:
    """Map API trend to DB enum"""
    return DBMarketTrend(trend.value)


def _map_trend_to_core(trend: DBMarketTrend) -> CoreMarketTrend:
    """Map DB trend to core enum"""
    return CoreMarketTrend(trend.value)


@router.post("/", response_model=LPPositionResponse)
async def create_position(
    position: LPPositionCreate,
    user_id: int = Query(..., description="User ID"),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new LP position with hedge calculations.

    Automatically calculates delta, IL, and target hedge.
    """
    try:
        # Calculate initial metrics
        engine = HedgingEngine()

        lp_pos = LPPosition(
            pair=position.pair,
            lower_tick=position.lower_tick,
            upper_tick=position.upper_tick,
            capital=position.capital,
            entry_price=position.entry_price,
            current_price=position.current_price,
        )

        current_delta = engine.calculate_delta(lp_pos)
        current_il = engine.calculate_impermanent_loss(
            position.entry_price,
            position.current_price,
        )
        target_hedge = engine.calculate_hedge_size(
            lp_pos,
            trend=_map_trend_to_core(DBMarketTrend(position.trend.value)),
        )

        # Create DB record
        db_position = Position(
            user_id=user_id,
            pair=position.pair,
            protocol=position.protocol,
            chain=position.chain,
            pool_address=position.pool_address,
            lower_tick=position.lower_tick,
            upper_tick=position.upper_tick,
            capital=position.capital,
            entry_price=position.entry_price,
            current_price=position.current_price,
            lp_value=position.capital,  # Initial value
            current_delta=current_delta,
            current_il=current_il * 100,  # Store as percentage
            net_delta=current_delta,
            trend=_map_trend_to_db(position.trend),
            target_hedge=target_hedge,
            current_hedge=0.0,
            hedge_platform=position.hedge_platform,
            status=DBPositionStatus.ACTIVE,
            is_hedged=False,
            notes=position.notes,
        )

        db.add(db_position)
        await db.commit()
        await db.refresh(db_position)

        return db_position

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=list[LPPositionResponse])
async def list_positions(
    user_id: int = Query(..., description="User ID"),
    status: Optional[PositionStatus] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    List all positions for a user.

    Optionally filter by status (active, closed, liquidated).
    """
    try:
        query = select(Position).where(Position.user_id == user_id)

        if status:
            query = query.where(Position.status == DBPositionStatus(status.value))

        query = query.order_by(Position.created_at.desc())

        result = await db.execute(query)
        positions = result.scalars().all()

        return positions

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{position_id}", response_model=LPPositionResponse)
async def get_position(
    position_id: int,
    user_id: int = Query(..., description="User ID"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific position by ID.
    """
    try:
        result = await db.execute(
            select(Position).where(
                and_(
                    Position.id == position_id,
                    Position.user_id == user_id,
                )
            )
        )
        position = result.scalar_one_or_none()

        if not position:
            raise HTTPException(status_code=404, detail="Position not found")

        return position

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{position_id}", response_model=LPPositionResponse)
async def update_position(
    position_id: int,
    update: LPPositionUpdate,
    user_id: int = Query(..., description="User ID"),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a position's current state.

    Recalculates metrics when price or trend changes.
    """
    try:
        result = await db.execute(
            select(Position).where(
                and_(
                    Position.id == position_id,
                    Position.user_id == user_id,
                )
            )
        )
        position = result.scalar_one_or_none()

        if not position:
            raise HTTPException(status_code=404, detail="Position not found")

        # Update fields
        if update.current_price is not None:
            position.current_price = update.current_price

        if update.trend is not None:
            position.trend = _map_trend_to_db(update.trend)

        if update.current_hedge is not None:
            position.current_hedge = update.current_hedge
            position.is_hedged = update.current_hedge > 0

        if update.status is not None:
            position.status = DBPositionStatus(update.status.value)

        if update.notes is not None:
            position.notes = update.notes

        # Recalculate metrics
        engine = HedgingEngine()
        lp_pos = LPPosition(
            pair=position.pair,
            lower_tick=position.lower_tick,
            upper_tick=position.upper_tick,
            capital=position.capital,
            entry_price=position.entry_price,
            current_price=position.current_price,
        )

        position.current_delta = engine.calculate_delta(lp_pos)
        position.current_il = engine.calculate_impermanent_loss(
            position.entry_price,
            position.current_price,
        ) * 100

        position.target_hedge = engine.calculate_hedge_size(
            lp_pos,
            trend=_map_trend_to_core(position.trend),
        )

        # Calculate net delta
        hedge_delta = position.current_hedge / position.capital if position.capital > 0 else 0
        position.net_delta = round(position.current_delta - hedge_delta, 4)

        # Update LP value
        il_result = engine.calculate_il_vs_hold(lp_pos)
        position.lp_value = il_result["lp_value"]

        await db.commit()
        await db.refresh(position)

        return position

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{position_id}")
async def delete_position(
    position_id: int,
    user_id: int = Query(..., description="User ID"),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a position (soft delete - sets status to closed).
    """
    try:
        result = await db.execute(
            select(Position).where(
                and_(
                    Position.id == position_id,
                    Position.user_id == user_id,
                )
            )
        )
        position = result.scalar_one_or_none()

        if not position:
            raise HTTPException(status_code=404, detail="Position not found")

        position.status = DBPositionStatus.CLOSED
        await db.commit()

        return {"message": "Position closed", "id": position_id}

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{position_id}/metrics")
async def get_position_metrics(
    position_id: int,
    user_id: int = Query(..., description="User ID"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get detailed metrics for a position.

    Includes current delta, IL, hedge effectiveness, and rebalance signal.
    """
    try:
        result = await db.execute(
            select(Position).where(
                and_(
                    Position.id == position_id,
                    Position.user_id == user_id,
                )
            )
        )
        position = result.scalar_one_or_none()

        if not position:
            raise HTTPException(status_code=404, detail="Position not found")

        engine = HedgingEngine()
        lp_pos = LPPosition(
            pair=position.pair,
            lower_tick=position.lower_tick,
            upper_tick=position.upper_tick,
            capital=position.capital,
            entry_price=position.entry_price,
            current_price=position.current_price,
        )

        # Calculate comprehensive metrics
        il_data = engine.calculate_il_vs_hold(lp_pos)
        rebalance = engine.calculate_rebalance_signal(
            lp_pos,
            current_hedge=position.current_hedge,
            trend=_map_trend_to_core(position.trend),
        )

        return {
            "position_id": position_id,
            "pair": position.pair,
            "current_price": position.current_price,
            "is_in_range": lp_pos.is_in_range,
            "relative_position": round(lp_pos.relative_position, 4),
            "delta": {
                "current_delta": position.current_delta,
                "hedge_delta": rebalance["hedge_delta"],
                "net_delta": position.net_delta,
            },
            "impermanent_loss": {
                "il_percent": il_data["il_percent"],
                "il_loss_usd": il_data["il_loss_usd"],
                "lp_value": il_data["lp_value"],
                "hold_value": il_data["hold_value"],
            },
            "hedge": {
                "target_hedge": position.target_hedge,
                "current_hedge": position.current_hedge,
                "hedge_ratio": round(
                    position.current_hedge / position.target_hedge * 100, 1
                ) if position.target_hedge > 0 else 0,
            },
            "rebalance": rebalance,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
