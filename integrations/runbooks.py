"""Runbook loader and matcher."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from config import get_settings


def _runbooks_dir() -> Path:
    return Path(get_settings().data_dir) / "runbooks"


def load_all_runbooks() -> list[dict[str, Any]]:
    directory = _runbooks_dir()
    runbooks = []
    if not directory.exists():
        return runbooks
    for path in sorted(directory.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        runbooks.append(
            {
                "id": path.stem,
                "title": _extract_title(content, path.stem),
                "content": content,
                "tags": _extract_tags(content),
            }
        )
    return runbooks


def _extract_title(content: str, fallback: str) -> str:
    for line in content.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback.replace("-", " ").title()


def _extract_tags(content: str) -> list[str]:
    tags = []
    for line in content.splitlines():
        if line.lower().startswith("tags:"):
            tags = [t.strip() for t in line.split(":", 1)[1].split(",")]
            break
    return tags


def match_runbooks(service: str, alert_title: str, metric: str = "") -> list[dict[str, Any]]:
    runbooks = load_all_runbooks()
    query = f"{service} {alert_title} {metric}".lower()
    scored = []
    for rb in runbooks:
        score = 0.0
        text = f"{rb['title']} {' '.join(rb['tags'])} {rb['content']}".lower()
        for token in query.split():
            if len(token) > 2 and token in text:
                score += 1.0
        if service.lower() in text:
            score += 2.0
        if score > 0:
            scored.append({**rb, "relevance_score": min(score / 5.0, 1.0)})
    scored.sort(key=lambda x: x["relevance_score"], reverse=True)
    return scored[:3]
