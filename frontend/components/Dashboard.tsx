'use client'

import { useState, useEffect } from 'react'
import {
  TrendingUp,
  TrendingDown,
  Minus,
  AlertCircle,
  RefreshCw,
  Plus,
} from 'lucide-react'
import { formatCurrency, formatPercent, getTrendBadgeClass, getPnLColor, cn } from '@/lib/utils'
import DeltaCurveChart from './charts/DeltaCurveChart'
import ILCurveChart from './charts/ILCurveChart'

// Mock data for demonstration
const mockPositions = [
  {
    id: 1,
    pair: 'ETH/USDC',
    protocol: 'Uniswap V3',
    chain: 'Ethereum',
    capital: 50000,
    lower_tick: 2500,
    upper_tick: 3500,
    entry_price: 3000,
    current_price: 3150,
    current_delta: 0.45,
    current_il: -1.25,
    net_delta: 0.12,
    target_hedge: 22500,
    current_hedge: 18000,
    trend: 'bullish',
    status: 'active',
  },
  {
    id: 2,
    pair: 'WBTC/ETH',
    protocol: 'Uniswap V3',
    chain: 'Ethereum',
    capital: 30000,
    lower_tick: 14,
    upper_tick: 18,
    entry_price: 16,
    current_price: 15.5,
    current_delta: 0.65,
    current_il: -0.78,
    net_delta: 0.05,
    target_hedge: 19500,
    current_hedge: 18500,
    trend: 'sideways',
    status: 'active',
  },
]

const summaryStats = {
  totalCapital: 80000,
  totalPnL: 2340,
  totalIL: -1620,
  hedgeEfficiency: 85,
  avgNetDelta: 0.085,
}

