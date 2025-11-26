'use client'

import { useState } from 'react'
import Navbar from '@/components/Navbar'
import Dashboard from '@/components/Dashboard'
import ResearchPlanner from '@/components/ResearchPlanner'
import SimulationPanel from '@/components/SimulationPanel'
import PoolScanner from '@/components/PoolScanner'

type Tab = 'dashboard' | 'research' | 'simulation' | 'pools'

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>('dashboard')

  return (
    <main className="min-h-screen bg-dark-950">
      <Navbar activeTab={activeTab} onTabChange={setActiveTab} />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'dashboard' && <Dashboard />}
        {activeTab === 'research' && <ResearchPlanner />}
        {activeTab === 'simulation' && <SimulationPanel />}
        {activeTab === 'pools' && <PoolScanner />}
      </div>
    </main>
  )
}
