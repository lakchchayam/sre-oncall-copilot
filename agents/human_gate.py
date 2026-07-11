"""Human-in-the-loop gate using LangGraph interrupt."""

from __future__ import annotations

from langgraph.types import interrupt

from workflow.state import EscalationPayload, IncidentState


def human_gate_agent(state: IncidentState) -> dict:
    """
    Pause execution and wait for human decision when confidence is below threshold.

    Uses LangGraph interrupt() — resumes with Command(resume={"decision": "approve|reject|modify", ...})
    """
    top = state.get("top_hypothesis", {})
    alert = state.get("alert", {})
    evidence = state.get("all_evidence", [])

    escalation_payload: EscalationPayload = {
        "incident_id": state.get("incident_id", ""),
        "alert": alert,
        "hypotheses": state.get("hypotheses", []),
        "evidence": evidence,
        "recommended_action": top.get("recommended_action", ""),
        "confidence": state.get("confidence", 0),
        "message": (
            f"Low confidence ({state.get('confidence', 0):.0%}) — human approval required before remediation."
        ),
    }

    # LangGraph interrupt: pauses graph, surfaces payload to caller
    human_response = interrupt(
        {
            "type": "human_approval_required",
            "incident_id": state.get("incident_id"),
            "escalation": escalation_payload,
            "options": ["approve", "reject", "modify"],
            "prompt": (
                f"Incident {state.get('incident_id')}: {top.get('hypothesis', '')}\n"
                f"Recommended: {top.get('recommended_action', '')}\n"
                f"Confidence: {state.get('confidence', 0):.0%}\n"
                "Reply with: approve | reject | modify:<custom_action>"
            ),
        }
    )

    decision = "reject"
    modified_action = None

    if isinstance(human_response, dict):
        decision = human_response.get("decision", "reject")
        modified_action = human_response.get("modified_action")
    elif isinstance(human_response, str):
        if human_response.startswith("modify:"):
            decision = "modify"
            modified_action = human_response[7:].strip()
        else:
            decision = human_response.strip().lower()

    if decision == "approve":
        return {
            "human_decision": "approve",
            "should_auto_remediate": True,
            "status": "remediating",
            "timeline": ["[Human] Approved remediation — proceeding"],
        }

    if decision == "modify" and modified_action:
        updated_hypothesis = {**top, "recommended_action": modified_action}
        return {
            "human_decision": "modify",
            "human_modified_action": modified_action,
            "top_hypothesis": updated_hypothesis,
            "should_auto_remediate": True,
            "status": "remediating",
            "timeline": [f"[Human] Modified action to: {modified_action}"],
        }

    return {
        "human_decision": "reject",
        "should_auto_remediate": False,
        "status": "escalated",
        "escalation": escalation_payload,
        "timeline": ["[Human] Rejected auto-remediation — escalating to on-call"],
    }
