# Verified Intelligence Layer

**Portfolio evidence:** [Systems & proof](https://drew-burt-portfolio.daxxer-os.chatgpt.site/systems)

Deterministic signal scoring, verification, routing, and audit records for AI-assisted operations.

VIL evaluates inbound signals before they consume operator attention or trigger downstream automation. It turns messy leads, RFIs, research items, support issues, content opportunities, and workflow requests into structured score objects with clear routing decisions.

## Core Question

> Is this signal worth acting on, reviewing, clarifying, archiving, or halting?

## Flow

```text
Raw Signal -> Normalize -> Score Value -> Score Verifiability -> Apply Risk Overrides -> Route -> Audit -> Dashboard
```

## Routes

| Route | Meaning |
|---|---|
| PASS | High-confidence signal. Ready for downstream workflow. |
| REVIEW | Valuable or plausible signal requiring human judgment. |
| CLARIFY | Potentially useful, but missing evidence or specificity. |
| ARCHIVE | Low-value noise. Store or discard. |
| HALT | Critical risk or outside-scope signal requiring escalation. |

## Scoring Invariant

```text
vil_score = min(weighted_signal_score, verifiability_score)
```

A signal cannot outrank its evidence.

## Default Criteria

| Criterion | Weight |
|---|---:|
| strategic_alignment | 0.20 |
| revenue_potential | 0.20 |
| compounding_leverage | 0.15 |
| automation_potential | 0.15 |
| cognitive_load_reduction | 0.10 |
| urgency | 0.10 |
| source_quality | 0.05 |
| completeness | 0.05 |

## Thresholds

| Score | Route |
|---:|---|
| 8.0 to 10.0 | PASS |
| 5.0 to 7.99 | REVIEW |
| 3.0 to 4.99 | CLARIFY |
| 0.0 to 2.99 | ARCHIVE |
| Critical flag | HALT |

## Commercial Dashboard

The app now includes a browser dashboard for commercial demos and client pilots.

Dashboard capabilities:

- Manual signal intake form
- Loadable repository example signals for quick demonstrations
- Instant VIL route decision
- Weighted score versus verifiability cap visibility
- Recommended next action
- Persistent JSONL audit ledger
- Recent decisions table
- Filterable audit history with JSON and CSV export
- Metrics cards for total signals, average score, pass rate, review load, and HALT count

Run locally:

```bash
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000
```

## API

```bash
curl http://localhost:8000/health
```

```bash
curl http://localhost:8000/config
```

Scoring weights, route thresholds, and HALT flags are loaded from `configs/policy.yaml` and its referenced YAML files. To use an alternate policy, set `VIL_POLICY_FILE` to a policy file; its `weights_file` and `thresholds_file` paths are resolved from the repository/config root. Invalid weights or thresholds prevent the service from starting.

Audit history supports `route`, `from`, `to`, and `search` filters. Download filtered decisions as JSON or CSV:

```bash
curl -OJ "http://localhost:8000/audits/export?format=csv&route=REVIEW"
curl -OJ "http://localhost:8000/audits/export?format=json&from=2026-01-01"
```

Exports intentionally omit signal content. JSON retains the score and audit record; CSV includes stable decision fields and protects spreadsheet formula-like values.

```bash
curl -X POST http://localhost:8000/score -H "Content-Type: application/json" -d @examples/lead_intake_signal.json
```

```bash
curl http://localhost:8000/metrics
```

```bash
curl http://localhost:8000/audits
```

## Install

```bash
git clone https://github.com/dburt-proex/VIL_deterministic_scoring_engine.git
cd VIL_deterministic_scoring_engine
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Docker

```bash
docker compose up --build
```

The dashboard will be available at:

```text
http://localhost:8000
```

## Test

```bash
pytest
```

CI runs the test suite on Python 3.10–3.12 and builds the Docker image to smoke-test `/health`, `/score`, and persisted `/audits`.

## Relationship to CASA

```text
VIL  = Should this signal move forward?
CASA = Is the proposed action allowed to execute?
```

VIL operates before execution. CASA governs execution.

## Commercial Wedge

First sellable service:

> AI Workflow Intake and Risk/Value Routing Audit

Best use cases: lead qualification, construction RFI triage, support prioritization, research intake, workflow pre-checking, agency request routing, and content opportunity scoring.

## Next Commercial Hardening

For paid deployments, add authentication, tenant-level audit storage, configurable scoring policies, exportable reports, and database-backed persistence.
