# HedgeFlow Agent

**DeFi LP Hedge Cloud Agent** - Automate hedging strategies for concentrated LP pools using perpetual futures.

## Overview

HedgeFlow is a cloud-native AI agent designed for DeFi liquidity providers (LPs) to automate hedging strategies in concentrated LP pools (e.g., Uniswap V3 ETH/USDC) using perpetual futures (perps). It operationalizes delta-neutral hedging to mitigate impermanent loss (IL) while maximizing fee yields.

## Features

- **Position Tracker Dashboard**: Real-time tracking of LP positions with delta/IL calculations
- **Pool Research & Entry Planner**: Scan pools, simulate scenarios, plan phased entries
- **Automated Analysis Engine**: Convex delta matching, trend adaptation, Monte Carlo simulations
- **Alert System**: Push notifications for rebalance triggers and market conditions

## Tech Stack

### Backend
- Python 3.12 with FastAPI
- Pandas/NumPy for calculations
- Matplotlib for visualizations
- SQLAlchemy + PostgreSQL/SQLite

### Frontend
- Next.js 14 (App Router)
- Tailwind CSS (dark mode)
- Recharts for data visualization

## Project Structure

```
hedgeflow/
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Core business logic
│   │   ├── models/         # Database models
│   │   ├── services/       # External services
│   │   └── utils/          # Utilities
│   ├── tests/
│   └── requirements.txt
├── frontend/               # Next.js frontend
│   ├── app/               # App router pages
│   ├── components/        # React components
│   ├── lib/              # Utilities and API client
│   └── package.json
└── docker-compose.yml
```

## Quick Start

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Key Concepts

### Delta-Neutral Hedging
The core strategy uses convex delta matching where:
- `delta = 0.3 + 0.7 * (1 - relative_position)`
- Top of range: delta ≈ 0.3
- Bottom of range: delta ≈ 1.0

### Impermanent Loss Formula
```
IL = 2 * sqrt(price_ratio) - price_ratio - 1
```

### 4-Phase Entry Strategy
1. **Phase 1 (25%)**: Entry at range top
2. **Phase 2 (25%)**: First rebalance trigger
3. **Phase 3 (25%)**: Mid-range entry
4. **Phase 4 (25%)**: Final position near bottom

## License

MIT License - See LICENSE for details
