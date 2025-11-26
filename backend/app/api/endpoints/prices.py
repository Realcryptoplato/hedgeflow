"""Price oracle endpoints"""
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.services.price_oracle import price_oracle
from app.api.schemas import PriceResponse, MarketDataResponse

router = APIRouter()


@router.get("/{token}", response_model=PriceResponse)
async def get_price(
    token: str,
    vs_currency: str = Query("usd", description="Quote currency"),
):
    """
    Get current price for a token.

    Supports major crypto assets (ETH, BTC, USDC, etc.)
    """
    try:
        price = await price_oracle.get_price(
            token=token.upper(),
            vs_currency=vs_currency,
        )

        return PriceResponse(
            token=token.upper(),
            price=price,
            timestamp=datetime.utcnow(),
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/batch/prices")
async def get_multiple_prices(
    tokens: str = Query(..., description="Comma-separated token symbols"),
    vs_currency: str = Query("usd", description="Quote currency"),
):
    """
    Get prices for multiple tokens in one request.

    Example: /batch/prices?tokens=ETH,BTC,USDC
    """
    try:
        token_list = [t.strip().upper() for t in tokens.split(",")]

        if len(token_list) > 20:
            raise HTTPException(
                status_code=400,
                detail="Maximum 20 tokens per request",
            )

        prices = await price_oracle.get_multiple_prices(
            tokens=token_list,
            vs_currency=vs_currency,
        )

        return {
            "prices": prices,
            "vs_currency": vs_currency,
            "timestamp": datetime.utcnow(),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{token}/market", response_model=MarketDataResponse)
async def get_market_data(token: str):
    """
    Get comprehensive market data for a token.

    Includes price, market cap, volume, and price changes.
    """
    try:
        data = await price_oracle.get_market_data(token.upper())

        if not data:
            raise HTTPException(
                status_code=404,
                detail=f"Token {token} not found",
            )

        return MarketDataResponse(**data)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{token}/history")
async def get_historical_prices(
    token: str,
    days: int = Query(30, ge=1, le=365, description="Number of days"),
    vs_currency: str = Query("usd", description="Quote currency"),
):
    """
    Get historical price data for backtesting.

    Returns timestamped price points for the specified period.
    """
    try:
        history = await price_oracle.get_historical_prices(
            token=token.upper(),
            days=days,
            vs_currency=vs_currency,
        )

        if not history:
            raise HTTPException(
                status_code=404,
                detail=f"Historical data not available for {token}",
            )

        return {
            "token": token.upper(),
            "days": days,
            "data_points": len(history),
            "history": history,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{token}/ohlc")
async def get_ohlc_data(
    token: str,
    days: int = Query(30, ge=1, le=180, description="Number of days"),
    vs_currency: str = Query("usd", description="Quote currency"),
):
    """
    Get OHLC (candlestick) data for technical analysis.

    Returns open, high, low, close prices for each period.
    """
    try:
        ohlc = await price_oracle.get_ohlc(
            token=token.upper(),
            days=days,
            vs_currency=vs_currency,
        )

        if not ohlc:
            raise HTTPException(
                status_code=404,
                detail=f"OHLC data not available for {token}",
            )

        return {
            "token": token.upper(),
            "days": days,
            "data_points": len(ohlc),
            "ohlc": ohlc,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/supported/tokens")
async def list_supported_tokens():
    """
    List all supported tokens for price queries.
    """
    return {
        "tokens": list(price_oracle.TOKEN_IDS.keys()),
        "count": len(price_oracle.TOKEN_IDS),
    }
