# SRE On-Call Copilot

Multi-agent **SRE / On-call Copilot** built with **LangGraph** — production alerts par agents automatically logs, metrics (Datadog/Prometheus), recent deploys, aur runbooks correlate karte hain, root cause hypothesis banate hain, aur high confidence par auto-remediate (rollback/restart) karte hain. Low confidence par **LangGraph `interrupt()`** se human-in-the-loop escalation hoti hai.

> **Note:** Langflow native HITL abhi roadmap par hai. Is project mein core workflow LangGraph mein hai (interrupt support ke saath), aur ek **Langflow custom component** included hai visual prototyping ke liye.

## Architecture

```
                    ┌─────────────┐
   Alert Webhook ──▶│   Triage    │
                    └──────┬──────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
   │   Logs   │    │ Metrics  │    │  Deploy  │    │ Runbook  │
   │  Agent   │    │  Agent   │    │  Agent   │    │  Agent   │
   └────┬─────┘    └────┬─────┘    └────┬─────┘    └────┬─────┘
        └───────────────┴───────────────┴───────────────┘
                                │
                         ┌──────▼──────┐
                         │  RCA Agent  │
                         └──────┬──────┘
                                │
                    confidence ≥ threshold?
                     ┌──────────┴──────────┐
                     ▼                     ▼
              ┌────────────┐        ┌─────────────┐
              │ Remediate  │        │ Human Gate  │◀── interrupt()
              │ (rollback/ │        │ (HITL)      │
              │  restart)  │        └──────┬──────┘
              └─────┬──────┘               │
                    │              approve │ reject
                    ▼                      ▼
                  RESOLVED            ESCALATE → PagerDuty
```

## Agents

| Agent | Role | Data Source |
|-------|------|-------------|
| **Triage** | Alert classify, priority assign | Alert payload |
| **Logs** | Error pattern correlation | Datadog Logs |
| **Metrics** | Anomaly detection | Datadog + Prometheus |
| **Deploy** | Temporal correlation with deploys | Deploy history |
| **Runbook** | Match relevant runbooks | `data/runbooks/*.md` |
| **RCA** | Root cause hypotheses + confidence | All evidence |
| **Human Gate** | `interrupt()` — pause for approval | On-call engineer |
| **Remediation** | Rollback / restart / escalate | K8s / CI-CD (mock) |

## Quick Start

```bash
cd sre-oncall-copilot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Demo (no API key needed — mock LLM)

```bash
# Auto-remediate flow (high confidence)
python main.py run --alert alert-payment-001

# Human-in-the-loop demo (interrupt + resume)
python main.py demo-hitl

# List sample alerts
python main.py alerts
```

### API Server

```bash
python -m api.server
# or: uvicorn api.server:app --reload --port 8080
```

```bash
# Ingest alert
curl -X POST http://localhost:8080/api/v1/alerts \
  -H "Content-Type: application/json" \
  -d '{"title":"High Error Rate","service":"payment-service","severity":"critical","description":"Error rate > 20%","metric":"error_rate","fired_at":"2026-07-11T10:58:00Z"}'

# Resume after interrupt
curl -X POST http://localhost:8080/api/v1/incidents/{thread_id}/resume \
  -H "Content-Type: application/json" \
  -d '{"thread_id":"thread-abc","decision":"approve"}'
```

## Langflow Integration

1. Install Langflow: `pip install langflow`
2. Langflow → Settings → Custom Components → add path: `./langflow/`
3. Drag **SRE On-Call Copilot** component into your flow
4. Pass alert JSON → get incident result

For production HITL, use the LangGraph API (`/api/v1/incidents/{thread_id}/resume`) — Langflow visual flows don't yet support native interrupt/resume.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `mock` | `mock`, `openai`, or `anthropic` |
| `AUTO_REMEDIATE_THRESHOLD` | `0.85` | Min confidence for auto-remediation |
| `DATADOG_API_KEY` | — | Live Datadog integration |
| `PROMETHEUS_URL` | `localhost:9090` | Live Prometheus |
| `PAGERDUTY_API_KEY` | — | Live PagerDuty escalation |

## Project Structure

```
sre-oncall-copilot/
├── agents/           # Specialized agent nodes
├── workflow/         # LangGraph StateGraph + state
├── integrations/     # Datadog, Prometheus, deploys, runbooks, PagerDuty
├── tools/            # LLM factory
├── api/              # FastAPI webhook server
├── data/
│   ├── runbooks/     # Markdown runbooks
│   └── sample_alerts.json
├── langflow/         # Langflow custom component
├── main.py           # CLI demo
└── config.py
```

## Real-World Mapping

| This Project | Production Equivalent |
|--------------|----------------------|
| Triage + parallel agents | Datadog Bits AI / PagerDuty AIOps correlation |
| RCA with confidence | Root cause scoring engines |
| `interrupt()` human gate | On-call approval workflows |
| Auto rollback/restart | Runbook automation (Rundeck, Shoreline) |
| PagerDuty escalation | PagerDuty / Opsgenie incident creation |

## License

MIT
