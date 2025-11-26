"""Pool Scanner Service - DeFiLlama integration for pool discovery"""
from typing import Optional
from datetime import datetime, timedelta
import httpx
from app.core.config import settings


class PoolScanner:
    """
    Pool discovery and analytics service.

    Integrates with DeFiLlama API for:
    - Pool discovery
    - TVL tracking
    - APR/APY data
    - Protocol information
    """

    # Supported protocols
    SUPPORTED_PROTOCOLS = {
        "uniswap-v3": "Uniswap V3",
        "curve-dex": "Curve",
        "sushiswap": "SushiSwap",
        "balancer-v2": "Balancer V2",
        "pancakeswap-amm-v3": "PancakeSwap V3",
        "velodrome-v2": "Velodrome V2",
        "aerodrome": "Aerodrome",
        "camelot-v3": "Camelot V3",
    }

    def __init__(self):
        self.api_url = settings.defillama_api_url
        self._cache: dict = {}
        self._cache_ttl = timedelta(minutes=10)

    async def get_pools(
        self,
        protocol: Optional[str] = None,
        chain: Optional[str] = None,
        min_tvl: float = 100000,
        limit: int = 50,
    ) -> list[dict]:
        """
        Get list of pools with APR/TVL data.

        Args:
            protocol: Filter by protocol (e.g., "uniswap-v3")
            chain: Filter by chain (e.g., "ethereum")
            min_tvl: Minimum TVL in USD
            limit: Maximum number of results

        Returns:
            List of pool data dictionaries
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_url}/pools",
                    timeout=20.0,
                )
                response.raise_for_status()
                data = response.json()

                pools = data.get("data", [])

                # Filter pools
                filtered = []
                for pool in pools:
                    # Apply filters
                    if protocol and pool.get("project") != protocol:
                        continue
                    if chain and pool.get("chain", "").lower() != chain.lower():
                        continue
                    if pool.get("tvlUsd", 0) < min_tvl:
                        continue

                    filtered.append({
                        "pool_id": pool.get("pool"),
                        "symbol": pool.get("symbol"),
                        "project": pool.get("project"),
                        "chain": pool.get("chain"),
                        "tvl_usd": pool.get("tvlUsd"),
                        "apy_base": pool.get("apyBase"),
                        "apy_reward": pool.get("apyReward"),
                        "apy_total": pool.get("apy"),
                        "il_risk": pool.get("ilRisk"),
                        "exposure": pool.get("exposure"),
                        "pool_meta": pool.get("poolMeta"),
                    })

                    if len(filtered) >= limit:
                        break

                # Sort by TVL
                filtered.sort(key=lambda x: x.get("tvl_usd", 0), reverse=True)
                return filtered

        except httpx.HTTPError:
            return []

    async def search_pools(
        self,
        query: str,
        min_tvl: float = 50000,
    ) -> list[dict]:
        """
        Search for pools by token pair or name.

        Args:
            query: Search query (e.g., "ETH/USDC" or "ethereum")

        Returns:
            Matching pools
        """
        pools = await self.get_pools(min_tvl=min_tvl, limit=500)

        query_lower = query.lower().replace("/", "-").replace(" ", "")
        matched = []

        for pool in pools:
            symbol = pool.get("symbol", "").lower().replace("/", "-").replace(" ", "")
            if query_lower in symbol:
                matched.append(pool)

        return matched[:50]

    async def get_pool_history(
        self,
        pool_id: str,
    ) -> Optional[dict]:
        """
        Get historical data for a specific pool.

        Returns TVL and APR history.
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_url}/chart/{pool_id}",
                    timeout=15.0,
                )
                response.raise_for_status()
                data = response.json()

                history = data.get("data", [])
                return {
                    "pool_id": pool_id,
                    "data_points": len(history),
                    "history": [
                        {
                            "timestamp": datetime.fromisoformat(
                                h.get("timestamp", "").replace("Z", "+00:00")
                            ) if h.get("timestamp") else None,
                            "tvl_usd": h.get("tvlUsd"),
                            "apy_base": h.get("apyBase"),
                            "apy_reward": h.get("apyReward"),
                            "apy_total": h.get("apy"),
                        }
                        for h in history[-30:]  # Last 30 data points
                    ],
                }

        except httpx.HTTPError:
            return None

    async def get_protocol_tvl(
        self,
        protocol: str,
    ) -> Optional[dict]:
        """Get total TVL and stats for a protocol."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_url}/protocol/{protocol}",
                    timeout=15.0,
                )
                response.raise_for_status()
                data = response.json()

                return {
                    "name": data.get("name"),
                    "symbol": data.get("symbol"),
                    "tvl": data.get("tvl"),
                    "chain_tvls": data.get("chainTvls", {}),
                    "change_1h": data.get("change_1h"),
                    "change_1d": data.get("change_1d"),
                    "change_7d": data.get("change_7d"),
                }

        except httpx.HTTPError:
            return None

    async def get_top_pools_by_apr(
        self,
        chain: Optional[str] = None,
        min_tvl: float = 500000,
        limit: int = 20,
    ) -> list[dict]:
        """
        Get top pools ranked by APR.

        Filters for safety (min TVL, established protocols).
        """
        pools = await self.get_pools(
            chain=chain,
            min_tvl=min_tvl,
            limit=200,
        )

        # Filter for supported protocols only
        safe_pools = [
            p for p in pools
            if p.get("project") in self.SUPPORTED_PROTOCOLS
        ]

        # Sort by total APY
        safe_pools.sort(
            key=lambda x: x.get("apy_total", 0) or 0,
            reverse=True,
        )

        return safe_pools[:limit]

    async def analyze_pool_risk(
        self,
        pool_symbol: str,
        tvl_usd: float,
        apy_total: float,
        protocol: str,
    ) -> dict:
        """
        Analyze risk metrics for a pool.

        Returns risk assessment with scores.
        """
        risk_score = 0
        risk_factors = []

        # TVL risk
        if tvl_usd < 100000:
            risk_score += 3
            risk_factors.append("Very low TVL (<$100K)")
        elif tvl_usd < 500000:
            risk_score += 2
            risk_factors.append("Low TVL (<$500K)")
        elif tvl_usd < 1000000:
            risk_score += 1
            risk_factors.append("Moderate TVL (<$1M)")

        # APY risk (high APY often means high risk)
        if apy_total and apy_total > 100:
            risk_score += 3
            risk_factors.append("Very high APY (>100%) - check sustainability")
        elif apy_total and apy_total > 50:
            risk_score += 2
            risk_factors.append("High APY (>50%)")

        # Protocol risk
        if protocol not in self.SUPPORTED_PROTOCOLS:
            risk_score += 2
            risk_factors.append("Unvetted protocol")

        # Pair risk (stablecoin pairs are lower risk)
        stable_tokens = ["usdc", "usdt", "dai", "frax", "lusd"]
        symbol_lower = pool_symbol.lower()
        is_stable_pair = sum(1 for s in stable_tokens if s in symbol_lower) >= 2

        if is_stable_pair:
            risk_score -= 1
            risk_factors.append("Stablecoin pair (lower IL risk)")
        elif any(s in symbol_lower for s in stable_tokens):
            risk_factors.append("One stable asset (moderate IL risk)")
        else:
            risk_score += 1
            risk_factors.append("Volatile pair (higher IL risk)")

        # Determine risk level
        if risk_score <= 1:
            risk_level = "low"
        elif risk_score <= 3:
            risk_level = "medium"
        elif risk_score <= 5:
            risk_level = "high"
        else:
            risk_level = "very_high"

        return {
            "risk_level": risk_level,
            "risk_score": max(0, min(10, risk_score)),
            "risk_factors": risk_factors,
            "recommendation": self._get_risk_recommendation(risk_level),
        }

    def _get_risk_recommendation(self, risk_level: str) -> str:
        """Get recommendation based on risk level."""
        recommendations = {
            "low": "Suitable for most LP strategies. Standard hedging recommended.",
            "medium": "Exercise caution. Consider conservative hedge ratios (100-120%).",
            "high": "High risk pool. Recommend over-hedging (120%+) or avoiding.",
            "very_high": "Very high risk. Not recommended for hedging strategies.",
        }
        return recommendations.get(risk_level, "Unknown risk level")


# Singleton instance
pool_scanner = PoolScanner()
