"""Logs agent — correlates error logs from Datadog."""

from __future__ import annotations

from integrations.datadog import fetch_logs
from workflow.state import EvidenceItem, IncidentState


def logs_agent(state: IncidentState) -> dict:
    alert = state.get("alert", {})
    service = alert.get("service", "unknown")
    logs = fetch_logs(service)

    error_count = sum(1 for log in logs if log.get("level") in ("ERROR", "CRITICAL"))
    patterns = _extract_patterns(logs)

    evidence: EvidenceItem = {
        "source": "datadog_logs",
        "summary": (
            f"Found {len(logs)} log entries ({error_count} errors) for {service}. "
            f"Top patterns: {', '.join(patterns[:3]) or 'none'}"
        ),
        "details": {"logs": logs, "error_count": error_count, "patterns": patterns},
        "relevance_score": min(0.5 + error_count * 0.1, 1.0),
    }

    return {
        "logs_evidence": [evidence],
        "all_evidence": [evidence],
        "timeline": [f"[Logs] {evidence['summary']}"],
    }


def _extract_patterns(logs: list[dict]) -> list[str]:
    patterns = []
    for log in logs:
        msg = log.get("message", "")
        if "pool exhausted" in msg.lower():
            patterns.append("connection_pool_exhaustion")
        elif "timeout" in msg.lower():
            patterns.append("upstream_timeout")
        elif "circuit breaker" in msg.lower():
            patterns.append("circuit_breaker_open")
        elif log.get("level") == "ERROR":
            patterns.append("generic_error")
    return list(dict.fromkeys(patterns))
