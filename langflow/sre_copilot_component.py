"""
Langflow custom component — wraps the SRE On-Call Copilot LangGraph workflow.

Import this file in Langflow: Settings → Custom Components → add path to this directory.
Then drag "SRE OnCall Copilot" into your flow.
"""

from __future__ import annotations

import json
from typing import Any

from langflow.custom import Component
from langflow.io import BoolInput, FloatInput, MessageTextInput, Output
from langflow.schema import Data


class SREOnCallCopilotComponent(Component):
    display_name = "SRE On-Call Copilot"
    description = (
        "Multi-agent SRE copilot: correlates logs, metrics, deploys, runbooks; "
        "generates RCA; auto-remediates or escalates with LangGraph human-in-the-loop."
    )
    icon = "shield-alert"
    name = "SREOnCallCopilot"

    inputs = [
        MessageTextInput(
            name="alert_json",
            display_name="Alert JSON",
            info='Production alert payload, e.g. {"title":"High error rate","service":"payment-service",...}',
            value='{"title": "High Error Rate", "service": "payment-service", "severity": "critical", "description": "Error rate > 20%", "metric": "error_rate", "fired_at": "2026-07-11T10:58:00Z"}',
        ),
        FloatInput(
            name="threshold",
            display_name="Auto-Remediate Threshold",
            value=0.85,
            info="Confidence threshold for auto-remediation (0.0-1.0)",
        ),
        BoolInput(
            name="use_mock",
            display_name="Use Mock LLM",
            value=True,
            info="Use deterministic mock LLM (no API key needed)",
        ),
    ]

    outputs = [
        Output(display_name="Result", name="result", method="run_copilot"),
    ]

    def run_copilot(self) -> Data:
        import os

        from workflow.graph import run_incident

        if self.use_mock:
            os.environ["LLM_PROVIDER"] = "mock"
        os.environ["AUTO_REMEDIATE_THRESHOLD"] = str(self.threshold)

        try:
            alert = json.loads(self.alert_json)
        except json.JSONDecodeError as e:
            return Data(data={"error": f"Invalid alert JSON: {e}"})

        result = run_incident(alert)

        return Data(
            data={
                "interrupted": result.get("interrupted", False),
                "thread_id": result.get("thread_id"),
                "status": result.get("state", {}).get("status") if not result.get("interrupted") else "awaiting_human",
                "incident_id": result.get("state", {}).get("incident_id"),
                "confidence": result.get("state", {}).get("confidence"),
                "top_hypothesis": result.get("state", {}).get("top_hypothesis"),
                "timeline": result.get("state", {}).get("timeline", []),
                "interrupt_payload": result.get("payload") if result.get("interrupted") else None,
                "full_result": result,
            }
        )
