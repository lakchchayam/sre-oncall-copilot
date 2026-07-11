"""Remediation agent — executes rollback/restart or escalates."""

from __future__ import annotations

from integrations.deployments import execute_restart, execute_rollback
from integrations.pagerduty import escalate_to_oncall
from workflow.state import IncidentState, RemediationResult


def remediation_agent(state: IncidentState) -> dict:
    if not state.get("should_auto_remediate"):
        return _escalate(state)

    top = state.get("top_hypothesis", {})
    alert = state.get("alert", {})
    service = alert.get("service", "unknown")
    action_type = top.get("action_type", "investigate")
    action_desc = state.get("human_modified_action") or top.get("recommended_action", "")

    result: RemediationResult

    if action_type == "rollback":
        raw = execute_rollback(service)
        result = {
            "action": f"rollback:{raw.get('to_version', 'previous')}",
            "status": "success" if raw["status"] == "success" else "failed",
            "details": raw.get("message", ""),
        }
    elif action_type == "restart":
        raw = execute_restart(service)
        result = {
            "action": "restart",
            "status": "success" if raw["status"] == "success" else "failed",
            "details": raw.get("message", ""),
        }
    elif action_type in ("scale", "config_change"):
        result = {
            "action": action_type,
            "status": "pending_approval",
            "details": f"Action '{action_desc}' requires additional infra approval — escalated",
        }
        return {
            "remediation": result,
            "status": "escalated",
            "escalation": _build_escalation(state),
            "timeline": [f"[Remediation] {action_type} requires approval — escalated"],
        }
    else:
        return _escalate(state)

    return {
        "remediation": result,
        "status": "resolved" if result["status"] == "success" else "escalated",
        "timeline": [f"[Remediation] {result['action']}: {result['details']}"],
    }


def _escalate(state: IncidentState) -> dict:
    payload = _build_escalation(state)
    pd_result = escalate_to_oncall(payload)
    return {
        "escalation": payload,
        "status": "escalated",
        "remediation": {
            "action": "escalate",
            "status": "skipped",
            "details": pd_result.get("message", "Escalated to on-call"),
        },
        "timeline": [f"[Escalation] {pd_result.get('message', 'On-call notified')}"],
    }


def _build_escalation(state: IncidentState) -> dict:
    top = state.get("top_hypothesis", {})
    return {
        "incident_id": state.get("incident_id", ""),
        "alert": state.get("alert", {}),
        "hypotheses": state.get("hypotheses", []),
        "evidence": state.get("all_evidence", []),
        "recommended_action": top.get("recommended_action", ""),
        "confidence": state.get("confidence", 0),
        "message": "Auto-remediation skipped — full context bundle sent to on-call engineer",
    }
