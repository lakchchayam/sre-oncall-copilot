"""Deploy agent — correlates recent deployments with alert timing."""

from __future__ import annotations

from datetime import datetime

from integrations.deployments import fetch_recent_deploys
from workflow.state import EvidenceItem, IncidentState


def deploy_agent(state: IncidentState) -> dict:
    alert = state.get("alert", {})
    service = alert.get("service", "unknown")
    deploys = fetch_recent_deploys(service)

    recent_deploy = deploys[0] if deploys else None
    correlation = "none"
    if recent_deploy:
        correlation = _assess_temporal_correlation(alert.get("fired_at", ""), recent_deploy["deployed_at"])

    evidence: EvidenceItem = {
        "source": "deployments",
        "summary": (
            f"Latest deploy: {recent_deploy['version'] if recent_deploy else 'none'} "
            f"({correlation} temporal correlation)"
        ),
        "details": {"deploys": deploys, "correlation": correlation, "latest": recent_deploy},
        "relevance_score": 0.9 if correlation == "strong" else (0.6 if correlation == "moderate" else 0.3),
    }

    return {
        "deploy_evidence": [evidence],
        "all_evidence": [evidence],
        "timeline": [f"[Deploy] {evidence['summary']}"],
    }


def _assess_temporal_correlation(alert_time: str, deploy_time: str) -> str:
    try:
        alert_dt = datetime.fromisoformat(alert_time.replace("Z", "+00:00"))
        deploy_dt = datetime.fromisoformat(deploy_time.replace("Z", "+00:00"))
        delta_minutes = abs((alert_dt - deploy_dt).total_seconds()) / 60
        if delta_minutes < 60:
            return "strong"
        if delta_minutes < 360:
            return "moderate"
        return "weak"
    except (ValueError, TypeError):
        return "unknown"
