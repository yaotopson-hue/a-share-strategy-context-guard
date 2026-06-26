# A-Share Strategy Context Guard

Public, sanitized framework for an A-share trading assistant. It focuses on strategy process, context discipline, and pre-trade gates. It does not include real account data, real trade logs, chat archives, or personalized holdings.

This project is for research and journaling. It is not investment advice.

## What It Contains

- Composite stock-selection gates:
  `market environment -> US/news transmission -> sector heat -> capital structure -> individual entry -> position discipline`
- Hot-money radar workflow:
  sector rank, front-row limit-ups, failed limit-up risk, capacity anchors, local themes, and candidate trigger/invalidation.
- Context Guard scripts:
  preflight, healthcheck, schema validation, pending rule promotion, and bootstrap context generation.
- Public example context files and sample decision/trade CSVs.

## What It Excludes

- Real account snapshots
- Real holdings
- Real trade logs
- Daily chat archives
- Private reports and dashboards
- Personal memory files

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r context/requirements-context.txt
python scripts/context_guard.py healthcheck
python scripts/context_guard.py preflight --question "今天有没有打野机会"
```

## Core Files

- `scripts/context_guard.py`: intent detection, preflight checklist, healthcheck.
- `scripts/context_models.py`: Pydantic schemas for context files.
- `context/active_protocols.json`: public default protocol config.
- `context/current_state.json`: sanitized example current state.
- `docs/strategy/`: strategy process documentation.

## Privacy Model

Use an allowlist when exporting. Never publish real files from:

- `memory/`
- `reports/`
- `handoffs/`
- `context/current_state.json` if it contains real holdings
- `data/memory_events.jsonl`
- `data/my_*.csv`
- `trading_memory.md`

The default files in this repository are public examples only.

