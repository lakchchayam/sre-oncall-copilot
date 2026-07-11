"""Deployment history integration."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any


MOCK_DEPLOYS: dict[str, list[dict[str, Any]]] = {
    "payment-service": [
        {
            "version": "v2.14.3",
            "deployed_at": (datetime.utcnow() - timedelta(minutes=45)).isoformat() + "Z",
            "deployed_by": "ci-bot",
            "commit": "a3f8c21",
            "message": "Increase DB pool size from 30 to 50",
            "status": "success",
            "rollback_available": True,
        },
        {
            "version": "v2.14.2",
            "deployed_at": (datetime.utcnow() - timedelta(days=2)).isoformat() + "Z",
            "deployed_by": "ci-bot",
            "commit": "b7e2d90",
            "message": "Fix null pointer in refund handler",
            "status": "success",
            "rollback_available": True,
        },
    ],
    "api-gateway": [
        {
            "version": "v1.8.0",
            "deployed_at": (datetime.utcnow() - timedelta(hours=6)).isoformat() + "Z",
            "deployed_by": "ci-bot",
            "commit": "c1d4e56",
            "message": "Add circuit breaker for payment-service",
            "status": "success",
            "rollback_available": True,
        },
    ],
}


def fetch_recent_deploys(service: str, limit: int = 5) -> list[dict[str, Any]]:
    return MOCK_DEPLOYS.get(service, [])[:limit]


def execute_rollback(service: str, target_version: str | None = None) -> dict[str, Any]:
    deploys = fetch_recent_deploys(service)
    if not deploys:
        return {"status": "failed", "message": f"No deploy history for {service}"}

    target = target_version or (deploys[1]["version"] if len(deploys) > 1 else deploys[0]["version"])
    return {
        "status": "success",
        "action": "rollback",
        "service": service,
        "from_version": deploys[0]["version"],
        "to_version": target,
        "message": f"Rolled back {service} from {deploys[0]['version']} to {target}",
    }


def execute_restart(service: str) -> dict[str, Any]:
    return {
        "status": "success",
        "action": "restart",
        "service": service,
        "message": f"Restarted all pods for {service} (rolling restart)",
    }
