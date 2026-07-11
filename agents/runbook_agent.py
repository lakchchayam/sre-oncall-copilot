"""Runbook agent — matches relevant runbooks for the incident."""

from __future__ import annotations

from integrations.runbooks import match_runbooks
from workflow.state import EvidenceItem, IncidentState


def runbook_agent(state: IncidentState) -> dict:
    alert = state.get("alert", {})
    service = alert.get("service", "unknown")
    matched = match_runbooks(service, alert.get("title", ""), alert.get("metric", ""))

    top = matched[0] if matched else None
    evidence: EvidenceItem = {
        "source": "runbooks",
        "summary": (
            f"Matched {len(matched)} runbook(s)"
            + (f" — top: '{top['title']}'" if top else "")
        ),
        "details": {"matched_runbooks": matched},
        "relevance_score": top["relevance_score"] if top else 0.1,
    }

    return {
        "runbook_evidence": [evidence],
        "all_evidence": [evidence],
        "timeline": [f"[Runbook] {evidence['summary']}"],
    }
