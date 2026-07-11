"""RCA agent — synthesizes root cause hypotheses from all evidence."""

from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from config import get_settings
from tools.llm import get_llm, parse_json_from_llm
from workflow.state import IncidentState, RootCauseHypothesis


RCA_PROMPT = """You are an expert SRE performing root cause analysis.

Alert: {alert_json}
Initial assessment: {triage_summary}
Evidence from parallel investigation:
{evidence_json}

Analyze all evidence and produce ranked root cause hypotheses.
Consider: logs, metrics anomalies, deploy correlation, runbook guidance.

Respond with JSON only:
{{
  "hypotheses": [
    {{
      "hypothesis": "<root cause description>",
      "confidence": 0.0-1.0,
      "supporting_evidence": ["..."],
      "contradicting_evidence": ["..."],
      "recommended_action": "<specific action>",
      "action_type": "rollback|restart|scale|config_change|investigate"
    }}
  ]
}}"""


def rca_agent(state: IncidentState) -> dict:
    alert = state.get("alert", {})
    evidence = state.get("all_evidence", [])

    llm = get_llm()
    prompt = RCA_PROMPT.format(
        alert_json=json.dumps(alert, indent=2),
        triage_summary=state.get("triage_summary", ""),
        evidence_json=json.dumps(evidence, indent=2, default=str),
    )
    response = llm.invoke(
        [SystemMessage(content="You are an expert SRE RCA agent."), HumanMessage(content=prompt)]
    )
    parsed = parse_json_from_llm(response.content)
    hypotheses: list[RootCauseHypothesis] = parsed.get("hypotheses", [])

    if not hypotheses:
        hypotheses = [_fallback_hypothesis(state)]

    top = max(hypotheses, key=lambda h: h.get("confidence", 0))
    settings = get_settings()
    confidence = float(top.get("confidence", 0))
    should_auto = confidence >= settings.auto_remediate_threshold

    return {
        "hypotheses": hypotheses,
        "top_hypothesis": top,
        "confidence": confidence,
        "should_auto_remediate": should_auto,
        "timeline": [
            f"[RCA] Top hypothesis (confidence={confidence:.0%}): {top.get('hypothesis', 'unknown')}"
        ],
    }


def _fallback_hypothesis(state: IncidentState) -> RootCauseHypothesis:
    service = state.get("alert", {}).get("service", "unknown")
    return {
        "hypothesis": f"Unable to determine root cause for {service} — insufficient evidence",
        "confidence": 0.3,
        "supporting_evidence": [],
        "contradicting_evidence": [],
        "recommended_action": "Escalate to on-call engineer for manual investigation",
        "action_type": "investigate",
    }
