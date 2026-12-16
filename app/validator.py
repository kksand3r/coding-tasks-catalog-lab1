"""Two-stage validator (schema + semantic consistency) for AI proposals."""

import re
from dataclasses import dataclass
from typing import Any

from app.models import ALLOWED_DIFFICULTIES, MAX_MINUTES, MIN_MINUTES, ManualTaskCreate


@dataclass(frozen=True)
class ValidationOutcome:
    """Result of validating an AI provider response."""

    status: str  # "accepted" | "needs_clarification" | "rejected_schema" | "rejected_semantic"
    reason: str
    task_payload: ManualTaskCreate | None = None


def validate_ai_proposal(source_text: str, raw_response: dict[str, Any]) -> ValidationOutcome:
    """Validate structure and semantic consistency of an AI proposal against source text."""
    if not isinstance(raw_response, dict):
        return ValidationOutcome("rejected_schema", "AI response must be a JSON object")

    if raw_response.get("status") == "needs_clarification":
        reason = str(raw_response.get("reason") or "Недостатньо або неоднозначні дані")
        return ValidationOutcome("needs_clarification", reason)

    proposal = raw_response.get("proposal")
    if not isinstance(proposal, dict):
        return ValidationOutcome("rejected_schema", "Відсутній об'єкт proposal у відповіді моделі")

    required_fields = {"title", "topic", "difficulty", "estimated_minutes"}
    if not required_fields.issubset(proposal.keys()):
        return ValidationOutcome("rejected_schema", "У пропозиції відсутні обов'язкові поля")

    title = proposal["title"]
    topic = proposal["topic"]
    difficulty = proposal["difficulty"]
    minutes = proposal["estimated_minutes"]

    if not isinstance(title, str) or not (3 <= len(title.strip()) <= 120):
        return ValidationOutcome("rejected_schema", "Поле title має бути рядком від 3 до 120 символів")
    if not isinstance(topic, str) or not (2 <= len(topic.strip()) <= 50):
        return ValidationOutcome("rejected_schema", "Поле topic має бути рядком від 2 до 50 символів")
    if difficulty not in ALLOWED_DIFFICULTIES:
        return ValidationOutcome("rejected_schema", f"Неприпустима складність: {difficulty}")
    if not isinstance(minutes, int) or isinstance(minutes, bool) or not (MIN_MINUTES <= minutes <= MAX_MINUTES):
        return ValidationOutcome("rejected_schema", f"Поле estimated_minutes має бути цілим числом {MIN_MINUTES}..{MAX_MINUTES}")

    # Semantic consistency checks against explicit values in source_text
    explicit_time = re.search(r"(?<!-)\b(\d+)\s*хв\b", source_text, re.IGNORECASE)
    if explicit_time and int(explicit_time.group(1)) != minutes:
        return ValidationOutcome(
            "rejected_semantic",
            f"Розбіжність часу: у тексті вказано {explicit_time.group(1)} хв, модель запропонувала {minutes}",
        )

    explicit_diff = re.search(r"\b(easy|medium|hard)\b", source_text, re.IGNORECASE)
    if explicit_diff and explicit_diff.group(1).lower() != difficulty:
        return ValidationOutcome(
            "rejected_semantic",
            f"Розбіжність складності: у тексті вказано {explicit_diff.group(1).lower()}, модель запропонувала {difficulty}",
        )

    validated = ManualTaskCreate(
        title=title.strip(),
        topic=topic.strip(),
        difficulty=difficulty,
        estimated_minutes=minutes,
    )
    return ValidationOutcome("accepted", "OK", validated)
