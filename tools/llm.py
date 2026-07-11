"""LLM factory with mock fallback for demos without API keys."""

from __future__ import annotations

import json
import re
from typing import Any

from config import get_settings


class MockLLM:
    """Deterministic mock LLM for demo mode."""

    def invoke(self, messages: list[Any]) -> Any:
        content = messages[-1].content if hasattr(messages[-1], "content") else str(messages[-1])
        return _MockResponse(_mock_response(content))


class _MockResponse:
    def __init__(self, content: str):
        self.content = content


def get_llm():
    settings = get_settings()
    if settings.llm_provider == "openai" and settings.openai_api_key:
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=settings.openai_model, temperature=0)
    if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(model=settings.anthropic_model, temperature=0)
    return MockLLM()


def _mock_response(prompt: str) -> str:
    prompt_lower = prompt.lower()

    # RCA must be checked before triage — RCA prompt contains "Triage:" label
    if "root cause" in prompt_lower or "hypothesis" in prompt_lower or "hypotheses" in prompt_lower:
        service = "payment-service"
        if '"service"' in prompt:
            import re
            match = re.search(r'"service"\s*:\s*"([^"]+)"', prompt)
            if match:
                service = match.group(1)

        return json.dumps(
            {
                "hypotheses": [
                    {
                        "hypothesis": f"Recent deploy caused resource exhaustion on {service}",
                        "confidence": 0.88 if service == "payment-service" else 0.55,
                        "supporting_evidence": [
                            "Error logs correlate with deploy timing",
                            "Metrics show anomalies on primary signals",
                        ],
                        "contradicting_evidence": [],
                        "recommended_action": f"Rollback {service} to previous stable version",
                        "action_type": "rollback" if service == "payment-service" else "investigate",
                    },
                ]
            }
        )

    if "triage agent" in prompt_lower or ("classify" in prompt_lower and "alert" in prompt_lower):
        return json.dumps(
            {
                "summary": "Payment service experiencing elevated error rates correlated with recent deploy",
                "priority": "P1",
            }
        )

    return json.dumps({"result": "analysis complete"})


def parse_json_from_llm(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group())
        return {"raw": text}
