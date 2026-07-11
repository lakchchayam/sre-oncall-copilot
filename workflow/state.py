"""Shared state for the SRE on-call copilot LangGraph workflow."""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, Optional, TypedDict


class AlertPayload(TypedDict, total=False):
    id: str
    title: str
    service: str
    severity: str
    description: str
    metric: str
    threshold: str
    fired_at: str
    source: str


class EvidenceItem(TypedDict, total=False):
    source: str
    summary: str
    details: dict[str, Any]
    relevance_score: float


class RootCauseHypothesis(TypedDict, total=False):
    hypothesis: str
    confidence: float
    supporting_evidence: list[str]
    contradicting_evidence: list[str]
    recommended_action: str
    action_type: Literal["rollback", "restart", "scale", "config_change", "investigate"]


class RemediationResult(TypedDict, total=False):
    action: str
    status: Literal["success", "failed", "skipped", "pending_approval"]
    details: str


class EscalationPayload(TypedDict, total=False):
    incident_id: str
    alert: AlertPayload
    hypotheses: list[RootCauseHypothesis]
    evidence: list[EvidenceItem]
    recommended_action: str
    confidence: float
    message: str


class IncidentState(TypedDict, total=False):
    """State flowing through all agent nodes."""

    # Input
    alert: AlertPayload
    incident_id: str

    # Triage
    triage_summary: str
    priority: Literal["P1", "P2", "P3", "P4"]

    # Parallel investigation outputs
    logs_evidence: list[EvidenceItem]
    metrics_evidence: list[EvidenceItem]
    deploy_evidence: list[EvidenceItem]
    runbook_evidence: list[EvidenceItem]

    # Aggregated
    all_evidence: Annotated[list[EvidenceItem], operator.add]

    # RCA
    hypotheses: list[RootCauseHypothesis]
    top_hypothesis: RootCauseHypothesis

    # Decision
    confidence: float
    should_auto_remediate: bool
    human_decision: Optional[Literal["approve", "reject", "modify"]]
    human_modified_action: Optional[str]

    # Outcome
    remediation: RemediationResult
    escalation: Optional[EscalationPayload]
    status: Literal[
        "investigating",
        "awaiting_human",
        "remediating",
        "resolved",
        "escalated",
    ]
    timeline: Annotated[list[str], operator.add]
    error: Optional[str]