export default function Dashboard() {
  const [positions, setPositions] = useState(mockPositions)
  const [isLoading, setIsLoading] = useState(false)
  const [selectedPosition, setSelectedPosition] = useState(mockPositions[0])

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case 'bullish':
        return <TrendingUp className="w-4 h-4 text-green-400" />
      case 'bearish':
        return <TrendingDown className="w-4 h-4 text-red-400" />
      default:
        return <Minus className="w-4 h-4 text-yellow-400" />
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Position Dashboard</h2>
          <p className="text-dark-400">Monitor and manage your LP positions</p>
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-secondary flex items-center gap-2">
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <button className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" />
            New Position
          </button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="stat-card">
          <p className="text-dark-400 text-sm">Total Capital</p>
          <p className="text-2xl font-bold text-white mt-1">
            {formatCurrency(summaryStats.totalCapital)}
          </p>
        </div>
        <div className="stat-card">
          <p className="text-dark-400 text-sm">Total PnL</p>
          <p className={cn('text-2xl font-bold mt-1', getPnLColor(summaryStats.totalPnL))}>
            {formatCurrency(summaryStats.totalPnL)}
          </p>
        </div>
        <div className="stat-card">
          <p className="text-dark-400 text-sm">Impermanent Loss</p>
          <p className={cn('text-2xl font-bold mt-1', getPnLColor(summaryStats.totalIL))}>
            {formatCurrency(summaryStats.totalIL)}
          </p>
        </div>
        <div className="stat-card">
          <p className="text-dark-400 text-sm">Hedge Efficiency</p>
          <p className="text-2xl font-bold text-primary-400 mt-1">
            {summaryStats.hedgeEfficiency}%
          </p>
        </div>
        <div className="stat-card">
          <p className="text-dark-400 text-sm">Avg Net Delta</p>
          <p className="text-2xl font-bold text-white mt-1">
            {summaryStats.avgNetDelta.toFixed(3)}
          </p>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Positions Table */}
        <div className="lg:col-span-2 card">
          <h3 className="text-lg font-semibold text-white mb-4">Active Positions</h3>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-dark-700">
                  <th className="table-header px-4 py-3">Pair</th>
                  <th className="table-header px-4 py-3">Capital</th>
                  <th className="table-header px-4 py-3">Price</th>
                  <th className="table-header px-4 py-3">Delta</th>
                  <th className="table-header px-4 py-3">IL</th>
                  <th className="table-header px-4 py-3">Trend</th>
                  <th className="table-header px-4 py-3">Hedge</th>
                </tr>
              </thead>
              <tbody>
                {positions.map((pos) => (
                  <tr
                    key={pos.id}
                    className={cn(
                      'table-row cursor-pointer',
                      selectedPosition?.id === pos.id && 'bg-dark-800/70'
                    )}
                    onClick={() => setSelectedPosition(pos)}
                  >
                    <td className="px-4 py-3">
                      <div>
                        <p className="font-medium text-white">{pos.pair}</p>
                        <p className="text-xs text-dark-400">{pos.protocol}</p>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-white">
                      {formatCurrency(pos.capital)}
                    </td>
                    <td className="px-4 py-3">
                      <div>
                        <p className="text-white">${pos.current_price.toLocaleString()}</p>
                        <p className={cn('text-xs', getPnLColor(pos.current_price - pos.entry_price))}>
                          {formatPercent((pos.current_price / pos.entry_price - 1) * 100)}
                        </p>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div>
                        <p className="text-white">{pos.current_delta.toFixed(2)}</p>
                        <p className="text-xs text-dark-400">
                          Net: {pos.net_delta.toFixed(3)}
                        </p>
                      </div>
                    </td>
                    <td className={cn('px-4 py-3', getPnLColor(pos.current_il))}>
                      {formatPercent(pos.current_il)}
                    </td>
                    <td className="px-4 py-3">
                      <span className={getTrendBadgeClass(pos.trend)}>
                        {getTrendIcon(pos.trend)}
                        <span className="ml-1 capitalize">{pos.trend}</span>
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="flex-1 bg-dark-700 rounded-full h-2 w-16">
                          <div
                            className="bg-primary-500 h-2 rounded-full"
                            style={{
                              width: `${Math.min(100, (pos.current_hedge / pos.target_hedge) * 100)}%`,
                            }}
                          />
                        </div>
                        <span className="text-xs text-dark-400">
                          {Math.round((pos.current_hedge / pos.target_hedge) * 100)}%
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Position Details */}
        <div className="space-y-6">
          {selectedPosition && (
            <>
              {/* Delta Curve */}
              <div className="card">
                <h3 className="text-lg font-semibold text-white mb-4">
                  Delta Curve - {selectedPosition.pair}
                </h3>
                <DeltaCurveChart
                  lowerTick={selectedPosition.lower_tick}
                  upperTick={selectedPosition.upper_tick}
                  currentPrice={selectedPosition.current_price}
                />
              </div>

              {/* Alerts */}
              <div className="card">
                <h3 className="text-lg font-semibold text-white mb-4">Active Alerts</h3>
                <div className="space-y-3">
                  <div className="flex items-start gap-3 p-3 bg-yellow-900/20 border border-yellow-700/50 rounded-lg">
                    <AlertCircle className="w-5 h-5 text-yellow-400 mt-0.5" />
                    <div>
                      <p className="text-sm font-medium text-yellow-400">Rebalance Signal</p>
                      <p className="text-xs text-dark-300 mt-1">
                        Net delta exceeded threshold. Consider adding short hedge.
                      </p>
                    </div>
                  </div>
                  <div className="flex items-start gap-3 p-3 bg-dark-800 border border-dark-700 rounded-lg">
                    <AlertCircle className="w-5 h-5 text-dark-400 mt-0.5" />
                    <div>
                      <p className="text-sm font-medium text-dark-300">Phase 3 Trigger</p>
                      <p className="text-xs text-dark-400 mt-1">
                        Price approaching $2,750 entry point.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {/* IL Curve Chart */}
      {selectedPosition && (
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-4">
            Impermanent Loss Curve - Entry @ ${selectedPosition.entry_price.toLocaleString()}
          </h3>
          <ILCurveChart
            entryPrice={selectedPosition.entry_price}
            currentPrice={selectedPosition.current_price}
          />
        </div>
      )}
    </div>
  )
}
