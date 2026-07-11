"""LangGraph workflow — multi-agent SRE on-call copilot with human-in-the-loop."""

from __future__ import annotations

import uuid
from typing import Any, Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send

from agents.deploy_agent import deploy_agent
from agents.human_gate import human_gate_agent
from agents.logs_agent import logs_agent
from agents.metrics_agent import metrics_agent
from agents.rca_agent import rca_agent
from agents.remediation_agent import remediation_agent
from agents.runbook_agent import runbook_agent
from agents.triage_agent import triage_agent
from workflow.state import AlertPayload, IncidentState

# Shared checkpointer so interrupt/resume works across API/CLI calls
_SHARED_CHECKPOINTER = MemorySaver()


def _fan_out_investigation(state: IncidentState) -> list[Send]:
    """Parallel investigation — logs, metrics, deploys, runbooks."""
    return [
        Send("logs_agent", state),
        Send("metrics_agent", state),
        Send("deploy_agent", state),
        Send("runbook_agent", state),
    ]


def _route_after_rca(state: IncidentState) -> Literal["auto_remediate", "human_gate"]:
    if state.get("should_auto_remediate"):
        return "auto_remediate"
    return "human_gate"


def _route_after_human(state: IncidentState) -> Literal["remediate", "escalate"]:
    if state.get("should_auto_remediate"):
        return "remediate"
    return "escalate"


def _aggregate_evidence(state: IncidentState) -> dict:
    """Barrier node — waits for all parallel investigation agents to complete."""
    evidence = state.get("all_evidence", [])
    return {
        "timeline": [f"[Aggregate] Collected {len(evidence)} evidence items from parallel agents"],
    }


def build_graph(checkpointer=None):
    """
    Build the SRE copilot StateGraph.

    Flow:
      START → triage → [parallel: logs, metrics, deploy, runbook] → rca
           → (high confidence) → remediate → END
           → (low confidence)  → human_gate (interrupt) → remediate|escalate → END
    """
    graph = StateGraph(IncidentState)

    graph.add_node("triage", triage_agent)
    graph.add_node("logs_agent", logs_agent)
    graph.add_node("metrics_agent", metrics_agent)
    graph.add_node("deploy_agent", deploy_agent)
    graph.add_node("runbook_agent", runbook_agent)
    graph.add_node("aggregate", _aggregate_evidence)
    graph.add_node("rca", rca_agent)
    graph.add_node("human_gate", human_gate_agent)
    graph.add_node("remediate", remediation_agent)
    graph.add_node("escalate", remediation_agent)

    graph.add_edge(START, "triage")
    graph.add_conditional_edges("triage", _fan_out_investigation, ["logs_agent", "metrics_agent", "deploy_agent", "runbook_agent"])
    graph.add_edge("logs_agent", "aggregate")
    graph.add_edge("metrics_agent", "aggregate")
    graph.add_edge("deploy_agent", "aggregate")
    graph.add_edge("runbook_agent", "aggregate")
    graph.add_edge("aggregate", "rca")
    graph.add_conditional_edges("rca", _route_after_rca, {"auto_remediate": "remediate", "human_gate": "human_gate"})
    graph.add_conditional_edges("human_gate", _route_after_human, {"remediate": "remediate", "escalate": "escalate"})
    graph.add_edge("remediate", END)
    graph.add_edge("escalate", END)

    if checkpointer is None:
        checkpointer = _SHARED_CHECKPOINTER

    return graph.compile(checkpointer=checkpointer)


def run_incident(
    alert: AlertPayload,
    thread_id: str | None = None,
    human_response: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Run an incident through the copilot graph.

    If the graph hits an interrupt, returns {"interrupted": True, "payload": ...}.
    Resume with human_response={"decision": "approve"|"reject"|"modify", "modified_action": "..."}.
    """
    graph = build_graph()
    tid = thread_id or f"thread-{uuid.uuid4().hex[:12]}"
    config = {"configurable": {"thread_id": tid}}

    if human_response:
        result = graph.invoke(Command(resume=human_response), config)
    else:
        result = graph.invoke({"alert": alert}, config)

    if "__interrupt__" in result:
        interrupts = result["__interrupt__"]
        payload = interrupts[0].value if interrupts else {}
        return {
            "interrupted": True,
            "thread_id": tid,
            "payload": payload,
            "state": {k: v for k, v in result.items() if not k.startswith("__")},
        }

    # Also check graph state for interrupt marker
    graph_state = graph.get_state(config)
    if graph_state and graph_state.next:
        interrupts = getattr(graph_state, "interrupts", ()) or ()
        if interrupts:
            payload = interrupts[0].value if interrupts else {}
            return {
                "interrupted": True,
                "thread_id": tid,
                "payload": payload,
                "state": graph_state.values,
            }

    return {
        "interrupted": False,
        "thread_id": tid,
        "state": result,
    }
