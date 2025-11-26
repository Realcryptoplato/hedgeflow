'use client'

import { useState } from 'react'
import { Search, TrendingUp, TrendingDown, Minus, Calculator, FileText } from 'lucide-react'
import { formatCurrency, formatPercent, cn, getTrendBadgeClass } from '@/lib/utils'

interface HedgePhase {
  phase: number
  trigger_price: number
  hedge_size_usd: number
  cumulative_hedge_usd: number
  direction: string
  stop_loss: number
  delta_at_entry: number
  allocation_pct: number
}

interface HedgePlan {
  phases: HedgePhase[]
  total_hedge_notional: number
  net_delta: number
  estimated_il_reduction: number
}

const defaultFormData = {
  pair: 'ETH/USDC',
  lower_tick: 2500,
  upper_tick: 3500,
  capital: 50000,
  entry_price: 3000,
  current_price: 3100,
  trend: 'sideways',
}

export default function ResearchPlanner() {
  const [formData, setFormData] = useState(defaultFormData)
  const [plan, setPlan] = useState<HedgePlan | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value, type } = e.target
    setFormData((prev) => ({
      ...prev,
      [name]: type === 'number' ? parseFloat(value) || 0 : value,
    }))
  }

  const generatePlan = async () => {
    setIsLoading(true)

    // Mock plan generation - in production, call the API
    await new Promise((resolve) => setTimeout(resolve, 1000))

    const range = formData.upper_tick - formData.lower_tick
    const phases: HedgePhase[] = []
    const trendFactor = formData.trend === 'bearish' ? 1.2 : formData.trend === 'bullish' ? 0.8 : 1.0

    for (let i = 0; i < 4; i++) {
      const positionPct = 1 - (i + 1) / 4
      const triggerPrice = formData.lower_tick + positionPct * range
      const deltaAtTrigger = 0.3 + 0.7 * (1 - positionPct)
      const baseHedge = formData.capital * deltaAtTrigger * trendFactor
      const phaseHedge = baseHedge * 0.25

      phases.push({
        phase: i + 1,
        trigger_price: Math.round(triggerPrice),
        hedge_size_usd: Math.round(phaseHedge),
        cumulative_hedge_usd: Math.round(phaseHedge * (i + 1)),
        direction: 'short',
        stop_loss: Math.round(triggerPrice * 1.02),
        delta_at_entry: parseFloat(deltaAtTrigger.toFixed(4)),
        allocation_pct: 25,
      })
    }

    const totalHedge = phases.reduce((sum, p) => sum + p.hedge_size_usd, 0)

    setPlan({
      phases,
      total_hedge_notional: totalHedge,
      net_delta: parseFloat((0.3 - totalHedge / formData.capital).toFixed(4)),
      estimated_il_reduction: formData.trend === 'bearish' ? 0.65 : formData.trend === 'bullish' ? 0.45 : 0.55,
    })

    setIsLoading(false)
  }

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'bullish':
        return <TrendingUp className="w-4 h-4" />
      case 'bearish':
        return <TrendingDown className="w-4 h-4" />
      default:
        return <Minus className="w-4 h-4" />
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">Research & Entry Planner</h2>
        <p className="text-dark-400">Plan your LP position and hedging strategy</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Input Form */}
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-6 flex items-center gap-2">
            <Search className="w-5 h-5 text-primary-400" />
            Position Parameters
          </h3>

          <div className="grid grid-cols-2 gap-4">
            <div className="col-span-2">
              <label className="label">Trading Pair</label>
              <input
                type="text"
                name="pair"
                value={formData.pair}
                onChange={handleInputChange}
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Lower Price</label>
              <input
                type="number"
                name="lower_tick"
                value={formData.lower_tick}
                onChange={handleInputChange}
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Upper Price</label>
              <input
                type="number"
                name="upper_tick"
                value={formData.upper_tick}
                onChange={handleInputChange}
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Capital (USD)</label>
              <input
                type="number"
                name="capital"
                value={formData.capital}
                onChange={handleInputChange}
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Entry Price</label>
              <input
                type="number"
                name="entry_price"
                value={formData.entry_price}
                onChange={handleInputChange}
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Current Price</label>
              <input
                type="number"
                name="current_price"
                value={formData.current_price}
                onChange={handleInputChange}
                className="input w-full"
              />
            </div>

            <div>
              <label className="label">Market Trend</label>
              <select
                name="trend"
                value={formData.trend}
                onChange={handleInputChange}
                className="input w-full"
              >
                <option value="bullish">Bullish</option>
                <option value="sideways">Sideways</option>
                <option value="bearish">Bearish</option>
              </select>
            </div>
          </div>

          <button
            onClick={generatePlan}
            disabled={isLoading}
            className="btn-primary w-full mt-6 flex items-center justify-center gap-2"
          >
            {isLoading ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <Calculator className="w-4 h-4" />
                Generate Hedge Plan
              </>
            )}
          </button>
        </div>

        {/* Plan Results */}
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-6 flex items-center gap-2">
            <FileText className="w-5 h-5 text-primary-400" />
            Hedge Plan
          </h3>

          {plan ? (
            <div className="space-y-6">
              {/* Summary Stats */}
              <div className="grid grid-cols-3 gap-4">
                <div className="stat-card text-center">
                  <p className="text-dark-400 text-xs">Total Hedge</p>
                  <p className="text-lg font-bold text-white mt-1">
                    {formatCurrency(plan.total_hedge_notional)}
                  </p>
                </div>
                <div className="stat-card text-center">
                  <p className="text-dark-400 text-xs">Net Delta</p>
                  <p className="text-lg font-bold text-primary-400 mt-1">
                    {plan.net_delta.toFixed(4)}
                  </p>
                </div>
                <div className="stat-card text-center">
                  <p className="text-dark-400 text-xs">IL Reduction</p>
                  <p className="text-lg font-bold text-green-400 mt-1">
                    ~{Math.round(plan.estimated_il_reduction * 100)}%
                  </p>
                </div>
              </div>

              {/* Phase Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-dark-700">
                      <th className="table-header px-3 py-2">Phase</th>
                      <th className="table-header px-3 py-2">Trigger</th>
                      <th className="table-header px-3 py-2">Size</th>
                      <th className="table-header px-3 py-2">Delta</th>
                      <th className="table-header px-3 py-2">Stop</th>
                    </tr>
                  </thead>
                  <tbody>
                    {plan.phases.map((phase) => (
                      <tr key={phase.phase} className="table-row">
                        <td className="px-3 py-2">
                          <span className="badge-blue">Phase {phase.phase}</span>
                        </td>
                        <td className="px-3 py-2 text-white">
                          ${phase.trigger_price.toLocaleString()}
                        </td>
                        <td className="px-3 py-2 text-white">
                          {formatCurrency(phase.hedge_size_usd)}
                        </td>
                        <td className="px-3 py-2 text-primary-400">
                          {phase.delta_at_entry.toFixed(2)}
                        </td>
                        <td className="px-3 py-2 text-red-400">
                          ${phase.stop_loss.toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Trend Badge */}
              <div className="flex items-center justify-between p-4 bg-dark-800 rounded-lg">
                <span className="text-dark-300">Market Trend Adjustment</span>
                <span className={cn('flex items-center gap-2', getTrendBadgeClass(formData.trend))}>
                  {getTrendIcon(formData.trend)}
                  <span className="capitalize">{formData.trend}</span>
                </span>
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-dark-400">
              <Calculator className="w-12 h-12 mb-4 opacity-50" />
              <p>Enter parameters and generate a hedge plan</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
