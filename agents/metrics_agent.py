"""Metrics agent — correlates Datadog and Prometheus metrics."""

from __future__ import annotations

from integrations.datadog import fetch_metrics
from integrations.prometheus import query_prometheus
from workflow.state import EvidenceItem, IncidentState


def metrics_agent(state: IncidentState) -> dict:
    alert = state.get("alert", {})
    service = alert.get("service", "unknown")

    dd_metrics = fetch_metrics(service)
    prom_metrics = query_prometheus(service)
    anomalies = [m for m in dd_metrics if m.get("anomaly")]

    evidence: EvidenceItem = {
        "source": "metrics",
        "summary": (
            f"Metrics for {service}: {len(anomalies)} anomalies detected "
            f"({', '.join(m['metric'] for m in anomalies[:3]) or 'none'})"
        ),
        "details": {
            "datadog": dd_metrics,
            "prometheus": prom_metrics,
            "anomalies": anomalies,
        },
        "relevance_score": min(0.4 + len(anomalies) * 0.15, 1.0),
    }

    return {
        "metrics_evidence": [evidence],
        "all_evidence": [evidence],
        "timeline": [f"[Metrics] {evidence['summary']}"],
    }
