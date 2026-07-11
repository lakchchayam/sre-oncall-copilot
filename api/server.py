"""FastAPI server — webhook endpoint for production alerts."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from config import get_settings
from workflow.graph import run_incident
from workflow.state import AlertPayload

app = FastAPI(
    title="SRE On-Call Copilot",
    description="Multi-agent LangGraph copilot for production incident response",
    version="1.0.0",
)


class AlertRequest(BaseModel):
    id: str = ""
    title: str
    service: str
    severity: str = "high"
    description: str = ""
    metric: str = ""
    threshold: str = ""
    fired_at: str = ""
    source: str = "webhook"


class HumanResponseRequest(BaseModel):
    thread_id: str
    decision: str = Field(..., description="approve | reject | modify")
    modified_action: str | None = None


@app.get("/health")
def health():
    return {"status": "ok", "service": "sre-oncall-copilot"}


@app.post("/api/v1/alerts")
def ingest_alert(alert: AlertRequest):
    """Ingest a production alert and run the copilot workflow."""
    payload: AlertPayload = alert.model_dump()
    result = run_incident(payload)
    return _format_response(result)


@app.post("/api/v1/incidents/{thread_id}/resume")
def resume_incident(thread_id: str, body: HumanResponseRequest):
    """Resume a human-in-the-loop interrupted incident."""
    human_response = {"decision": body.decision}
    if body.modified_action:
        human_response["modified_action"] = body.modified_action

    result = run_incident(
        alert={},
        thread_id=thread_id,
        human_response=human_response,
    )
    return _format_response(result)


@app.get("/api/v1/incidents/{thread_id}")
def get_incident_status(thread_id: str):
    from langgraph.checkpoint.memory import MemorySaver
    from workflow.graph import build_graph

    graph = build_graph()
    config = {"configurable": {"thread_id": thread_id}}
    state = graph.get_state(config)
    if not state or not state.values:
        raise HTTPException(404, f"Incident thread {thread_id} not found")
    return {"thread_id": thread_id, "state": state.values, "next": state.next}


def _format_response(result: dict[str, Any]) -> dict[str, Any]:
    if result.get("interrupted"):
        return {
            "status": "awaiting_human",
            "thread_id": result["thread_id"],
            "interrupt": result["payload"],
            "partial_state": result.get("state", {}),
        }

    state = result.get("state", {})
    return {
        "status": state.get("status", "unknown"),
        "thread_id": result["thread_id"],
        "incident_id": state.get("incident_id"),
        "confidence": state.get("confidence"),
        "top_hypothesis": state.get("top_hypothesis"),
        "remediation": state.get("remediation"),
        "escalation": state.get("escalation"),
        "timeline": state.get("timeline", []),
    }


def main():
    import uvicorn

    settings = get_settings()
    uvicorn.run("api.server:app", host=settings.api_host, port=settings.api_port, reload=True)


if __name__ == "__main__":
    main()
