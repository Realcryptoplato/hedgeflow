'use client'

import { useState } from 'react'
import { Search, ExternalLink, AlertCircle, Shield, TrendingUp } from 'lucide-react'
import { formatCompact, cn, getRiskColor } from '@/lib/utils'

interface Pool {
  pool_id: string
  symbol: string
  project: string
  chain: string
  tvl_usd: number
  apy_base: number | null
  apy_reward: number | null
  apy_total: number | null
  il_risk: string | null
}

// Mock data for demonstration
const mockPools: Pool[] = [
  { pool_id: '1', symbol: 'ETH-USDC', project: 'uniswap-v3', chain: 'Ethereum', tvl_usd: 450000000, apy_base: 12.5, apy_reward: 0, apy_total: 12.5, il_risk: 'moderate' },
  { pool_id: '2', symbol: 'WBTC-ETH', project: 'uniswap-v3', chain: 'Ethereum', tvl_usd: 180000000, apy_base: 8.2, apy_reward: 0, apy_total: 8.2, il_risk: 'high' },
  { pool_id: '3', symbol: 'USDC-USDT', project: 'curve-dex', chain: 'Ethereum', tvl_usd: 890000000, apy_base: 3.5, apy_reward: 2.1, apy_total: 5.6, il_risk: 'low' },
  { pool_id: '4', symbol: 'ETH-USDC', project: 'uniswap-v3', chain: 'Arbitrum', tvl_usd: 120000000, apy_base: 18.3, apy_reward: 5.2, apy_total: 23.5, il_risk: 'moderate' },
  { pool_id: '5', symbol: 'ARB-ETH', project: 'camelot-v3', chain: 'Arbitrum', tvl_usd: 45000000, apy_base: 35.2, apy_reward: 12.8, apy_total: 48.0, il_risk: 'high' },
  { pool_id: '6', symbol: 'OP-ETH', project: 'velodrome-v2', chain: 'Optimism', tvl_usd: 32000000, apy_base: 28.5, apy_reward: 18.3, apy_total: 46.8, il_risk: 'high' },
]

