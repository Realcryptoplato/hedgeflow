"""Monte Carlo simulation endpoints"""
from fastapi import APIRouter, HTTPException
from app.core.hedging import LPPosition, MarketTrend as CoreMarketTrend
from app.core.monte_carlo import MonteCarloSimulator
from app.api.schemas import (
    SimulationRequest,
    SimulationResponse,
    ScenarioResponse,
    StrategyComparisonResponse,
    MarketTrend,
)

router = APIRouter()


def _map_trend(trend: MarketTrend) -> CoreMarketTrend:
    """Map API trend enum to core enum"""
    return CoreMarketTrend(trend.value)


@router.post("/monte-carlo", response_model=SimulationResponse)
async def run_monte_carlo(request: SimulationRequest):
    """
    Run Monte Carlo simulation for LP + hedge strategy.

    Simulates multiple price paths and calculates PnL distribution,
    risk metrics (VaR, CVaR), and probability statistics.
    """
    try:
        simulator = MonteCarloSimulator(
            annual_volatility=request.annual_volatility,
            seed=42,  # For reproducibility
        )

        lp_position = LPPosition(
            pair=request.pair,
            lower_tick=request.lower_tick,
            upper_tick=request.upper_tick,
            capital=request.capital,
            entry_price=request.current_price,
            current_price=request.current_price,
        )

        result = simulator.run_simulation(
            lp_position=lp_position,
            hedge_ratio=request.hedge_ratio,
            num_runs=request.num_runs,
            time_horizon_days=request.time_horizon_days,
            trend=_map_trend(request.trend),
            include_paths=request.include_paths,
        )

        return SimulationResponse(
            num_runs=result.num_runs,
            time_horizon_days=result.time_horizon_days,
            initial_capital=result.initial_capital,
            mean_pnl=result.mean_pnl,
            median_pnl=result.median_pnl,
            std_pnl=result.std_pnl,
            min_pnl=result.min_pnl,
            max_pnl=result.max_pnl,
            var_95=result.var_95,
            var_99=result.var_99,
            cvar_95=result.cvar_95,
            max_drawdown=result.max_drawdown,
            prob_profit=result.prob_profit,
            prob_loss_10pct=result.prob_loss_10pct,
            prob_loss_20pct=result.prob_loss_20pct,
            percentile_5=result.percentile_5,
            percentile_25=result.percentile_25,
            percentile_75=result.percentile_75,
            percentile_95=result.percentile_95,
            pnl_distribution=result.pnl_distribution,
            price_paths=result.price_paths,
        )

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/scenarios", response_model=list[ScenarioResponse])
async def run_scenario_analysis(request: SimulationRequest):
    """
    Run deterministic scenario analysis.

    Tests specific price scenarios from -30% crash to +30% rally
    and calculates LP PnL, hedge PnL, and net outcome.
    """
    try:
        simulator = MonteCarloSimulator()

        lp_position = LPPosition(
            pair=request.pair,
            lower_tick=request.lower_tick,
            upper_tick=request.upper_tick,
            capital=request.capital,
            entry_price=request.current_price,
            current_price=request.current_price,
        )

        results = simulator.run_scenario_analysis(
            lp_position=lp_position,
            hedge_ratio=request.hedge_ratio,
            trend=_map_trend(request.trend),
        )

        return [
            ScenarioResponse(
                scenario_name=r.scenario_name,
                price_change_pct=r.price_change_pct,
                lp_pnl=r.lp_pnl,
                hedge_pnl=r.hedge_pnl,
                net_pnl=r.net_pnl,
                il_amount=r.il_amount,
                il_hedged_pct=r.il_hedged_pct,
            )
            for r in results
        ]

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stress-test")
async def run_stress_test(request: SimulationRequest):
    """
    Run stress test with extreme historical scenarios.

    Tests tail risk events like flash crashes, major collapses,
    and extreme rallies.
    """
    try:
        simulator = MonteCarloSimulator()

        lp_position = LPPosition(
            pair=request.pair,
            lower_tick=request.lower_tick,
            upper_tick=request.upper_tick,
            capital=request.capital,
            entry_price=request.current_price,
            current_price=request.current_price,
        )

        results = simulator.stress_test(
            lp_position=lp_position,
            hedge_ratio=request.hedge_ratio,
            trend=_map_trend(request.trend),
        )

        return {
            "capital": request.capital,
            "hedge_ratio": request.hedge_ratio,
            "scenarios": results,
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/compare-strategies", response_model=list[StrategyComparisonResponse])
async def compare_strategies(request: SimulationRequest):
    """
    Compare different hedging strategies.

    Tests no hedge, 50%, 100%, and 120% hedge ratios
    and compares risk-adjusted returns.
    """
    try:
        simulator = MonteCarloSimulator(
            annual_volatility=request.annual_volatility,
        )

        lp_position = LPPosition(
            pair=request.pair,
            lower_tick=request.lower_tick,
            upper_tick=request.upper_tick,
            capital=request.capital,
            entry_price=request.current_price,
            current_price=request.current_price,
        )

        results = simulator.compare_strategies(
            lp_position=lp_position,
            num_runs=min(request.num_runs, 1000),
            time_horizon_days=request.time_horizon_days,
        )

        return [
            StrategyComparisonResponse(
                strategy_name=name,
                hedge_ratio=data["hedge_ratio"],
                mean_pnl=data["mean_pnl"],
                var_95=data["var_95"],
                prob_profit=data["prob_profit"],
                prob_loss_20pct=data["prob_loss_20pct"],
                sharpe_ratio=data["sharpe_ratio"],
            )
            for name, data in results.items()
        ]

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
