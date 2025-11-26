"""Price Oracle Service - Coingecko & Chainlink integration"""
from typing import Optional
from datetime import datetime, timedelta
import httpx
from functools import lru_cache
from app.core.config import settings


class PriceOracle:
    """
    Price data service integrating multiple oracles.

    Primary: Coingecko API (free tier)
    Fallback: DeFiLlama (for pool data)
    """

    # Token ID mappings for Coingecko
    TOKEN_IDS = {
        "ETH": "ethereum",
        "WETH": "weth",
        "BTC": "bitcoin",
        "WBTC": "wrapped-bitcoin",
        "USDC": "usd-coin",
        "USDT": "tether",
        "DAI": "dai",
        "MATIC": "matic-network",
        "ARB": "arbitrum",
        "OP": "optimism",
        "SOL": "solana",
        "AVAX": "avalanche-2",
        "LINK": "chainlink",
        "UNI": "uniswap",
        "AAVE": "aave",
    }

    def __init__(self):
        self.coingecko_url = settings.coingecko_api_url
        self.defillama_url = settings.defillama_api_url
        self._cache: dict = {}
        self._cache_ttl = timedelta(seconds=settings.cache_ttl)

    async def get_price(
        self,
        token: str,
        vs_currency: str = "usd",
    ) -> Optional[float]:
        """
        Get current price for a token.

        Args:
            token: Token symbol (e.g., "ETH")
            vs_currency: Quote currency (default: "usd")

        Returns:
            Current price or None if unavailable
        """
        cache_key = f"price:{token}:{vs_currency}"

        # Check cache
        if cache_key in self._cache:
            cached_data, timestamp = self._cache[cache_key]
            if datetime.utcnow() - timestamp < self._cache_ttl:
                return cached_data

        token_id = self.TOKEN_IDS.get(token.upper())
        if not token_id:
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.coingecko_url}/simple/price",
                    params={
                        "ids": token_id,
                        "vs_currencies": vs_currency,
                    },
                    timeout=10.0,
                )
                response.raise_for_status()
                data = response.json()

                price = data.get(token_id, {}).get(vs_currency)
                if price:
                    self._cache[cache_key] = (price, datetime.utcnow())
                return price

        except httpx.HTTPError:
            return None

    async def get_multiple_prices(
        self,
        tokens: list[str],
        vs_currency: str = "usd",
    ) -> dict[str, Optional[float]]:
        """Get prices for multiple tokens in one request."""
        token_ids = [
            self.TOKEN_IDS.get(t.upper())
            for t in tokens
            if t.upper() in self.TOKEN_IDS
        ]

        if not token_ids:
            return {t: None for t in tokens}

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.coingecko_url}/simple/price",
                    params={
                        "ids": ",".join(token_ids),
                        "vs_currencies": vs_currency,
                    },
                    timeout=10.0,
                )
                response.raise_for_status()
                data = response.json()

                result = {}
                for token in tokens:
                    token_id = self.TOKEN_IDS.get(token.upper())
                    result[token] = data.get(token_id, {}).get(vs_currency)

                return result

        except httpx.HTTPError:
            return {t: None for t in tokens}

    async def get_historical_prices(
        self,
        token: str,
        days: int = 30,
        vs_currency: str = "usd",
    ) -> Optional[list[dict]]:
        """
        Get historical price data for backtesting.

        Returns list of {timestamp, price} objects.
        """
        token_id = self.TOKEN_IDS.get(token.upper())
        if not token_id:
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.coingecko_url}/coins/{token_id}/market_chart",
                    params={
                        "vs_currency": vs_currency,
                        "days": days,
                    },
                    timeout=15.0,
                )
                response.raise_for_status()
                data = response.json()

                prices = data.get("prices", [])
                return [
                    {
                        "timestamp": datetime.fromtimestamp(p[0] / 1000),
                        "price": p[1],
                    }
                    for p in prices
                ]

        except httpx.HTTPError:
            return None

    async def get_ohlc(
        self,
        token: str,
        days: int = 30,
        vs_currency: str = "usd",
    ) -> Optional[list[dict]]:
        """
        Get OHLC (candlestick) data for technical analysis.

        Returns list of {timestamp, open, high, low, close} objects.
        """
        token_id = self.TOKEN_IDS.get(token.upper())
        if not token_id:
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.coingecko_url}/coins/{token_id}/ohlc",
                    params={
                        "vs_currency": vs_currency,
                        "days": days,
                    },
                    timeout=15.0,
                )
                response.raise_for_status()
                data = response.json()

                return [
                    {
                        "timestamp": datetime.fromtimestamp(candle[0] / 1000),
                        "open": candle[1],
                        "high": candle[2],
                        "low": candle[3],
                        "close": candle[4],
                    }
                    for candle in data
                ]

        except httpx.HTTPError:
            return None

    async def get_market_data(self, token: str) -> Optional[dict]:
        """
        Get comprehensive market data for a token.

        Includes price, market cap, volume, 24h change, etc.
        """
        token_id = self.TOKEN_IDS.get(token.upper())
        if not token_id:
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.coingecko_url}/coins/{token_id}",
                    params={
                        "localization": "false",
                        "tickers": "false",
                        "market_data": "true",
                        "community_data": "false",
                        "developer_data": "false",
                    },
                    timeout=15.0,
                )
                response.raise_for_status()
                data = response.json()

                market_data = data.get("market_data", {})
                return {
                    "symbol": token.upper(),
                    "name": data.get("name"),
                    "current_price": market_data.get("current_price", {}).get("usd"),
                    "market_cap": market_data.get("market_cap", {}).get("usd"),
                    "total_volume": market_data.get("total_volume", {}).get("usd"),
                    "price_change_24h": market_data.get("price_change_percentage_24h"),
                    "price_change_7d": market_data.get("price_change_percentage_7d"),
                    "price_change_30d": market_data.get("price_change_percentage_30d"),
                    "ath": market_data.get("ath", {}).get("usd"),
                    "ath_change_percentage": market_data.get("ath_change_percentage", {}).get("usd"),
                    "atl": market_data.get("atl", {}).get("usd"),
                }

        except httpx.HTTPError:
            return None


# Singleton instance
price_oracle = PriceOracle()