export default function PoolScanner() {
  const [searchQuery, setSearchQuery] = useState('')
  const [pools, setPools] = useState<Pool[]>(mockPools)
  const [selectedChain, setSelectedChain] = useState<string>('')
  const [minTvl, setMinTvl] = useState<number>(1000000)
  const [isLoading, setIsLoading] = useState(false)
  const [selectedPool, setSelectedPool] = useState<Pool | null>(null)
  const [riskAnalysis, setRiskAnalysis] = useState<any>(null)

  const handleSearch = async () => {
    setIsLoading(true)
    await new Promise((resolve) => setTimeout(resolve, 500))

    let filtered = mockPools

    if (searchQuery) {
      filtered = filtered.filter(
        (p) =>
          p.symbol.toLowerCase().includes(searchQuery.toLowerCase()) ||
          p.project.toLowerCase().includes(searchQuery.toLowerCase())
      )
    }

    if (selectedChain) {
      filtered = filtered.filter(
        (p) => p.chain.toLowerCase() === selectedChain.toLowerCase()
      )
    }

    filtered = filtered.filter((p) => p.tvl_usd >= minTvl)

    setPools(filtered)
    setIsLoading(false)
  }

  const analyzeRisk = async (pool: Pool) => {
    setSelectedPool(pool)
    setIsLoading(true)

    await new Promise((resolve) => setTimeout(resolve, 600))

    // Mock risk analysis
    const riskScore = pool.il_risk === 'low' ? 2 : pool.il_risk === 'moderate' ? 5 : 7
    setRiskAnalysis({
      risk_level: pool.il_risk || 'unknown',
      risk_score: riskScore,
      risk_factors: [
        pool.tvl_usd < 50000000 ? 'Moderate TVL (<$50M)' : 'Strong TVL',
        (pool.apy_total || 0) > 30 ? 'High APY (>30%) - check sustainability' : 'Reasonable APY',
        pool.symbol.includes('ETH') ? 'Contains volatile asset' : 'Stable pair',
      ].filter(Boolean),
      recommendation:
        pool.il_risk === 'low'
          ? 'Suitable for most LP strategies. Standard hedging recommended.'
          : pool.il_risk === 'moderate'
          ? 'Exercise caution. Consider conservative hedge ratios (100-120%).'
          : 'High risk pool. Recommend over-hedging (120%+) or avoiding.',
    })

    setIsLoading(false)
  }

  const getILRiskBadge = (risk: string | null) => {
    switch (risk?.toLowerCase()) {
      case 'low':
        return 'badge-green'
      case 'moderate':
        return 'badge-yellow'
      case 'high':
        return 'badge-red'
      default:
        return 'badge-blue'
    }
  }

  const getProtocolName = (project: string) => {
    const names: Record<string, string> = {
      'uniswap-v3': 'Uniswap V3',
      'curve-dex': 'Curve',
      'camelot-v3': 'Camelot V3',
      'velodrome-v2': 'Velodrome V2',
    }
    return names[project] || project
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white">Pool Scanner</h2>
        <p className="text-dark-400">Discover and analyze LP pools across DeFi protocols</p>
      </div>

      {/* Search & Filters */}
      <div className="card">
        <div className="flex flex-col md:flex-row gap-4">
          <div className="flex-1">
            <label className="label">Search Pools</label>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" />
              <input
                type="text"
                placeholder="ETH/USDC, Uniswap..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="input w-full pl-10"
              />
            </div>
          </div>

          <div className="w-full md:w-48">
            <label className="label">Chain</label>
            <select
              value={selectedChain}
              onChange={(e) => setSelectedChain(e.target.value)}
              className="input w-full"
            >
              <option value="">All Chains</option>
              <option value="ethereum">Ethereum</option>
              <option value="arbitrum">Arbitrum</option>
              <option value="optimism">Optimism</option>
              <option value="base">Base</option>
            </select>
          </div>

          <div className="w-full md:w-48">
            <label className="label">Min TVL</label>
            <select
              value={minTvl}
              onChange={(e) => setMinTvl(parseInt(e.target.value))}
              className="input w-full"
            >
              <option value={100000}>$100K+</option>
              <option value={500000}>$500K+</option>
              <option value={1000000}>$1M+</option>
              <option value={10000000}>$10M+</option>
              <option value={50000000}>$50M+</option>
            </select>
          </div>

          <div className="flex items-end">
            <button onClick={handleSearch} className="btn-primary w-full md:w-auto">
              Search
            </button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Pool List */}
        <div className="lg:col-span-2 card">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-primary-400" />
            Top Pools
          </h3>

          {isLoading ? (
            <div className="flex items-center justify-center h-48">
              <div className="w-8 h-8 border-2 border-primary-500/30 border-t-primary-500 rounded-full animate-spin" />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-dark-700">
                    <th className="table-header px-4 py-3">Pool</th>
                    <th className="table-header px-4 py-3">Protocol</th>
                    <th className="table-header px-4 py-3">TVL</th>
                    <th className="table-header px-4 py-3">APY</th>
                    <th className="table-header px-4 py-3">IL Risk</th>
                    <th className="table-header px-4 py-3"></th>
                  </tr>
                </thead>
                <tbody>
                  {pools.map((pool) => (
                    <tr
                      key={pool.pool_id}
                      className={cn(
                        'table-row cursor-pointer',
                        selectedPool?.pool_id === pool.pool_id && 'bg-dark-800/70'
                      )}
                      onClick={() => analyzeRisk(pool)}
                    >
                      <td className="px-4 py-3">
                        <div>
                          <p className="font-medium text-white">{pool.symbol}</p>
                          <p className="text-xs text-dark-400">{pool.chain}</p>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-dark-300">
                        {getProtocolName(pool.project)}
                      </td>
                      <td className="px-4 py-3 text-white font-mono">
                        {formatCompact(pool.tvl_usd)}
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-primary-400 font-medium">
                          {pool.apy_total?.toFixed(1)}%
                        </span>
                        {pool.apy_reward && pool.apy_reward > 0 && (
                          <span className="text-xs text-dark-400 ml-1">
                            (+{pool.apy_reward.toFixed(1)}%)
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <span className={getILRiskBadge(pool.il_risk)}>
                          {pool.il_risk || 'Unknown'}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <ExternalLink className="w-4 h-4 text-dark-400 hover:text-white cursor-pointer" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {pools.length === 0 && (
                <div className="text-center py-8 text-dark-400">
                  No pools found matching your criteria
                </div>
              )}
            </div>
          )}
        </div>

        {/* Risk Analysis */}
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <Shield className="w-5 h-5 text-primary-400" />
            Risk Analysis
          </h3>

          {selectedPool && riskAnalysis ? (
            <div className="space-y-6">
              {/* Pool Info */}
              <div className="p-4 bg-dark-800 rounded-lg">
                <p className="text-lg font-bold text-white">{selectedPool.symbol}</p>
                <p className="text-sm text-dark-400">
                  {getProtocolName(selectedPool.project)} on {selectedPool.chain}
                </p>
              </div>

              {/* Risk Score */}
              <div className="text-center">
                <p className="text-dark-400 text-sm mb-2">Risk Score</p>
                <div className="relative w-24 h-24 mx-auto">
                  <svg className="w-full h-full transform -rotate-90">
                    <circle
                      cx="48"
                      cy="48"
                      r="40"
                      stroke="#334155"
                      strokeWidth="8"
                      fill="none"
                    />
                    <circle
                      cx="48"
                      cy="48"
                      r="40"
                      stroke={
                        riskAnalysis.risk_score <= 3
                          ? '#22c55e'
                          : riskAnalysis.risk_score <= 5
                          ? '#eab308'
                          : '#ef4444'
                      }
                      strokeWidth="8"
                      fill="none"
                      strokeDasharray={`${(riskAnalysis.risk_score / 10) * 251} 251`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <span
                      className={cn(
                        'text-2xl font-bold',
                        getRiskColor(riskAnalysis.risk_level)
                      )}
                    >
                      {riskAnalysis.risk_score}/10
                    </span>
                  </div>
                </div>
                <p
                  className={cn(
                    'mt-2 font-medium capitalize',
                    getRiskColor(riskAnalysis.risk_level)
                  )}
                >
                  {riskAnalysis.risk_level} Risk
                </p>
              </div>

              {/* Risk Factors */}
              <div>
                <p className="text-sm font-medium text-dark-300 mb-3">Risk Factors</p>
                <div className="space-y-2">
                  {riskAnalysis.risk_factors.map((factor: string, i: number) => (
                    <div
                      key={i}
                      className="flex items-start gap-2 text-sm text-dark-300"
                    >
                      <AlertCircle className="w-4 h-4 text-dark-400 mt-0.5 flex-shrink-0" />
                      {factor}
                    </div>
                  ))}
                </div>
              </div>

              {/* Recommendation */}
              <div className="p-4 bg-primary-900/20 border border-primary-700/50 rounded-lg">
                <p className="text-sm font-medium text-primary-400 mb-2">Recommendation</p>
                <p className="text-sm text-dark-300">{riskAnalysis.recommendation}</p>
              </div>

              <button className="btn-primary w-full">
                Create Position Plan
              </button>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-dark-400">
              <Shield className="w-12 h-12 mb-4 opacity-50" />
              <p>Select a pool to analyze</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
