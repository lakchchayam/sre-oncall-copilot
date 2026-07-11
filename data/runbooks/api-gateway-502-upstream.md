# API Gateway — Upstream 502 / Circuit Breaker

tags: api-gateway, 502, circuit-breaker, upstream, payment-service

## Symptoms
- 502 Bad Gateway errors
- Circuit breaker OPEN for upstream service
- Elevated `upstream_timeout_rate`

## Root Cause
Upstream service degradation (usually payment-service or auth-service).

## Remediation

### Immediate
1. Identify failing upstream from gateway logs
2. Do NOT restart gateway — fix upstream first
3. Verify circuit breaker config (half-open after 30s)

### If upstream is payment-service
Follow `payment-service-connection-pool` runbook.

## Escalation
Page platform team if multiple upstreams failing simultaneously.
