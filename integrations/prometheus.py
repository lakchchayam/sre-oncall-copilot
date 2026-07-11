"""Prometheus integration — mock data with optional live API."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import httpx

from config import get_settings

MOCK_PROMETHEUS: dict[str, list[dict[str, Any]]] = {
    "payment-service": [
        {
            "query": 'rate(http_requests_total{service="payment-service",status=~"5.."}[5m])',
            "value": 0.234,
            "labels": {"service": "payment-service", "status": "500"},
        },
        {
            "query": 'histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{service="payment-service"}[5m]))',
            "value": 4.52,
            "labels": {"service": "payment-service"},
        },
        {
            "query": 'pg_stat_activity_count{service="payment-service"}',
            "value": 50,
            "labels": {"state": "active"},
        },
    ],
    "api-gateway": [
        {
            "query": 'rate(http_requests_total{service="api-gateway",status="502"}[5m])',
            "value": 0.182,
            "labels": {"service": "api-gateway"},
        },
    ],
}


def query_prometheus(service: str, lookback_minutes: int = 30) -> list[dict[str, Any]]:
    settings = get_settings()
    if settings.prometheus_url and settings.prometheus_url != "http://localhost:9090":
        return _query_live(service, lookback_minutes)
    return MOCK_PROMETHEUS.get(service, [])


def _query_live(service: str, lookback_minutes: int) -> list[dict[str, Any]]:
    settings = get_settings()
    end = datetime.utcnow()
    start = end - timedelta(minutes=lookback_minutes)
    queries = [
        f'rate(http_requests_total{{service="{service}",status=~"5.."}}[5m])',
        f'histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{{service="{service}"}}[5m]))',
    ]
    results = []
    try:
        with httpx.Client(timeout=10) as client:
            for query in queries:
                resp = client.get(
                    f"{settings.prometheus_url}/api/v1/query",
                    params={"query": query, "time": end.timestamp()},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("data", {}).get("result"):
                        for r in data["data"]["result"]:
                            results.append(
                                {
                                    "query": query,
                                    "value": float(r["value"][1]),
                                    "labels": r.get("metric", {}),
                                }
                            )
    except Exception:
        return MOCK_PROMETHEUS.get(service, [])
    return results or MOCK_PROMETHEUS.get(service, [])
