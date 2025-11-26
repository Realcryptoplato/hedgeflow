"""Position and Hedge models"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, Boolean, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from .base import Base, TimestampMixin


class PositionStatus(str, enum.Enum):
    """Position lifecycle status"""
    ACTIVE = "active"
    CLOSED = "closed"
    LIQUIDATED = "liquidated"


class MarketTrend(str, enum.Enum):
    """Market trend classification"""
    BULLISH = "bullish"
    SIDEWAYS = "sideways"
    BEARISH = "bearish"


class AlertType(str, enum.Enum):
    """Alert type classification"""
    REBALANCE = "rebalance"
    PHASE_TRIGGER = "phase_trigger"
    PRICE_ALERT = "price_alert"
    IL_WARNING = "il_warning"
    LIQUIDATION_RISK = "liquidation_risk"


class AlertStatus(str, enum.Enum):
    """Alert status"""
    PENDING = "pending"
    SENT = "sent"
    ACKNOWLEDGED = "acknowledged"
    DISMISSED = "dismissed"


class Position(Base, TimestampMixin):
    """LP Position model"""
    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    # Pool Information
    pair: Mapped[str] = mapped_column(String(50))  # e.g., "ETH/USDC"
    protocol: Mapped[str] = mapped_column(String(50))  # e.g., "uniswap_v3"
    chain: Mapped[str] = mapped_column(String(50), default="ethereum")
    pool_address: Mapped[Optional[str]] = mapped_column(String(42), nullable=True)

    # Position Parameters
    lower_tick: Mapped[float] = mapped_column(Float)
    upper_tick: Mapped[float] = mapped_column(Float)
    capital: Mapped[float] = mapped_column(Float)
    entry_price: Mapped[float] = mapped_column(Float)

    # Current State
    current_price: Mapped[float] = mapped_column(Float)
    token0_amount: Mapped[float] = mapped_column(Float, default=0.0)
    token1_amount: Mapped[float] = mapped_column(Float, default=0.0)
    lp_value: Mapped[float] = mapped_column(Float, default=0.0)

    # Calculated Metrics (updated periodically)
    current_delta: Mapped[float] = mapped_column(Float, default=0.0)
    current_il: Mapped[float] = mapped_column(Float, default=0.0)
    net_delta: Mapped[float] = mapped_column(Float, default=0.0)

    # Hedge Parameters
    trend: Mapped[MarketTrend] = mapped_column(
        SQLEnum(MarketTrend),
        default=MarketTrend.SIDEWAYS,
    )
    target_hedge: Mapped[float] = mapped_column(Float, default=0.0)
    current_hedge: Mapped[float] = mapped_column(Float, default=0.0)
    hedge_platform: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Status
    status: Mapped[PositionStatus] = mapped_column(
        SQLEnum(PositionStatus),
        default=PositionStatus.ACTIVE,
    )
    is_hedged: Mapped[bool] = mapped_column(Boolean, default=False)

    # Notes
    notes: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Relationships
    user = relationship("User", back_populates="positions")
    hedge_entries = relationship("HedgeEntry", back_populates="position", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="position", cascade="all, delete-orphan")


class HedgeEntry(Base, TimestampMixin):
    """Hedge position entry (phase tracking)"""
    __tablename__ = "hedge_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    position_id: Mapped[int] = mapped_column(ForeignKey("positions.id"), index=True)

    # Phase Information
    phase: Mapped[int] = mapped_column(Integer)  # 1-4
    trigger_price: Mapped[float] = mapped_column(Float)

    # Hedge Details
    hedge_size: Mapped[float] = mapped_column(Float)
    entry_price: Mapped[float] = mapped_column(Float)
    direction: Mapped[str] = mapped_column(String(10), default="short")
    leverage: Mapped[float] = mapped_column(Float, default=1.0)

    # Risk Management
    stop_loss: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    take_profit: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    close_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    realized_pnl: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Execution
    platform: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    tx_hash: Mapped[Optional[str]] = mapped_column(String(66), nullable=True)

    # Relationship
    position = relationship("Position", back_populates="hedge_entries")


class Alert(Base, TimestampMixin):
    """Alert/notification model"""
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    position_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("positions.id"),
        nullable=True,
        index=True,
    )

    # Alert Details
    alert_type: Mapped[AlertType] = mapped_column(SQLEnum(AlertType))
    title: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(String(1000))
    severity: Mapped[str] = mapped_column(String(20), default="info")  # info, warning, critical

    # Trigger Data
    trigger_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Status
    status: Mapped[AlertStatus] = mapped_column(
        SQLEnum(AlertStatus),
        default=AlertStatus.PENDING,
    )

    # Delivery
    sent_email: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_push: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    user = relationship("User", back_populates="alerts")
    position = relationship("Position", back_populates="alerts")
