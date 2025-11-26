"""Pydantic schemas for API requests and responses"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


# Enums
class MarketTrend(str, Enum):
    BULLISH = "bullish"
    SIDEWAYS = "sideways"
    BEARISH = "bearish"


class PositionStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"
    LIQUIDATED = "liquidated"


# Base Schemas
class LPPositionBase(BaseModel):
    """Base LP position data"""
    pair: str = Field(..., example="ETH/USDC")
    lower_tick: float = Field(..., gt=0, example=2500.0)
    upper_tick: float = Field(..., gt=0, example=3500.0)
    capital: float = Field(..., gt=0, example=10000.0)
    entry_price: float = Field(..., gt=0, example=3000.0)
    current_price: float = Field(..., gt=0, example=3100.0)


class LPPositionCreate(LPPositionBase):
    """Schema for creating a new LP position"""
    protocol: str = Field(default="uniswap_v3", example="uniswap_v3")
    chain: str = Field(default="ethereum", example="ethereum")
    pool_address: Optional[str] = None
    trend: MarketTrend = Field(default=MarketTrend.SIDEWAYS)
    hedge_platform: Optional[str] = Field(default=None, example="dydx")
    notes: Optional[str] = None


class LPPositionUpdate(BaseModel):
    """Schema for updating an LP position"""
    current_price: Optional[float] = None
    trend: Optional[MarketTrend] = None
    current_hedge: Optional[float] = None
    status: Optional[PositionStatus] = None
    notes: Optional[str] = None


class LPPositionResponse(LPPositionBase):
    """Full LP position response"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    protocol: str
    chain: str
    pool_address: Optional[str]
    lp_value: float
    current_delta: float
    current_il: float
    net_delta: float
    trend: MarketTrend
    target_hedge: float
    current_hedge: float
    hedge_platform: Optional[str]
    status: PositionStatus
    is_hedged: bool
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


# Hedging Schemas
class HedgePlanRequest(BaseModel):
    """Request for hedge plan calculation"""
    pair: str = Field(..., example="ETH/USDC")
    lower_tick: float = Field(..., gt=0, example=2500.0)
    upper_tick: float = Field(..., gt=0, example=3500.0)
    capital: float = Field(..., gt=0, example=10000.0)
    entry_price: float = Field(..., gt=0, example=3000.0)
    current_price: float = Field(..., gt=0, example=3100.0)
    trend: MarketTrend = Field(default=MarketTrend.SIDEWAYS)


class HedgePhase(BaseModel):
    """Individual hedge phase"""
    phase: int
    trigger_price: float
    hedge_size_usd: float
    cumulative_hedge_usd: float
    direction: str
    stop_loss: float
    delta_at_entry: float
    allocation_pct: float


class HedgePlanResponse(BaseModel):
    """Hedge plan response"""
    pair: str
    lower_tick: float
    upper_tick: float
    capital: float
    trend: MarketTrend
    phases: list[HedgePhase]
    total_hedge_notional: float
    net_delta: float
    estimated_il_reduction: float


class RebalanceSignalRequest(BaseModel):
    """Request for rebalance signal"""
    pair: str
    lower_tick: float
    upper_tick: float
    capital: float
    entry_price: float
    current_price: float
    current_hedge: float
    trend: MarketTrend = MarketTrend.SIDEWAYS
    threshold: float = Field(default=0.15, ge=0.05, le=0.5)


class RebalanceSignalResponse(BaseModel):
    """Rebalance signal response"""
    needs_rebalance: bool
    action: str
    current_delta: float
    hedge_delta: float
    net_delta: float
    deviation_pct: float
    threshold_pct: float
    target_hedge_usd: float
    current_hedge_usd: float
    adjustment_usd: float


# Monte Carlo Schemas
class SimulationRequest(BaseModel):
    """Request for Monte Carlo simulation"""
    pair: str
    lower_tick: float
    upper_tick: float
    capital: float
    current_price: float
    hedge_ratio: float = Field(default=1.0, ge=0, le=2.0)
    num_runs: int = Field(default=1000, ge=100, le=5000)
    time_horizon_days: int = Field(default=30, ge=1, le=365)
    annual_volatility: float = Field(default=0.8, ge=0.1, le=3.0)
    trend: MarketTrend = MarketTrend.SIDEWAYS
    include_paths: bool = False


class SimulationResponse(BaseModel):
    """Monte Carlo simulation response"""
    num_runs: int
    time_horizon_days: int
    initial_capital: float
    mean_pnl: float
    median_pnl: float
    std_pnl: float
    min_pnl: float
    max_pnl: float
    var_95: float
    var_99: float
    cvar_95: float
    max_drawdown: float
    prob_profit: float
    prob_loss_10pct: float
    prob_loss_20pct: float
    percentile_5: float
    percentile_25: float
    percentile_75: float
    percentile_95: float
    pnl_distribution: list[float]
    price_paths: Optional[list[list[float]]] = None


class ScenarioResponse(BaseModel):
    """Scenario analysis response"""
    scenario_name: str
    price_change_pct: float
    lp_pnl: float
    hedge_pnl: float
    net_pnl: float
    il_amount: float
    il_hedged_pct: float


class StrategyComparisonResponse(BaseModel):
    """Strategy comparison response"""
    strategy_name: str
    hedge_ratio: float
    mean_pnl: float
    var_95: float
    prob_profit: float
    prob_loss_20pct: float
    sharpe_ratio: float


# Pool Scanner Schemas
class PoolSearchRequest(BaseModel):
    """Request for pool search"""
    query: str = Field(..., min_length=2, example="ETH/USDC")
    min_tvl: float = Field(default=50000, ge=0)


class PoolResponse(BaseModel):
    """Pool data response"""
    pool_id: Optional[str]
    symbol: Optional[str]
    project: Optional[str]
    chain: Optional[str]
    tvl_usd: Optional[float]
    apy_base: Optional[float]
    apy_reward: Optional[float]
    apy_total: Optional[float]
    il_risk: Optional[str]
    exposure: Optional[str]
    pool_meta: Optional[str]


class PoolRiskResponse(BaseModel):
    """Pool risk analysis response"""
    risk_level: str
    risk_score: int
    risk_factors: list[str]
    recommendation: str


# Price Oracle Schemas
class PriceResponse(BaseModel):
    """Price data response"""
    token: str
    price: Optional[float]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MarketDataResponse(BaseModel):
    """Market data response"""
    symbol: str
    name: Optional[str]
    current_price: Optional[float]
    market_cap: Optional[float]
    total_volume: Optional[float]
    price_change_24h: Optional[float]
    price_change_7d: Optional[float]
    price_change_30d: Optional[float]
    ath: Optional[float]
    ath_change_percentage: Optional[float]
    atl: Optional[float]


# Curve Data Schemas
class DeltaCurveResponse(BaseModel):
    """Delta curve data for visualization"""
    prices: list[float]
    deltas: list[float]
    lower_tick: float
    upper_tick: float


class ILCurveResponse(BaseModel):
    """IL curve data for visualization"""
    prices: list[float]
    il_percent: list[float]
    entry_price: float


# Alert Schemas
class AlertCreate(BaseModel):
    """Create alert request"""
    position_id: int
    alert_type: str
    trigger_value: float
    message: Optional[str] = None


class AlertResponse(BaseModel):
    """Alert response"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    position_id: Optional[int]
    alert_type: str
    title: str
    message: str
    severity: str
    trigger_value: Optional[float]
    current_value: Optional[float]
    status: str
    created_at: datetime


# Health Check
class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    timestamp: datetime
