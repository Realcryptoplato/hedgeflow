"""
HedgeFlow Core Hedging Engine

Implements delta-neutral hedging strategies for concentrated LP positions.
Key concepts:
- Convex delta matching (LP curve-aware)
- 4-phase tranche entries
- Trend-adaptive adjustments
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import numpy as np
from datetime import datetime


class MarketTrend(str, Enum):
    """Market trend classification"""
    BULLISH = "bullish"
    SIDEWAYS = "sideways"
    BEARISH = "bearish"


@dataclass
class LPPosition:
    """Represents a concentrated LP position"""
    pair: str  # e.g., "ETH/USDC"
    lower_tick: float  # Lower price bound
    upper_tick: float  # Upper price bound
    capital: float  # Total capital in USD
    entry_price: float  # Price when position was opened
    current_price: float  # Current market price
    token0_amount: float = 0.0  # Amount of token0 (base asset)
    token1_amount: float = 0.0  # Amount of token1 (quote asset)
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def range_width(self) -> float:
        """Price range width"""
        return self.upper_tick - self.lower_tick

    @property
    def mid_price(self) -> float:
        """Middle of the price range"""
        return (self.upper_tick + self.lower_tick) / 2

    @property
    def relative_position(self) -> float:
        """
        Position within range [0, 1]
        0 = at lower_tick (bottom)
        1 = at upper_tick (top)
        """
        if self.current_price <= self.lower_tick:
            return 0.0
        if self.current_price >= self.upper_tick:
            return 1.0
        return (self.current_price - self.lower_tick) / self.range_width

    @property
    def is_in_range(self) -> bool:
        """Check if current price is within LP range"""
        return self.lower_tick <= self.current_price <= self.upper_tick


@dataclass
class HedgePosition:
    """Represents a perpetual futures hedge position"""
    pair: str
    size: float  # Notional size in USD
    direction: str  # "short" or "long"
    entry_price: float
    leverage: float = 1.0
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    phase: int = 1  # Which tranche phase (1-4)
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def margin_required(self) -> float:
        """Calculate margin required for position"""
        return self.size / self.leverage


@dataclass
class HedgePlan:
    """Complete hedging plan with phased entries"""
    lp_position: LPPosition
    trend: MarketTrend
    phases: list[dict]
    total_hedge_notional: float
    net_delta: float
    estimated_il_reduction: float


class HedgingEngine:
    """
    Core hedging calculation engine.

    Implements convex delta matching where:
    - delta = 0.3 + 0.7 * (1 - relative_position)
    - Top of range: delta ≈ 0.3
    - Bottom of range: delta ≈ 1.0
    """

    # Delta curve parameters
    DELTA_MIN = 0.3  # Delta at top of range
    DELTA_MAX = 1.0  # Delta at bottom of range

    # Trend adjustment factors
    TREND_FACTORS = {
        MarketTrend.BULLISH: 0.8,   # Reduce hedge in bull market
        MarketTrend.SIDEWAYS: 1.0,  # Neutral hedge
        MarketTrend.BEARISH: 1.2,   # Increase hedge in bear market
    }

    # Phase allocations (4 tranches of 25%)
    DEFAULT_PHASES = [0.25, 0.25, 0.25, 0.25]

    def __init__(
        self,
        phases: Optional[list[float]] = None,
        custom_delta_min: float = DELTA_MIN,
        custom_delta_max: float = DELTA_MAX,
    ):
        """
        Initialize hedging engine.

        Args:
            phases: Custom phase allocations (must sum to 1.0)
            custom_delta_min: Minimum delta at range top
            custom_delta_max: Maximum delta at range bottom
        """
        self.phases = phases or self.DEFAULT_PHASES
        self.delta_min = custom_delta_min
        self.delta_max = custom_delta_max

        # Validate phases
        if abs(sum(self.phases) - 1.0) > 0.001:
            raise ValueError("Phase allocations must sum to 1.0")

    def calculate_delta(self, lp_position: LPPosition) -> float:
        """
        Calculate the delta of an LP position using convex formula.

        Delta represents the equivalent ETH exposure:
        - At top of range: mostly stablecoins, delta ≈ 0.3
        - At bottom of range: mostly ETH, delta ≈ 1.0

        Formula: delta = delta_min + (delta_max - delta_min) * (1 - rel_pos)
        """
        rel_pos = lp_position.relative_position
        delta = self.delta_min + (self.delta_max - self.delta_min) * (1 - rel_pos)
        return round(delta, 4)

    def calculate_impermanent_loss(
        self,
        entry_price: float,
        current_price: float,
    ) -> float:
        """
        Calculate impermanent loss percentage.

        IL = 2 * sqrt(price_ratio) - price_ratio - 1

        Returns negative value (loss) as a decimal.
        """
        if entry_price <= 0 or current_price <= 0:
            return 0.0

        ratio = current_price / entry_price
        il = 2 * np.sqrt(ratio) - ratio - 1
        return round(il, 6)

    def calculate_il_vs_hold(
        self,
        lp_position: LPPosition,
    ) -> dict:
        """
        Compare LP position value vs. simple hold strategy.

        Returns detailed breakdown of IL impact.
        """
        price_ratio = lp_position.current_price / lp_position.entry_price
        il_percent = self.calculate_impermanent_loss(
            lp_position.entry_price,
            lp_position.current_price,
        )

        # Value if held 50/50 portfolio
        hold_value = lp_position.capital * (1 + (price_ratio - 1) / 2)

        # LP value with IL
        lp_value = hold_value * (1 + il_percent)

        return {
            "entry_price": lp_position.entry_price,
            "current_price": lp_position.current_price,
            "price_change_percent": (price_ratio - 1) * 100,
            "il_percent": il_percent * 100,
            "hold_value": round(hold_value, 2),
            "lp_value": round(lp_value, 2),
            "il_loss_usd": round(hold_value - lp_value, 2),
        }

    def calculate_hedge_size(
        self,
        lp_position: LPPosition,
        trend: MarketTrend = MarketTrend.SIDEWAYS,
    ) -> float:
        """
        Calculate required hedge notional to achieve delta-neutral.

        Hedge Size = LP Capital * Delta * Trend Factor
        """
        delta = self.calculate_delta(lp_position)
        trend_factor = self.TREND_FACTORS[trend]
        hedge_size = lp_position.capital * delta * trend_factor
        return round(hedge_size, 2)

    def generate_phase_triggers(
        self,
        lp_position: LPPosition,
    ) -> list[dict]:
        """
        Generate price triggers for each phase entry.

        Phase triggers are evenly distributed across the range:
        - Phase 1: Near top (75% of range)
        - Phase 2: Upper-mid (50% of range)
        - Phase 3: Lower-mid (25% of range)
        - Phase 4: Near bottom (0% of range)
        """
        triggers = []
        num_phases = len(self.phases)

        for i in range(num_phases):
            # Calculate trigger position (descending from top)
            position_pct = 1 - (i + 1) / num_phases
            trigger_price = (
                lp_position.lower_tick +
                position_pct * lp_position.range_width
            )

            # Calculate delta at this trigger point
            temp_position = LPPosition(
                pair=lp_position.pair,
                lower_tick=lp_position.lower_tick,
                upper_tick=lp_position.upper_tick,
                capital=lp_position.capital,
                entry_price=lp_position.entry_price,
                current_price=trigger_price,
            )
            delta_at_trigger = self.calculate_delta(temp_position)

            triggers.append({
                "phase": i + 1,
                "allocation_pct": self.phases[i] * 100,
                "trigger_price": round(trigger_price, 2),
                "position_in_range_pct": round(position_pct * 100, 1),
                "delta_at_trigger": delta_at_trigger,
            })

        return triggers

    def create_hedge_plan(
        self,
        lp_position: LPPosition,
        trend: MarketTrend = MarketTrend.SIDEWAYS,
    ) -> HedgePlan:
        """
        Create a complete hedging plan with phased entries.

        Returns structured plan with:
        - Phase-by-phase entry points
        - Hedge sizes for each phase
        - Stop-loss recommendations
        - Estimated IL reduction
        """
        total_hedge = self.calculate_hedge_size(lp_position, trend)
        triggers = self.generate_phase_triggers(lp_position)
        current_delta = self.calculate_delta(lp_position)

        phases = []
        cumulative_hedge = 0.0

        for i, trigger in enumerate(triggers):
            phase_hedge = total_hedge * self.phases[i]
            cumulative_hedge += phase_hedge

            # Calculate stop-loss (2% above trigger for shorts)
            stop_loss = trigger["trigger_price"] * 1.02

            phases.append({
                "phase": trigger["phase"],
                "trigger_price": trigger["trigger_price"],
                "hedge_size_usd": round(phase_hedge, 2),
                "cumulative_hedge_usd": round(cumulative_hedge, 2),
                "direction": "short",
                "stop_loss": round(stop_loss, 2),
                "delta_at_entry": trigger["delta_at_trigger"],
                "allocation_pct": trigger["allocation_pct"],
            })

        # Estimate IL reduction from hedging
        # Simplified model: hedge effectiveness ~50-60%
        il_reduction = 0.55 if trend == MarketTrend.SIDEWAYS else (
            0.45 if trend == MarketTrend.BULLISH else 0.65
        )

        # Net delta after full hedge deployment
        net_delta = current_delta - (total_hedge / lp_position.capital)

        return HedgePlan(
            lp_position=lp_position,
            trend=trend,
            phases=phases,
            total_hedge_notional=total_hedge,
            net_delta=round(net_delta, 4),
            estimated_il_reduction=il_reduction,
        )

    def calculate_rebalance_signal(
        self,
        lp_position: LPPosition,
        current_hedge: float,
        trend: MarketTrend = MarketTrend.SIDEWAYS,
        threshold: float = 0.15,
    ) -> dict:
        """
        Calculate if hedge rebalancing is needed.

        Returns signal with action recommendation.
        """
        target_hedge = self.calculate_hedge_size(lp_position, trend)
        current_delta = self.calculate_delta(lp_position)
        hedge_delta = current_hedge / lp_position.capital if lp_position.capital > 0 else 0
        net_delta = current_delta - hedge_delta

        deviation = abs(net_delta)
        needs_rebalance = deviation > threshold

        if needs_rebalance:
            if net_delta > 0:
                action = "increase_short"
                adjustment = target_hedge - current_hedge
            else:
                action = "decrease_short"
                adjustment = current_hedge - target_hedge
        else:
            action = "hold"
            adjustment = 0

        return {
            "needs_rebalance": needs_rebalance,
            "action": action,
            "current_delta": current_delta,
            "hedge_delta": round(hedge_delta, 4),
            "net_delta": round(net_delta, 4),
            "deviation_pct": round(deviation * 100, 2),
            "threshold_pct": threshold * 100,
            "target_hedge_usd": target_hedge,
            "current_hedge_usd": current_hedge,
            "adjustment_usd": round(adjustment, 2),
        }

    def calculate_delta_curve(
        self,
        lower_tick: float,
        upper_tick: float,
        num_points: int = 50,
    ) -> dict:
        """
        Generate delta curve data for visualization.

        Returns price points and corresponding deltas.
        """
        prices = np.linspace(lower_tick, upper_tick, num_points)
        deltas = []

        for price in prices:
            rel_pos = (price - lower_tick) / (upper_tick - lower_tick)
            delta = self.delta_min + (self.delta_max - self.delta_min) * (1 - rel_pos)
            deltas.append(round(delta, 4))

        return {
            "prices": [round(p, 2) for p in prices],
            "deltas": deltas,
            "lower_tick": lower_tick,
            "upper_tick": upper_tick,
        }

    def calculate_il_curve(
        self,
        entry_price: float,
        price_range_pct: float = 0.5,
        num_points: int = 50,
    ) -> dict:
        """
        Generate IL curve data for visualization.

        Shows IL at various price deviations from entry.
        """
        min_price = entry_price * (1 - price_range_pct)
        max_price = entry_price * (1 + price_range_pct)
        prices = np.linspace(min_price, max_price, num_points)

        il_values = []
        for price in prices:
            il = self.calculate_impermanent_loss(entry_price, price)
            il_values.append(round(il * 100, 4))  # As percentage

        return {
            "prices": [round(p, 2) for p in prices],
            "il_percent": il_values,
            "entry_price": entry_price,
        }


def classify_trend_from_indicators(
    rsi: float,
    macd_histogram: float,
    adx: float,
    price_vs_sma: float,  # Current price / SMA ratio
) -> MarketTrend:
    """
    Classify market trend from technical indicators.

    Args:
        rsi: Relative Strength Index (0-100)
        macd_histogram: MACD histogram value
        adx: Average Directional Index (trend strength)
        price_vs_sma: Price relative to SMA (e.g., 1.05 = 5% above)

    Returns:
        MarketTrend classification
    """
    bullish_signals = 0
    bearish_signals = 0

    # RSI signals
    if rsi > 70:
        bullish_signals += 1
    elif rsi < 30:
        bearish_signals += 1

    # MACD signals
    if macd_histogram > 0:
        bullish_signals += 1
    elif macd_histogram < 0:
        bearish_signals += 1

    # Price vs SMA
    if price_vs_sma > 1.02:
        bullish_signals += 1
    elif price_vs_sma < 0.98:
        bearish_signals += 1

    # ADX indicates trend strength - if weak, likely sideways
    if adx < 25:
        return MarketTrend.SIDEWAYS

    # Determine trend from signals
    if bullish_signals >= 2 and bullish_signals > bearish_signals:
        return MarketTrend.BULLISH
    elif bearish_signals >= 2 and bearish_signals > bullish_signals:
        return MarketTrend.BEARISH
    else:
        return MarketTrend.SIDEWAYS
