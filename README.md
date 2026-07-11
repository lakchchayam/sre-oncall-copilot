<div align="center">
  <img src="https://raw.githubusercontent.com/langchain-ai/langchain/master/docs/static/img/langchain_logo.png" width="150" alt="LangChain Logo">
  
  # 🚀 SRE On-Call Copilot

  **An intelligent, multi-agent Site Reliability Engineering (SRE) assistant built with LangGraph.**

  [![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org)
  [![LangGraph](https://img.shields.io/badge/LangGraph-Enabled-orange.svg)](https://python.langchain.com/docs/langgraph)
  [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

  <p align="center">
    <i>Automatically correlates production alerts, logs, metrics, recent deployments, and runbooks to hypothesize root causes and auto-remediate high-confidence issues. Features human-in-the-loop (HITL) escalation for critical decisions.</i>
  </p>
</div>

---

## 🏗️ Architecture

```mermaid
graph TD
    Alert([Alert Webhook]) --> Triage[Triage Agent]
    
    Triage --> Logs[Logs Agent]
    Triage --> Metrics[Metrics Agent]
    Triage --> Deploy[Deploy Agent]
    Triage --> Runbook[Runbook Agent]
    
    Logs --> RCA[RCA Agent]
    Metrics --> RCA
    Deploy --> RCA
    Runbook --> RCA
    
    RCA --> Decision{Confidence <br/> >= Threshold?}
    
    Decision -- Yes --> Remediate[Remediation Agent <br/> Rollback / Restart]
    Decision -- No --> HITL[Human Gate <br/> interrupt]
    
    Remediate --> Resolved([Resolved])
    
    HITL -- Approve --> Remediate
    HITL -- Reject --> Escalate([Escalate to PagerDuty])
    
    classDef agent fill:#f9f0ff,stroke:#d0bfff,stroke-width:2px;
    classDef core fill:#e1f5fe,stroke:#81d4fa,stroke-width:2px;
    classDef endNode fill:#e8f5e9,stroke:#a5d6a7,stroke-width:2px;
    classDef errNode fill:#ffebee,stroke:#ef9a9a,stroke-width:2px;
    
    class Triage,Logs,Metrics,Deploy,Runbook,RCA,Remediate,HITL agent;
    class Alert,Decision core;
    class Resolved endNode;
    class Escalate errNode;
```

> **Note:** Langflow native HITL is currently on the roadmap. The core workflow of this project runs on LangGraph (with `interrupt()` support), and includes a **custom Langflow component** for visual prototyping.

## 🤖 Agents

| Agent | Role | Data Source |
|-------|------|-------------|
| 🚑 **Triage** | Alert classification and priority assignment | Alert payload |
| 📋 **Logs** | Error pattern correlation | Datadog Logs |
| 📊 **Metrics** | Anomaly detection | Datadog + Prometheus |
| 🚢 **Deploy** | Temporal correlation with deployments | Deploy history |
| 📖 **Runbook** | Match relevant runbooks | `data/runbooks/*.md` |
| 🔍 **RCA** | Root cause hypotheses + confidence scoring | All compiled evidence |
| ⏸️ **Human Gate** | `interrupt()` — pauses flow for approval | On-call engineer |
| 🛠️ **Remediation** | Rollback, restart, or escalate | K8s / CI-CD (mock) |

## 🚀 Quick Start

### 1. Installation

```bash
git clone https://github.com/lakchchayam/sre-oncall-copilot.git
cd sre-oncall-copilot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. Demo (Mock LLM, No API Key needed)

```bash
# Auto-remediate flow (high confidence scenario)
python main.py run --alert alert-payment-001

# Human-in-the-loop demo (interrupt + resume functionality)
python main.py demo-hitl

# List all available sample alerts
python main.py alerts
```

### 3. Start the API Server

```bash
python -m api.server
# Alternatively: uvicorn api.server:app --reload --port 8080
```

#### API Examples

**Ingest a new alert:**
```bash
curl -X POST http://localhost:8080/api/v1/alerts \
  -H "Content-Type: application/json" \
  -d '{"title":"High Error Rate","service":"payment-service","severity":"critical","description":"Error rate > 20%","metric":"error_rate","fired_at":"2026-07-11T10:58:00Z"}'
```

**Resume after Human-in-the-loop interrupt:**
```bash
curl -X POST http://localhost:8080/api/v1/incidents/{thread_id}/resume \
  -H "Content-Type: application/json" \
  -d '{"thread_id":"thread-abc","decision":"approve"}'
```

## 🧩 Langflow Integration

1. Install Langflow: `pip install langflow`
2. Navigate to **Langflow → Settings → Custom Components** and add path: `./langflow/`
3. Drag the **SRE On-Call Copilot** component into your flow
4. Pass the alert JSON to get the incident result

*For production-grade HITL capabilities, use the LangGraph API (`/api/v1/incidents/{thread_id}/resume`). Visual flows in Langflow do not fully support native interrupt/resume yet.*

## ⚙️ Configuration

Set these in your `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `mock` | `mock`, `openai`, or `anthropic` |
| `AUTO_REMEDIATE_THRESHOLD` | `0.85` | Min confidence score for auto-remediation |
| `DATADOG_API_KEY` | — | Live Datadog integration |
| `PROMETHEUS_URL` | `localhost:9090` | Live Prometheus endpoint |
| `PAGERDUTY_API_KEY` | — | Live PagerDuty escalation |

## 📁 Project Structure

```text
sre-oncall-copilot/
├── agents/           # Specialized agent nodes (Triage, RCA, etc.)
├── workflow/         # LangGraph StateGraph & state definitions
├── integrations/     # API hooks for Datadog, Prometheus, PagerDuty
├── tools/            # LLM factories and utilities
├── api/              # FastAPI webhook server
├── data/
│   ├── runbooks/     # Markdown operational runbooks
│   └── sample_alerts.json
├── langflow/         # Langflow custom component integration
├── main.py           # CLI application & demo runner
└── config.py         # Global configuration management
```

## 🌐 Real-World Production Mapping

| This Project Concept | Enterprise Production Equivalent |
|----------------------|-----------------------------------|
| Triage + Parallel Agents | Datadog Bits AI / PagerDuty AIOps Event Correlation |
| RCA with Confidence Scoring | Root Cause Analysis (RCA) ML Engines |
| `interrupt()` Human Gate | Jira / Slack On-call Approval Workflows |
| Auto Rollback/Restart | Runbook Automation Tools (Rundeck, Shoreline) |
| Escalate to PagerDuty | Opsgenie / PagerDuty Incident Creation |

## 📄 License

Distributed under the MIT License.
