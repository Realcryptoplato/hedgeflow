"""
Monte Carlo Simulation Engine for HedgeFlow

Provides probabilistic analysis of LP positions and hedging strategies.
Simulates price movements to estimate PnL distributions and tail risks.
"""
from dataclasses import dataclass
from typing import Optional
import numpy as np
from scipy import stats
from .hedging import LPPosition, HedgingEngine, MarketTrend


@dataclass
class SimulationResult:
    """Results from Monte Carlo simulation"""
    num_runs: int
    time_horizon_days: int
    initial_capital: float

    # PnL Statistics
    mean_pnl: float
    median_pnl: float
    std_pnl: float
    min_pnl: float
    max_pnl: float

    # Risk Metrics
    var_95: float  # Value at Risk (95%)
    var_99: float  # Value at Risk (99%)
    cvar_95: float  # Conditional VaR (Expected Shortfall)
    max_drawdown: float

    # Probability Analysis
    prob_profit: float
    prob_loss_10pct: float
    prob_loss_20pct: float

    # Percentiles
    percentile_5: float
    percentile_25: float
    percentile_75: float
    percentile_95: float

    # Raw data for visualization
    pnl_distribution: list[float]
    price_paths: Optional[list[list[float]]] = None


@dataclass
class ScenarioResult:
    """Result from a specific scenario simulation"""
    scenario_name: str
    price_change_pct: float
    lp_pnl: float
    hedge_pnl: float
    net_pnl: float
    il_amount: float
    il_hedged_pct: float


