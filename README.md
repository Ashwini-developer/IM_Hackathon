# ARC LedgerGuard MVP

A local prototype for downstream invoice dispute triage. It contains a React/MUI dashboard and a Python FastAPI backend implementing Investigation → Governance → Resolution.

## Agent backend

The Python backend is in `api_python/main.py` and exposes three visible agent stages over Server-Sent Events:

1. Investigation Agent correlates invoice, pricing, rebate, tax, vendor-deal and code-change evidence.
2. Governance Agent calculates exact component exposure and applies routing precedence.
3. Resolution Agent produces a deterministic-template summary and human-review package.

## Routing precedence

1. Code defect identified → Engineering
2. No defect and exposure >= $5,000 USD → Engineering
3. No defect and exposure < $5,000 USD → Finance

This final precedence is documented and consistent with the attached solution design.

## Start

Node.js 20+ and Python 3.11+ are required.

```bash
python -m pip install -r api_python/requirements.txt
npm install
npm run dev
```

Windows users may also double-click `run-ledgerguard.cmd`.

- Web: http://localhost:5173
- API: http://localhost:3001
- API health: http://localhost:3001/api/health

## Data

`data/` contains ten anonymized invoice fixture records plus `cached_arc_jira.json`, a fallback snapshot for unavailable live KG/Jira evidence. `audit_decisions.csv` receives appended demo decisions and requires reviewer ID/role validation.

CSV storage is not suitable for immutable production audit records. The demo remains simulated-only; no SAP, ERP, credit memo or lock action is executed.

## Tests

```bash
npm run test
npm run build
```
