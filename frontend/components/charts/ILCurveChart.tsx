'use client'

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts'
import { useMemo } from 'react'

interface ILCurveChartProps {
  entryPrice: number
  currentPrice: number
}

export default function ILCurveChart({ entryPrice, currentPrice }: ILCurveChartProps) {
  const data = useMemo(() => {
    const points = 100
    const minPrice = entryPrice * 0.5
    const maxPrice = entryPrice * 1.5
    const range = maxPrice - minPrice
    const result = []

    for (let i = 0; i <= points; i++) {
      const price = minPrice + (range * i) / points
      const ratio = price / entryPrice
      // IL formula: 2 * sqrt(ratio) - ratio - 1
      const il = (2 * Math.sqrt(ratio) - ratio - 1) * 100

      result.push({
        price: Math.round(price),
        il: parseFloat(il.toFixed(4)),
      })
    }

    return result
  }, [entryPrice])

  const currentIL = useMemo(() => {
    const ratio = currentPrice / entryPrice
    return (2 * Math.sqrt(ratio) - ratio - 1) * 100
  }, [currentPrice, entryPrice])

  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 10 }}>
          <defs>
            <linearGradient id="ilGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis
            dataKey="price"
            stroke="#64748b"
            fontSize={11}
            tickFormatter={(v) => `$${v.toLocaleString()}`}
          />
          <YAxis
            stroke="#64748b"
            fontSize={11}
            tickFormatter={(v) => `${v.toFixed(1)}%`}
            domain={[-30, 5]}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '8px',
              fontSize: '12px',
            }}
            formatter={(value: number) => [`${value.toFixed(2)}%`, 'IL']}
            labelFormatter={(label) => `Price: $${label.toLocaleString()}`}
          />
          <ReferenceLine y={0} stroke="#64748b" strokeDasharray="3 3" />
          <ReferenceLine
            x={entryPrice}
            stroke="#64748b"
            strokeDasharray="5 5"
            label={{
              value: 'Entry',
              position: 'top',
              fill: '#64748b',
              fontSize: 11,
            }}
          />
          <ReferenceLine
            x={currentPrice}
            stroke="#22c55e"
            strokeDasharray="5 5"
            label={{
              value: `Current: ${currentIL.toFixed(2)}%`,
              position: 'insideTopRight',
              fill: '#22c55e',
              fontSize: 11,
            }}
          />
          <Area
            type="monotone"
            dataKey="il"
            stroke="#ef4444"
            strokeWidth={2}
            fill="url(#ilGradient)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