class MonteCarloSimulator:
    """
    Monte Carlo simulation engine for DeFi LP analysis.

    Uses Geometric Brownian Motion (GBM) for price simulation:
    dS = μSdt + σSdW

    Where:
    - S = price
    - μ = drift (expected return)
    - σ = volatility
    - dW = Wiener process increment
    """

    # Default crypto volatility parameters
    DEFAULT_ANNUAL_VOL = 0.80  # 80% annual volatility (typical for ETH)
    DEFAULT_DRIFT = 0.0  # Neutral drift for conservative estimates

    def __init__(
        self,
        annual_volatility: float = DEFAULT_ANNUAL_VOL,
        annual_drift: float = DEFAULT_DRIFT,
        seed: Optional[int] = None,
    ):
        """
        Initialize Monte Carlo simulator.

        Args:
            annual_volatility: Annualized volatility (e.g., 0.8 = 80%)
            annual_drift: Annualized drift/expected return
            seed: Random seed for reproducibility
        """
        self.annual_vol = annual_volatility
        self.annual_drift = annual_drift
        self.rng = np.random.default_rng(seed)

        # Convert to daily parameters
        self.daily_vol = annual_volatility / np.sqrt(365)
        self.daily_drift = annual_drift / 365

    def simulate_price_paths(
        self,
        initial_price: float,
        num_days: int,
        num_paths: int,
    ) -> np.ndarray:
        """
        Simulate price paths using Geometric Brownian Motion.

        Returns array of shape (num_paths, num_days + 1)
        """
        dt = 1  # Daily steps

        # Generate random returns
        random_returns = self.rng.normal(
            self.daily_drift - 0.5 * self.daily_vol**2,
            self.daily_vol,
            (num_paths, num_days),
        )

        # Calculate cumulative returns
        cumulative_returns = np.cumsum(random_returns, axis=1)

        # Generate price paths
        price_paths = np.zeros((num_paths, num_days + 1))
        price_paths[:, 0] = initial_price
        price_paths[:, 1:] = initial_price * np.exp(cumulative_returns)

        return price_paths

    def calculate_lp_value(
        self,
        lp_position: LPPosition,
        final_price: float,
    ) -> dict:
        """
        Calculate LP position value at a given final price.

        Accounts for:
        - Concentrated liquidity mechanics
        - Impermanent loss
        - Range boundaries
        """
        hedging_engine = HedgingEngine()

        # Calculate IL
        il = hedging_engine.calculate_impermanent_loss(
            lp_position.entry_price,
            final_price,
        )

        # Calculate position value
        price_ratio = final_price / lp_position.entry_price

        # If price is within range, apply IL
        if lp_position.lower_tick <= final_price <= lp_position.upper_tick:
            # Standard LP value with IL
            hold_value = lp_position.capital * (1 + (price_ratio - 1) / 2)
            lp_value = hold_value * (1 + il)
        elif final_price < lp_position.lower_tick:
            # Price below range - 100% in volatile asset
            lp_value = lp_position.capital * price_ratio
        else:
            # Price above range - 100% in stable asset
            lp_value = lp_position.capital

        return {
            "final_price": final_price,
            "lp_value": lp_value,
            "il_percent": il * 100,
            "pnl": lp_value - lp_position.capital,
            "pnl_percent": ((lp_value / lp_position.capital) - 1) * 100,
        }

    def calculate_hedge_pnl(
        self,
        hedge_size: float,
        entry_price: float,
        exit_price: float,
        direction: str = "short",
    ) -> float:
        """
        Calculate PnL from hedge position.

        For shorts: PnL = size * (entry - exit) / entry
        For longs: PnL = size * (exit - entry) / entry
        """
        price_change = (exit_price - entry_price) / entry_price

        if direction == "short":
            return -hedge_size * price_change
        else:
            return hedge_size * price_change

    def run_simulation(
        self,
        lp_position: LPPosition,
        hedge_ratio: float = 1.0,
        num_runs: int = 1000,
        time_horizon_days: int = 30,
        trend: MarketTrend = MarketTrend.SIDEWAYS,
        include_paths: bool = False,
    ) -> SimulationResult:
        """
        Run Monte Carlo simulation for LP + hedge strategy.

        Args:
            lp_position: The LP position to simulate
            hedge_ratio: Hedge size as ratio of optimal (1.0 = full hedge)
            num_runs: Number of simulation paths
            time_horizon_days: Simulation time horizon
            trend: Market trend for hedge sizing
            include_paths: Whether to include raw price paths

        Returns:
            SimulationResult with comprehensive statistics
        """
        hedging_engine = HedgingEngine()

        # Calculate hedge parameters
        optimal_hedge = hedging_engine.calculate_hedge_size(lp_position, trend)
        actual_hedge = optimal_hedge * hedge_ratio

        # Simulate price paths
        price_paths = self.simulate_price_paths(
            lp_position.current_price,
            time_horizon_days,
            num_runs,
        )

        # Calculate PnL for each path
        pnl_list = []

        for i in range(num_runs):
            final_price = price_paths[i, -1]

            # LP PnL
            lp_result = self.calculate_lp_value(
                LPPosition(
                    pair=lp_position.pair,
                    lower_tick=lp_position.lower_tick,
                    upper_tick=lp_position.upper_tick,
                    capital=lp_position.capital,
                    entry_price=lp_position.current_price,
                    current_price=final_price,
                ),
                final_price,
            )
            lp_pnl = lp_result["pnl"]

            # Hedge PnL
            hedge_pnl = self.calculate_hedge_pnl(
                actual_hedge,
                lp_position.current_price,
                final_price,
                direction="short",
            )

            # Net PnL
            net_pnl = lp_pnl + hedge_pnl
            pnl_list.append(net_pnl)

        pnl_array = np.array(pnl_list)

        # Calculate statistics
        mean_pnl = float(np.mean(pnl_array))
        median_pnl = float(np.median(pnl_array))
        std_pnl = float(np.std(pnl_array))

        # VaR and CVaR (negative values indicate losses)
        var_95 = float(np.percentile(pnl_array, 5))
        var_99 = float(np.percentile(pnl_array, 1))
        cvar_95 = float(np.mean(pnl_array[pnl_array <= var_95]))

        # Max drawdown (simplified - from initial capital)
        min_pnl = float(np.min(pnl_array))
        max_drawdown = min_pnl / lp_position.capital if lp_position.capital > 0 else 0

        # Probability analysis
        prob_profit = float(np.mean(pnl_array > 0))
        prob_loss_10 = float(np.mean(pnl_array < -0.1 * lp_position.capital))
        prob_loss_20 = float(np.mean(pnl_array < -0.2 * lp_position.capital))

        # Percentiles
        percentiles = np.percentile(pnl_array, [5, 25, 75, 95])

        # Prepare paths for visualization (subsample if needed)
        paths_output = None
        if include_paths:
            sample_size = min(100, num_runs)
            sample_indices = self.rng.choice(num_runs, sample_size, replace=False)
            paths_output = [
                [round(p, 2) for p in price_paths[i].tolist()]
                for i in sample_indices
            ]

        return SimulationResult(
            num_runs=num_runs,
            time_horizon_days=time_horizon_days,
            initial_capital=lp_position.capital,
            mean_pnl=round(mean_pnl, 2),
            median_pnl=round(median_pnl, 2),
            std_pnl=round(std_pnl, 2),
            min_pnl=round(min_pnl, 2),
            max_pnl=round(float(np.max(pnl_array)), 2),
            var_95=round(var_95, 2),
            var_99=round(var_99, 2),
            cvar_95=round(cvar_95, 2),
            max_drawdown=round(max_drawdown * 100, 2),
            prob_profit=round(prob_profit * 100, 2),
            prob_loss_10pct=round(prob_loss_10 * 100, 2),
            prob_loss_20pct=round(prob_loss_20 * 100, 2),
            percentile_5=round(float(percentiles[0]), 2),
            percentile_25=round(float(percentiles[1]), 2),
            percentile_75=round(float(percentiles[2]), 2),
            percentile_95=round(float(percentiles[3]), 2),
            pnl_distribution=[round(p, 2) for p in pnl_array.tolist()],
            price_paths=paths_output,
        )

    def run_scenario_analysis(
        self,
        lp_position: LPPosition,
        hedge_ratio: float = 1.0,
        trend: MarketTrend = MarketTrend.SIDEWAYS,
    ) -> list[ScenarioResult]:
        """
        Run deterministic scenario analysis.

        Tests specific price scenarios:
        - Crash (-30%, -20%, -10%)
        - Sideways (0%)
        - Rally (+10%, +20%, +30%)
        """
        hedging_engine = HedgingEngine()
        optimal_hedge = hedging_engine.calculate_hedge_size(lp_position, trend)
        actual_hedge = optimal_hedge * hedge_ratio

        scenarios = [
            ("Severe Crash", -0.30),
            ("Major Drop", -0.20),
            ("Minor Drop", -0.10),
            ("Sideways", 0.00),
            ("Minor Rally", 0.10),
            ("Major Rally", 0.20),
            ("Strong Rally", 0.30),
        ]

        results = []

        for name, change in scenarios:
            final_price = lp_position.current_price * (1 + change)

            # LP PnL
            temp_position = LPPosition(
                pair=lp_position.pair,
                lower_tick=lp_position.lower_tick,
                upper_tick=lp_position.upper_tick,
                capital=lp_position.capital,
                entry_price=lp_position.current_price,
                current_price=final_price,
            )
            lp_result = self.calculate_lp_value(temp_position, final_price)
            lp_pnl = lp_result["pnl"]

            # Hedge PnL
            hedge_pnl = self.calculate_hedge_pnl(
                actual_hedge,
                lp_position.current_price,
                final_price,
                direction="short",
            )

            # Calculate IL amount
            il_amount = abs(lp_result["il_percent"] / 100 * lp_position.capital)

            # How much of IL was hedged
            il_hedged = min(100, abs(hedge_pnl / il_amount * 100)) if il_amount > 0 else 0

            results.append(ScenarioResult(
                scenario_name=name,
                price_change_pct=change * 100,
                lp_pnl=round(lp_pnl, 2),
                hedge_pnl=round(hedge_pnl, 2),
                net_pnl=round(lp_pnl + hedge_pnl, 2),
                il_amount=round(il_amount, 2),
                il_hedged_pct=round(il_hedged, 2),
            ))

        return results

    def stress_test(
        self,
        lp_position: LPPosition,
        hedge_ratio: float = 1.0,
        trend: MarketTrend = MarketTrend.SIDEWAYS,
    ) -> dict:
        """
        Run stress test with extreme scenarios.

        Tests tail risk events based on historical crypto crashes.
        """
        hedging_engine = HedgingEngine()
        optimal_hedge = hedging_engine.calculate_hedge_size(lp_position, trend)
        actual_hedge = optimal_hedge * hedge_ratio

        stress_scenarios = {
            "Flash Crash (May 2021)": -0.35,
            "LUNA Collapse": -0.50,
            "FTX Contagion": -0.25,
            "Black Swan (-60%)": -0.60,
            "Extreme Rally (+100%)": 1.00,
        }

        results = {}

        for event_name, change in stress_scenarios.items():
            final_price = lp_position.current_price * (1 + change)

            temp_position = LPPosition(
                pair=lp_position.pair,
                lower_tick=lp_position.lower_tick,
                upper_tick=lp_position.upper_tick,
                capital=lp_position.capital,
                entry_price=lp_position.current_price,
                current_price=final_price,
            )

            lp_result = self.calculate_lp_value(temp_position, final_price)
            hedge_pnl = self.calculate_hedge_pnl(
                actual_hedge,
                lp_position.current_price,
                final_price,
            )

            unhedged_pnl = lp_result["pnl"]
            hedged_pnl = unhedged_pnl + hedge_pnl

            results[event_name] = {
                "price_change_pct": change * 100,
                "unhedged_pnl": round(unhedged_pnl, 2),
                "hedged_pnl": round(hedged_pnl, 2),
                "hedge_benefit": round(hedged_pnl - unhedged_pnl, 2),
                "loss_reduction_pct": round(
                    (1 - abs(hedged_pnl) / abs(unhedged_pnl)) * 100, 2
                ) if unhedged_pnl != 0 else 0,
            }

        return results

    def compare_strategies(
        self,
        lp_position: LPPosition,
        num_runs: int = 1000,
        time_horizon_days: int = 30,
    ) -> dict:
        """
        Compare different hedging strategies.

        Strategies:
        - No hedge
        - 50% hedge
        - 100% hedge (delta-neutral)
        - 120% hedge (over-hedge for bearish)
        """
        strategies = {
            "No Hedge": 0.0,
            "Light Hedge (50%)": 0.5,
            "Full Hedge (100%)": 1.0,
            "Over-Hedge (120%)": 1.2,
        }

        results = {}

        for name, ratio in strategies.items():
            sim_result = self.run_simulation(
                lp_position,
                hedge_ratio=ratio,
                num_runs=num_runs,
                time_horizon_days=time_horizon_days,
            )

            results[name] = {
                "hedge_ratio": ratio * 100,
                "mean_pnl": sim_result.mean_pnl,
                "var_95": sim_result.var_95,
                "prob_profit": sim_result.prob_profit,
                "prob_loss_20pct": sim_result.prob_loss_20pct,
                "sharpe_ratio": round(
                    sim_result.mean_pnl / sim_result.std_pnl, 3
                ) if sim_result.std_pnl > 0 else 0,
            }

        return results
