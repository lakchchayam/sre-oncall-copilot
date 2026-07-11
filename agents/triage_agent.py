"""Triage agent — classifies alert severity and scopes investigation."""

from __future__ import annotations

import uuid

from langchain_core.messages import HumanMessage, SystemMessage

from tools.llm import get_llm, parse_json_from_llm
from workflow.state import IncidentState


TRIAGE_PROMPT = """You are an SRE triage agent. Analyze the production alert and classify it.

Alert:
- Title: {title}
- Service: {service}
- Severity: {severity}
- Description: {description}
- Metric: {metric}

Respond with JSON only:
{{"summary": "<1-2 sentence triage summary>", "priority": "P1|P2|P3|P4"}}"""


def triage_agent(state: IncidentState) -> dict:
    alert = state.get("alert", {})
    incident_id = state.get("incident_id") or f"INC-{uuid.uuid4().hex[:8].upper()}"

    llm = get_llm()
    prompt = TRIAGE_PROMPT.format(
        title=alert.get("title", "Unknown"),
        service=alert.get("service", "unknown"),
        severity=alert.get("severity", "unknown"),
        description=alert.get("description", ""),
        metric=alert.get("metric", ""),
    )
    response = llm.invoke(
        [SystemMessage(content="You are an expert SRE triage agent."), HumanMessage(content=prompt)]
    )
    parsed = parse_json_from_llm(response.content)

    priority = parsed.get("priority", "P2")
    if priority not in ("P1", "P2", "P3", "P4"):
        priority = "P2"

    return {
        "incident_id": incident_id,
        "triage_summary": parsed.get("summary", "Alert received, beginning investigation"),
        "priority": priority,
        "status": "investigating",
        "timeline": [
            f"[Triage] Incident {incident_id} opened — {parsed.get('summary', 'investigating')}"
        ],
    }
