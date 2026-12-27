import csv
import io
import json
import os
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.core.models import BatchSignalInput, DashboardMetrics, HealthResponse, Route, SignalInput, VILScoreObject
from app.core.routing import DEFAULT_HALT_FLAGS, DEFAULT_THRESHOLDS
from app.core.scoring import DEFAULT_WEIGHTS
from app.service import evaluate_signal
from app.store import audit_store

router = APIRouter()
EXAMPLE_FILES = {
    "lead_intake": "lead_intake_signal.json",
    "content_opportunity": "content_opportunity_signal.json",
    "low_context": "low_context_signal.json",
}


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()


@router.get("/config")
def config() -> dict:
    return {
        "weights": DEFAULT_WEIGHTS,
        "thresholds": DEFAULT_THRESHOLDS,
        "halt_flags": sorted(DEFAULT_HALT_FLAGS),
        "policy_file": os.getenv("VIL_POLICY_FILE", "configs/policy.yaml"),
        "routes": [route.value for route in Route],
        "decision_rule": "vil_score = min(weighted_signal_score, verifiability_score)",
    }


@router.get("/examples")
def examples() -> list[dict]:
    from pathlib import Path

    examples_dir = Path(__file__).resolve().parents[2] / "examples"
    return [
        {
            "id": example_id,
            "title": example_id.replace("_", " ").title(),
            "signal": json.loads((examples_dir / filename).read_text(encoding="utf-8")),
        }
        for example_id, filename in EXAMPLE_FILES.items()
    ]


@router.post("/score", response_model=VILScoreObject)
def score_signal(signal: SignalInput) -> VILScoreObject:
    result = evaluate_signal(signal)
    audit_store.append(result)
    return result


@router.post("/route", response_model=VILScoreObject)
def route_signal_endpoint(signal: SignalInput) -> VILScoreObject:
    result = evaluate_signal(signal)
    audit_store.append(result)
    return result


@router.post("/batch-score", response_model=List[VILScoreObject])
def batch_score(batch: BatchSignalInput) -> List[VILScoreObject]:
    results = [evaluate_signal(signal) for signal in batch.signals]
    for result in results:
        audit_store.append(result)
    return results


@router.get("/audits", response_model=List[VILScoreObject])
def list_audits(
    limit: int = Query(default=50, ge=1, le=500),
    route: Optional[Route] = None,
    date_from: Optional[date] = Query(default=None, alias="from"),
    date_to: Optional[date] = Query(default=None, alias="to"),
    search: Optional[str] = Query(default=None, min_length=1, max_length=100),
) -> List[VILScoreObject]:
    return audit_store.list(
        limit=limit, route=route, date_from=date_from, date_to=date_to, search=search
    )


@router.get("/audits/export")
def export_audits(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    limit: int = Query(default=500, ge=1, le=10000),
    route: Optional[Route] = None,
    date_from: Optional[date] = Query(default=None, alias="from"),
    date_to: Optional[date] = Query(default=None, alias="to"),
    search: Optional[str] = Query(default=None, min_length=1, max_length=100),
) -> Response:
    entries = audit_store.list(
        limit=limit, route=route, date_from=date_from, date_to=date_to, search=search
    )
    if format == "json":
        export_entries = []
        for entry in entries:
            record = entry.model_dump(mode="json")
            record.pop("content_preview", None)
            export_entries.append(record)
        return Response(
            content=json.dumps(export_entries, sort_keys=True),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="vil-audits.json"'},
        )

    output = io.StringIO(newline="")
    fields = [
        "audit_id", "created_at", "signal_id", "source", "signal_type",
        "weighted_signal_score", "verifiability_score", "vil_score", "route", "reason",
    ]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for entry in entries:
        row = {
            "audit_id": entry.audit.audit_id,
            "created_at": entry.audit.created_at,
            "signal_id": entry.signal_id,
            "source": entry.source,
            "signal_type": entry.signal_type,
            "weighted_signal_score": entry.weighted_signal_score,
            "verifiability_score": entry.verifiability_score,
            "vil_score": entry.vil_score,
            "route": entry.route.value,
            "reason": entry.reason,
        }
        safe_row = {}
        for key, value in row.items():
            formula_value = (
                isinstance(value, str)
                and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@"))
            )
            safe_row[key] = f"'{value}" if formula_value else value
        writer.writerow(safe_row)
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="vil-audits.csv"'},
    )


@router.get("/metrics", response_model=DashboardMetrics)
def metrics() -> DashboardMetrics:
    return audit_store.metrics()
