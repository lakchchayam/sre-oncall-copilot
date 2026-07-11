"""PagerDuty-style escalation integration."""

from __future__ import annotations

from typing import Any

from config import get_settings


def escalate_to_oncall(payload: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    incident_id = payload.get("incident_id", "unknown")

    if settings.pagerduty_api_key:
        return _escalate_pagerduty(payload)

    return {
        "status": "escalated",
        "channel": "mock-pagerduty",
        "incident_id": incident_id,
        "message": (
            f"[MOCK] PagerDuty incident created for {incident_id}. "
            f"On-call engineer notified with full context bundle."
        ),
        "context_included": {
            "alert": payload.get("alert"),
            "hypotheses": payload.get("hypotheses"),
            "evidence_count": len(payload.get("evidence", [])),
            "recommended_action": payload.get("recommended_action"),
        },
    }


def _escalate_pagerduty(payload: dict[str, Any]) -> dict[str, Any]:
    # Placeholder for PagerDuty Events API v2
    return escalate_to_oncall(payload)
