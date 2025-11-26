'use client'

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts'
import { useMemo } from 'react'

interface DeltaCurveChartProps {
  lowerTick: number
  upperTick: number
  currentPrice: number
}

export default function DeltaCurveChart({
  lowerTick,
  upperTick,
  currentPrice,
}: DeltaCurveChartProps) {
  const data = useMemo(() => {
    const points = 50
    const range = upperTick - lowerTick
    const result = []

    for (let i = 0; i <= points; i++) {
      const price = lowerTick + (range * i) / points
      const relPos = (price - lowerTick) / range
      const delta = 0.3 + 0.7 * (1 - relPos)

      result.push({
        price: Math.round(price),
        delta: parseFloat(delta.toFixed(4)),
      })
    }

    return result
  }, [lowerTick, upperTick])

  const currentDelta = useMemo(() => {
    const relPos = Math.max(0, Math.min(1, (currentPrice - lowerTick) / (upperTick - lowerTick)))
    return 0.3 + 0.7 * (1 - relPos)
  }, [currentPrice, lowerTick, upperTick])

  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 10 }}>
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
            domain={[0.2, 1.1]}
            tickFormatter={(v) => v.toFixed(1)}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#1e293b',
              border: '1px solid #334155',
              borderRadius: '8px',
              fontSize: '12px',
            }}
            formatter={(value: number) => [value.toFixed(4), 'Delta']}
            labelFormatter={(label) => `Price: $${label.toLocaleString()}`}
          />
          <ReferenceLine
            x={currentPrice}
            stroke="#22c55e"
            strokeDasharray="5 5"
            label={{
              value: `Current: ${currentDelta.toFixed(2)}`,
              position: 'top',
              fill: '#22c55e',
              fontSize: 11,
            }}
          />
          <Line
            type="monotone"
            dataKey="delta"
            stroke="#a855f7"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#a855f7' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
