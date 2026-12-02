import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
AUDIT = DATA / "audit_decisions.csv"

app = FastAPI(title="ARC LedgerGuard Python Agent API", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def read_csv(name: str) -> list[dict[str, str]]:
    with (DATA / name).open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def get_one(name: str, invoice_id: str) -> dict[str, str]:
    return next((row for row in read_csv(name) if row.get("invoice_id") == invoice_id), {})


def calculate_exposure(invoice_id: str, dispute: dict[str, str]) -> dict[str, Any]:
    invoice = get_one("invoices.csv", invoice_id)
    pricing = get_one("pricing.csv", invoice_id)
    rebate = get_one("rebates.csv", invoice_id)
    billing = get_one("billing_rules.csv", invoice_id)

    amount = float(invoice.get("invoiced_amount", 0) or 0)
    contracted_discount = float(pricing.get("contracted_discount", 0) or 0)
    billed_discount = float(pricing.get("billed_discount", 0) or 0)
    discount_variance = amount * (contracted_discount - billed_discount) / 100

    rebate_variance = 0.0
    if rebate.get("status") == "MISSING":
        rebate_variance = amount * float(rebate.get("rebate_expected", 0) or 0) / 100

    tax_variance = 0.0
    if billing.get("rule_name") == "Tax":
        tax_variance = abs(amount * 0.020)

    exact_exposure = round(max(0.0, discount_variance + rebate_variance + tax_variance), 2)
    return {
        "exactExposureUsd": exact_exposure,
        "components": {
            "discountVarianceUsd": round(discount_variance, 2),
            "rebateVarianceUsd": round(rebate_variance, 2),
            "taxVarianceUsd": round(tax_variance, 2),
        },
    }


def route_dispute(exposure: float, code_defect: bool) -> tuple[str, str]:
    # Final precedence: code defect first; $5,000+ Engineering; below $5,000 Finance.
    if code_defect:
        return "ENGINEERING", "Code defect identified; Engineering owns the review."
    if exposure >= 5000:
        return "ENGINEERING", "Exposure is $5,000 or more; Engineering investigation is required."
    return "FINANCE", "Exposure is below $5,000; Finance may review the adjustment."


def confidence(evidence: dict[str, Any]) -> int:
    score = 58
    if evidence["billingRule"].get("result") == "VARIANCE": score += 15
    if evidence["change"].get("code_defect") == "true": score += 12
    if evidence["jira"].get("issue_key") or evidence["cachedEvidence"].get("fallbackUsed"):
        score += 7
    return min(score, 95)


def generated_summary(root_cause: str, route: str, service: str, exposure: float) -> str:
    return (
        f"Deterministic generated summary: {root_cause} is identified with ${exposure:,.2f} of calculated exposure. "
        f"The proposed route is {route.title()}, with {service} identified as the impacted service. "
        "Human review remains mandatory."
    )


def load_cached_evidence(invoice_id: str) -> dict[str, str]:
    fallback = DATA / "cached_arc_jira.json"
    if not fallback.exists():
        return {"fallbackUsed": "false", "source": "live-fixture-placeholder"}
    snapshots = json.loads(fallback.read_text(encoding="utf-8"))
    snapshot = snapshots.get(invoice_id, {})
    return {"fallbackUsed": "true" if snapshot else "false", "snapshot": snapshot}


def investigate(invoice_id: str) -> dict[str, Any]:
    dispute = get_one("disputes.csv", invoice_id)
    if not dispute:
        raise HTTPException(status_code=404, detail="Invoice dispute not found")

    evidence = {
        "dispute": dispute,
        "invoice": get_one("invoices.csv", invoice_id),
        "pricing": get_one("pricing.csv", invoice_id),
        "rebate": get_one("rebates.csv", invoice_id),
        "vendorDeal": get_one("vendor_deals.csv", invoice_id),
        "billingRule": get_one("billing_rules.csv", invoice_id),
        "change": get_one("microservice_changes.csv", invoice_id),
        "jira": get_one("jira_evidence.csv", invoice_id),
        "cachedEvidence": load_cached_evidence(invoice_id),
    }

    exposure = calculate_exposure(invoice_id, dispute)
    defect = evidence["change"].get("code_defect") == "true"
    route, rationale = route_dispute(exposure["exactExposureUsd"], defect)

    reason = dispute.get("reason_code", "")
    root_cause = {"PRICING":"Pricing Drift", "TAX":"Tax Issue", "REBATE":"Rebate Issue", "VENDOR_DEAL":"Vendor Deal"}.get(reason, "Unclassified")
    service = evidence["change"].get("service") or "Unknown"

    return {
        "invoiceId": invoice_id,
        "stage": "RESOLUTION",
        "rootCause": root_cause,
        "impactedService": service,
        "relatedChange": evidence["change"].get("commit_id") or "No change identified",
        "confidence": confidence(evidence),
        "route": route,
        "exposureUsd": exposure["exactExposureUsd"],
        "exposureComponents": exposure["components"],
        "proposedAction": "Engineering investigation and L3 escalation" if route == "ENGINEERING" else "Finance adjustment review",
        "rationale": rationale,
        "generatedSummary": generated_summary(root_cause, route, service, exposure["exactExposureUsd"]),
        "summaryType": "deterministic-template",
        "evidence": evidence,
        "auditTrail": ["Investigation completed", "Governance rules applied", "Resolution package prepared; no external writes performed"],
    }


@app.get("/api/health")
def health():
    return {"status":"ok", "mode":"simulated", "agents":"python"}


@app.get("/api/disputes")
def disputes():
    return read_csv("disputes.csv")


@app.post("/api/disputes/{invoice_id}/investigate")
async def investigate_endpoint(invoice_id: str):
    return investigate(invoice_id)


@app.get("/api/disputes/{invoice_id}/stream")
async def stream(invoice_id: str):
    async def events():
        yield "event: agent\ndata: " + json.dumps({"agent":"Investigation Agent","stage":"started","message":"Loading invoice and reconciliation evidence...","progress":10}) + "\n\n"
        import asyncio
        await asyncio.sleep(0.5)
        try:
            package = investigate(invoice_id)
        except HTTPException as exc:
            yield "event: error\ndata: " + json.dumps({"message":exc.detail}) + "\n\n"
            return
        yield "event: agent\ndata: " + json.dumps({"agent":"Investigation Agent","stage":"completed","message":"Evidence correlated and dollar exposure calculated","progress":35}) + "\n\n"
        await asyncio.sleep(0.5)
        yield "event: agent\ndata: " + json.dumps({"agent":"Governance Agent","stage":"started","message":"Applying code-defect and exposure precedence rules...","progress":55}) + "\n\n"
        await asyncio.sleep(0.5)
        yield "event: agent\ndata: " + json.dumps({"agent":"Governance Agent","stage":"completed","message":"Governance route: " + package["route"],"progress":75}) + "\n\n"
        await asyncio.sleep(0.5)
        yield "event: agent\ndata: " + json.dumps({"agent":"Resolution Agent","stage":"started","message":"Preparing the human-review resolution package...","progress":90}) + "\n\n"
        await asyncio.sleep(0.5)
        yield "event: agent\ndata: " + json.dumps({"agent":"Resolution Agent","stage":"completed","message":"Resolution package ready for human approval","progress":100}) + "\n\n"
        yield "event: complete\ndata: " + json.dumps(package) + "\n\n"
    return StreamingResponse(events(), media_type="text/event-stream")


@app.get("/api/disputes/{invoice_id}")
def get_invoice(invoice_id: str):
    return investigate(invoice_id)


class Decision(BaseModel):
    action: Literal["APPROVE", "REQUEST_REVIEW", "REJECT"]
    role: Literal["FINANCE", "CONTROLLER", "ENGINEERING"]
    reviewerId: str = Field(min_length=2)
    note: str = ""
    packageVersion: int = 1


@app.post("/api/disputes/{invoice_id}/decisions", status_code=201)
def record_decision(invoice_id: str, decision: Decision):
    stamp = datetime.now(timezone.utc).isoformat()
    decision_id = f"AUD-{invoice_id[-5:]}-{int(datetime.now().timestamp()*1000)}"
    fields = [decision_id, invoice_id, decision.action, decision.role, str(decision.packageVersion), decision.note.replace('"','""'), decision.reviewerId, stamp]
    needs_header = not AUDIT.exists() or AUDIT.stat().st_size == 0
    with AUDIT.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if needs_header:
            writer.writerow(["decision_id","invoice_id","action","role","package_version","note","reviewer_id","created_at"])
        writer.writerow(fields)
    return {"decisionId":decision_id,"invoiceId":invoice_id,"action":decision.action,"role":decision.role,"reviewerId":decision.reviewerId,"createdAt":stamp,"externalWrites":False}


@app.get("/api/disputes/{invoice_id}/audit")
def audit(invoice_id: str):
    rows = [row for row in read_csv("audit_decisions.csv") if row.get("invoice_id") == invoice_id] if AUDIT.exists() else []
    return rows
