from app.service import evaluate_signal
from app.store import AuditLogStore
from app.core.models import SignalInput


def test_audit_store_skips_corrupt_lines_and_keeps_valid_records(tmp_path):
    store = AuditLogStore(str(tmp_path / "audit.jsonl"))
    signal = SignalInput(source="test", content="A valid sample signal.")
    record = evaluate_signal(signal)
    store.append(record)
    with store.path.open("a", encoding="utf-8") as handle:
        handle.write("{malformed json}\n")
    store.append(evaluate_signal(SignalInput(source="test", content="Another valid signal.")))

    entries = store.list(limit=10)

    assert len(entries) == 2
