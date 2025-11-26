'use client'

import { useState } from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts'
import { Play, AlertTriangle, TrendingUp, Percent } from 'lucide-react'
import { formatCurrency, formatPercent, cn, getPnLColor } from '@/lib/utils'

interface ScenarioResult {
  scenario_name: string
  price_change_pct: number
  lp_pnl: number
  hedge_pnl: number
  net_pnl: number
  il_amount: number
  il_hedged_pct: number
}

const defaultParams = {
  pair: 'ETH/USDC',
  lower_tick: 2500,
  upper_tick: 3500,
  capital: 50000,
  current_price: 3000,
  hedge_ratio: 1.0,
  num_runs: 1000,
  time_horizon_days: 30,
  annual_volatility: 0.8,
}

export default function SimulationPanel() {
  const [params, setParams] = useState(defaultParams)
  const [scenarios, setScenarios] = useState<ScenarioResult[] | null>(null)
  const [simStats, setSimStats] = useState<any>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [activeTab, setActiveTab] = useState<'scenarios' | 'montecarlo'>('scenarios')

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type } = e.target
    setParams((prev) => ({
      ...prev,
      [name]: type === 'number' ? parseFloat(value) || 0 : value,
    }))
  }

  const runScenarios = async () => {
    setIsLoading(true)

    // Mock scenario results
    await new Promise((resolve) => setTimeout(resolve, 800))

    const mockScenarios: ScenarioResult[] = [
      { scenario_name: 'Severe Crash', price_change_pct: -30, lp_pnl: -8500, hedge_pnl: 7200, net_pnl: -1300, il_amount: 4200, il_hedged_pct: 85 },
      { scenario_name: 'Major Drop', price_change_pct: -20, lp_pnl: -5200, hedge_pnl: 4800, net_pnl: -400, il_amount: 2800, il_hedged_pct: 92 },
      { scenario_name: 'Minor Drop', price_change_pct: -10, lp_pnl: -2400, hedge_pnl: 2400, net_pnl: 0, il_amount: 1400, il_hedged_pct: 100 },
      { scenario_name: 'Sideways', price_change_pct: 0, lp_pnl: 0, hedge_pnl: 0, net_pnl: 0, il_amount: 0, il_hedged_pct: 100 },
      { scenario_name: 'Minor Rally', price_change_pct: 10, lp_pnl: 2800, hedge_pnl: -2400, net_pnl: 400, il_amount: 1400, il_hedged_pct: 70 },
      { scenario_name: 'Major Rally', price_change_pct: 20, lp_pnl: 6200, hedge_pnl: -4800, net_pnl: 1400, il_amount: 2800, il_hedged_pct: 50 },
      { scenario_name: 'Strong Rally', price_change_pct: 30, lp_pnl: 10500, hedge_pnl: -7200, net_pnl: 3300, il_amount: 4200, il_hedged_pct: 35 },
    ]

    setScenarios(mockScenarios)
    setIsLoading(false)
  }

  const runMonteCarlo = async () => {
    setIsLoading(true)

    // Mock Monte Carlo results
    await new Promise((resolve) => setTimeout(resolve, 1200))

    setSimStats({
      num_runs: params.num_runs,
      time_horizon_days: params.time_horizon_days,
      mean_pnl: 1250,
      median_pnl: 890,
      std_pnl: 3200,
      var_95: -4800,
      var_99: -7200,
      cvar_95: -5600,
      max_drawdown: -15.2,
      prob_profit: 58.3,
      prob_loss_10pct: 12.4,
      prob_loss_20pct: 4.2,
    })

    setIsLoading(false)
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">Simulation & Analysis</h2>
        <p className="text-dark-400">Run scenarios and Monte Carlo simulations</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Parameters */}
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-6">Simulation Parameters</h3>

          <div className="space-y-4">
            <div>
              <label className="label">Capital (USD)</label>
              <input
                type="number"
                name="capital"
                value={params.capital}
                onChange={handleInputChange}
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Current Price</label>
              <input
                type="number"
                name="current_price"
                value={params.current_price}
                onChange={handleInputChange}
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Hedge Ratio</label>
              <input
                type="number"
                name="hedge_ratio"
                value={params.hedge_ratio}
                onChange={handleInputChange}
                step="0.1"
                min="0"
                max="2"
                className="input w-full"
              />
              <p className="text-xs text-dark-400 mt-1">1.0 = Full hedge, 1.2 = Over-hedge</p>
            </div>

            <div>
              <label className="label">Annual Volatility</label>
              <input
                type="number"
                name="annual_volatility"
                value={params.annual_volatility}
                onChange={handleInputChange}
                step="0.1"
                min="0.1"
                max="3"
                className="input w-full"
              />
              <p className="text-xs text-dark-400 mt-1">ETH typical: 0.8 (80%)</p>
            </div>

            <div>
              <label className="label">Time Horizon (Days)</label>
              <input
                type="number"
                name="time_horizon_days"
                value={params.time_horizon_days}
                onChange={handleInputChange}
                min="1"
                max="365"
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Simulation Runs</label>
              <input
                type="number"
                name="num_runs"
                value={params.num_runs}
                onChange={handleInputChange}
                min="100"
                max="5000"
                className="input w-full"
              />
            </div>
          </div>

          <div className="flex gap-3 mt-6">
            <button
              onClick={runScenarios}
              disabled={isLoading}
              className="btn-primary flex-1 flex items-center justify-center gap-2"
            >
              <Play className="w-4 h-4" />
              Scenarios
            </button>
            <button
              onClick={runMonteCarlo}
              disabled={isLoading}
              className="btn-secondary flex-1 flex items-center justify-center gap-2"
            >
              <TrendingUp className="w-4 h-4" />
              Monte Carlo
            </button>
          </div>
        </div>

        {/* Results */}
        <div className="lg:col-span-2 card">
          {/* Tabs */}
          <div className="flex gap-4 mb-6 border-b border-dark-700">
            <button
              onClick={() => setActiveTab('scenarios')}
              className={cn(
                'pb-3 text-sm font-medium transition-colors',
                activeTab === 'scenarios'
                  ? 'text-primary-400 border-b-2 border-primary-400'
                  : 'text-dark-400 hover:text-white'
              )}
            >
              Scenario Analysis
            </button>
            <button
              onClick={() => setActiveTab('montecarlo')}
              className={cn(
                'pb-3 text-sm font-medium transition-colors',
                activeTab === 'montecarlo'
                  ? 'text-primary-400 border-b-2 border-primary-400'
                  : 'text-dark-400 hover:text-white'
              )}
            >
              Monte Carlo
            </button>
          </div>

          {isLoading ? (
            <div className="flex items-center justify-center h-64">
              <div className="w-8 h-8 border-2 border-primary-500/30 border-t-primary-500 rounded-full animate-spin" />
            </div>
          ) : activeTab === 'scenarios' && scenarios ? (
            <div className="space-y-6">
              {/* Scenario Chart */}
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={scenarios} margin={{ top: 10, right: 10, left: 0, bottom: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis
                      dataKey="scenario_name"
                      stroke="#64748b"
                      fontSize={10}
                      angle={-45}
                      textAnchor="end"
                      height={60}
                    />
                    <YAxis stroke="#64748b" fontSize={11} tickFormatter={(v) => `$${v / 1000}K`} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#1e293b',
                        border: '1px solid #334155',
                        borderRadius: '8px',
                        fontSize: '12px',
                      }}
                      formatter={(value: number) => [formatCurrency(value)]}
                    />
                    <Bar dataKey="net_pnl" radius={[4, 4, 0, 0]}>
                      {scenarios.map((entry, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={entry.net_pnl >= 0 ? '#22c55e' : '#ef4444'}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Scenario Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-dark-700">
                      <th className="table-header px-3 py-2">Scenario</th>
                      <th className="table-header px-3 py-2">Price Δ</th>
                      <th className="table-header px-3 py-2">LP PnL</th>
                      <th className="table-header px-3 py-2">Hedge PnL</th>
                      <th className="table-header px-3 py-2">Net PnL</th>
                      <th className="table-header px-3 py-2">IL Hedged</th>
                    </tr>
                  </thead>
                  <tbody>
                    {scenarios.map((s) => (
                      <tr key={s.scenario_name} className="table-row">
                        <td className="px-3 py-2 text-white font-medium">{s.scenario_name}</td>
                        <td className={cn('px-3 py-2', getPnLColor(s.price_change_pct))}>
                          {formatPercent(s.price_change_pct)}
                        </td>
                        <td className={cn('px-3 py-2', getPnLColor(s.lp_pnl))}>
                          {formatCurrency(s.lp_pnl)}
                        </td>
                        <td className={cn('px-3 py-2', getPnLColor(s.hedge_pnl))}>
                          {formatCurrency(s.hedge_pnl)}
                        </td>
                        <td className={cn('px-3 py-2 font-medium', getPnLColor(s.net_pnl))}>
                          {formatCurrency(s.net_pnl)}
                        </td>
                        <td className="px-3 py-2 text-primary-400">{s.il_hedged_pct}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : activeTab === 'montecarlo' && simStats ? (
            <div className="space-y-6">
              {/* Stats Grid */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="stat-card">
                  <p className="text-dark-400 text-xs">Mean PnL</p>
                  <p className={cn('text-lg font-bold mt-1', getPnLColor(simStats.mean_pnl))}>
                    {formatCurrency(simStats.mean_pnl)}
                  </p>
                </div>
                <div className="stat-card">
                  <p className="text-dark-400 text-xs">Median PnL</p>
                  <p className={cn('text-lg font-bold mt-1', getPnLColor(simStats.median_pnl))}>
                    {formatCurrency(simStats.median_pnl)}
                  </p>
                </div>
                <div className="stat-card">
                  <p className="text-dark-400 text-xs">VaR (95%)</p>
                  <p className="text-lg font-bold text-red-400 mt-1">
                    {formatCurrency(simStats.var_95)}
                  </p>
                </div>
                <div className="stat-card">
                  <p className="text-dark-400 text-xs">Max Drawdown</p>
                  <p className="text-lg font-bold text-red-400 mt-1">
                    {simStats.max_drawdown}%
                  </p>
                </div>
              </div>

              {/* Risk Metrics */}
              <div className="p-4 bg-dark-800 rounded-lg">
                <h4 className="text-sm font-medium text-white mb-4 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-yellow-400" />
                  Risk Metrics
                </h4>
                <div className="grid grid-cols-3 gap-4">
                  <div>
                    <p className="text-xs text-dark-400">Prob. of Profit</p>
                    <p className="text-xl font-bold text-green-400">{simStats.prob_profit}%</p>
                  </div>
                  <div>
                    <p className="text-xs text-dark-400">Prob. Loss &gt;10%</p>
                    <p className="text-xl font-bold text-yellow-400">{simStats.prob_loss_10pct}%</p>
                  </div>
                  <div>
                    <p className="text-xs text-dark-400">Prob. Loss &gt;20%</p>
                    <p className="text-xl font-bold text-red-400">{simStats.prob_loss_20pct}%</p>
                  </div>
                </div>
              </div>

              {/* CVaR Info */}
              <div className="p-4 bg-yellow-900/20 border border-yellow-700/50 rounded-lg">
                <div className="flex items-start gap-3">
                  <Percent className="w-5 h-5 text-yellow-400 mt-0.5" />
                  <div>
                    <p className="text-sm font-medium text-yellow-400">Expected Shortfall (CVaR 95%)</p>
                    <p className="text-sm text-dark-300 mt-1">
                      In the worst 5% of cases, expected loss is{' '}
                      <span className="text-red-400 font-medium">{formatCurrency(simStats.cvar_95)}</span>
                    </p>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-dark-400">
              <Play className="w-12 h-12 mb-4 opacity-50" />
              <p>Run a simulation to see results</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
