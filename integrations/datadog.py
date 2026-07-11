"""Datadog integration — mock data with optional live API."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from config import get_settings


MOCK_LOGS: dict[str, list[dict[str, Any]]] = {
    "payment-service": [
        {
            "timestamp": (datetime.utcnow() - timedelta(minutes=12)).isoformat() + "Z",
            "level": "ERROR",
            "message": "Connection pool exhausted: max_connections=50, active=50",
            "service": "payment-service",
            "trace_id": "abc123def456",
        },
        {
            "timestamp": (datetime.utcnow() - timedelta(minutes=11)).isoformat() + "Z",
            "level": "ERROR",
            "message": "PaymentGatewayTimeout: upstream stripe-api timeout after 30s",
            "service": "payment-service",
            "trace_id": "abc123def457",
        },
        {
            "timestamp": (datetime.utcnow() - timedelta(minutes=10)).isoformat() + "Z",
            "level": "WARN",
            "message": "Retry attempt 3/3 failed for charge_id=ch_9xK2m",
            "service": "payment-service",
        },
    ],
    "api-gateway": [
        {
            "timestamp": (datetime.utcnow() - timedelta(minutes=8)).isoformat() + "Z",
            "level": "ERROR",
            "message": "502 Bad Gateway from payment-service upstream",
            "service": "api-gateway",
        },
        {
            "timestamp": (datetime.utcnow() - timedelta(minutes=7)).isoformat() + "Z",
            "level": "ERROR",
            "message": "Circuit breaker OPEN for payment-service (failure_rate=62%)",
            "service": "api-gateway",
        },
    ],
    "default": [
        {
            "timestamp": (datetime.utcnow() - timedelta(minutes=5)).isoformat() + "Z",
            "level": "ERROR",
            "message": "Unhandled exception in request handler",
            "service": "unknown",
        },
    ],
}

MOCK_METRICS: dict[str, list[dict[str, Any]]] = {
    "payment-service": [
        {"metric": "error_rate", "value": 23.4, "unit": "%", "anomaly": True, "baseline": 0.3},
        {"metric": "p99_latency_ms", "value": 4521, "unit": "ms", "anomaly": True, "baseline": 120},
        {"metric": "db_connection_pool_usage", "value": 100, "unit": "%", "anomaly": True, "baseline": 45},
        {"metric": "request_rate", "value": 1250, "unit": "req/s", "anomaly": False},
    ],
    "api-gateway": [
        {"metric": "5xx_rate", "value": 18.2, "unit": "%", "anomaly": True, "baseline": 0.1},
        {"metric": "upstream_timeout_rate", "value": 15.7, "unit": "%", "anomaly": True},
    ],
}


def fetch_logs(service: str, lookback_minutes: int = 30) -> list[dict[str, Any]]:
    settings = get_settings()
    if settings.datadog_api_key and settings.datadog_app_key:
        return _fetch_datadog_logs_live(service, lookback_minutes)
    return MOCK_LOGS.get(service, MOCK_LOGS["default"])


def fetch_metrics(service: str, lookback_minutes: int = 30) -> list[dict[str, Any]]:
    settings = get_settings()
    if settings.datadog_api_key and settings.datadog_app_key:
        return _fetch_datadog_metrics_live(service, lookback_minutes)
    return MOCK_METRICS.get(service, [])


def _fetch_datadog_logs_live(service: str, lookback_minutes: int) -> list[dict[str, Any]]:
    # Placeholder for live Datadog Logs API v2
    return MOCK_LOGS.get(service, MOCK_LOGS["default"])


def _fetch_datadog_metrics_live(service: str, lookback_minutes: int) -> list[dict[str, Any]]:
    return MOCK_METRICS.get(service, [])
