# Architecture

## Backend

The backend is a Python FastAPI service in `api_python/main.py` implementing three in-process agents:

1. Investigation Agent — loads CSV evidence and calculates exact exposure components.
2. Governance Agent — applies code-defect precedence and the $5,000 threshold.
3. Resolution Agent — generates a deterministic template summary and human-review package.

Live agent progress is streamed to the React frontend through Server-Sent Events.

## Existing upstream flow

Manual/Zendesk → FIT → SAP S/4HANA

SAP creates the dispute and dunning/payment locks. LedgerGuard does not replace this flow.

## New downstream flow

CSV dispute queue → Investigation Agent → Governance Agent → Resolution Agent → Zenith-style React UI

## Governance precedence

1. Code defect identified → Engineering
2. No code defect and calculated exposure >= $5,000 → Engineering
3. No code defect and calculated exposure < $5,000 → Finance

## Evidence fallback

The backend reads CSV fixtures first and also exposes `data/cached_arc_jira.json` as a cached KG/Jira snapshot fallback. It does not connect to live services in the MVP.

## Summary type

The UI labels explanations as `deterministic-template`. An LLM integration is not enabled; no ungrounded generated arithmetic is used.

## MVP limitations

- Python FastAPI and CSV evidence fixtures
- Append-only local CSV decision log
- Reviewer ID and role validation
- Simulated approvals only
- No live external writes
- No production RBAC or immutable audit database
