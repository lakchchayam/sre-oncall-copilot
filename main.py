#!/usr/bin/env python3
"""CLI demo for the SRE On-Call Copilot."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax

from workflow.graph import run_incident

console = Console()


def load_alert(alert_id: str | None) -> dict:
    alerts_path = Path(__file__).parent / "data" / "sample_alerts.json"
    alerts = json.loads(alerts_path.read_text())
    if alert_id:
        for a in alerts:
            if a["id"] == alert_id:
                return a
        console.print(f"[red]Alert {alert_id} not found[/red]")
        sys.exit(1)
    return alerts[0]


def print_timeline(timeline: list[str]):
    for entry in timeline:
        console.print(f"  • {entry}")


def print_result(result: dict):
    if result.get("interrupted"):
        payload = result.get("payload", {})
        console.print(Panel(
            payload.get("prompt", json.dumps(payload, indent=2)),
            title="[yellow]⏸ Human Approval Required (LangGraph interrupt)[/yellow]",
            border_style="yellow",
        ))
        console.print(f"\n[dim]Thread ID: {result['thread_id']}[/dim]")
        console.print("[dim]Resume with: python main.py resume --thread-id <id> --decision approve[/dim]")
        return

    state = result.get("state", {})
    console.print(Panel(
        f"[bold]{state.get('incident_id', 'N/A')}[/bold] — Status: [green]{state.get('status')}[/green]",
        title="Incident Result",
    ))

    top = state.get("top_hypothesis", {})
    if top:
        console.print(f"\n[bold]Root Cause[/bold] (confidence: {state.get('confidence', 0):.0%})")
        console.print(f"  {top.get('hypothesis', 'N/A')}")
        console.print(f"  Action: {top.get('recommended_action', 'N/A')}")

    remediation = state.get("remediation")
    if remediation:
        console.print(f"\n[bold]Remediation[/bold]: {remediation.get('action')} — {remediation.get('status')}")
        console.print(f"  {remediation.get('details', '')}")

    escalation = state.get("escalation")
    if escalation and state.get("status") == "escalated":
        console.print(f"\n[bold yellow]Escalated[/bold yellow]: {escalation.get('message', '')}")

    timeline = state.get("timeline", [])
    if timeline:
        console.print("\n[bold]Timeline[/bold]")
        print_timeline(timeline)


def cmd_run(args):
    alert = load_alert(args.alert)
    console.print(Panel(
        f"[bold]{alert['title']}[/bold]\nService: {alert['service']} | Severity: {alert['severity']}",
        title="🚨 Incoming Alert",
        border_style="red",
    ))

    threshold = args.threshold
    if threshold is not None:
        import os
        os.environ["AUTO_REMEDIATE_THRESHOLD"] = str(threshold)
        from config import get_settings
        get_settings.cache_clear()

    result = run_incident(alert)
    print_result(result)


def cmd_resume(args):
    human_response = {"decision": args.decision}
    if args.modified_action:
        human_response["modified_action"] = args.modified_action

    result = run_incident(alert={}, thread_id=args.thread_id, human_response=human_response)
    print_result(result)


def cmd_list_alerts(_args):
    alerts_path = Path(__file__).parent / "data" / "sample_alerts.json"
    alerts = json.loads(alerts_path.read_text())
    table = Table(title="Sample Alerts")
    table.add_column("ID")
    table.add_column("Title")
    table.add_column("Service")
    table.add_column("Severity")
    for a in alerts:
        table.add_row(a["id"], a["title"], a["service"], a["severity"])
    console.print(table)


def cmd_demo_hitl(_args):
    """Demo human-in-the-loop with low confidence threshold."""
    import os
    os.environ["AUTO_REMEDIATE_THRESHOLD"] = "0.95"
    from config import get_settings
    get_settings.cache_clear()

    alert = {
        "id": "demo-hitl",
        "title": "High Error Rate on payment-service",
        "service": "payment-service",
        "severity": "critical",
        "description": "Error rate > 20% — needs human approval at 95% threshold",
        "metric": "error_rate",
        "fired_at": "2026-07-11T10:58:00Z",
        "source": "demo",
    }

    console.print("[bold]Demo: Human-in-the-Loop[/bold] (threshold=95%, will interrupt)\n")
    result = run_incident(alert)
    print_result(result)

    if result.get("interrupted"):
        console.print("\n[bold]Simulating human approval...[/bold]\n")
        resumed = run_incident(
            alert={},
            thread_id=result["thread_id"],
            human_response={"decision": "approve"},
        )
        print_result(resumed)


def main():
    parser = argparse.ArgumentParser(description="SRE On-Call Copilot CLI")
    sub = parser.add_subparsers(dest="command")

    run_p = sub.add_parser("run", help="Run copilot on an alert")
    run_p.add_argument("--alert", default=None, help="Alert ID from sample_alerts.json")
    run_p.add_argument("--threshold", type=float, default=None, help="Override auto-remediate threshold")
    run_p.set_defaults(func=cmd_run)

    resume_p = sub.add_parser("resume", help="Resume interrupted incident")
    resume_p.add_argument("--thread-id", required=True)
    resume_p.add_argument("--decision", choices=["approve", "reject", "modify"], required=True)
    resume_p.add_argument("--modified-action", default=None)
    resume_p.set_defaults(func=cmd_resume)

    sub.add_parser("alerts", help="List sample alerts").set_defaults(func=cmd_list_alerts)
    sub.add_parser("demo-hitl", help="Demo human-in-the-loop flow").set_defaults(func=cmd_demo_hitl)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(0)
    args.func(args)


if __name__ == "__main__":
    main()
