"""AI component abstraction supporting deterministic mock and unavailable modes."""

import os
from typing import Any


class AIUnavailableError(RuntimeError):
    """Raised when the configured AI provider cannot be reached."""


_MOCK_RESPONSES: dict[str, dict[str, Any]] = {
    "Задача 'Бінарний пошук', тема алгоритми, складність easy, час 15 хв.": {
        "status": "proposal",
        "proposal": {
            "title": "Бінарний пошук",
            "topic": "алгоритми",
            "difficulty": "easy",
            "estimated_minutes": 15,
        },
    },
    "Легенька задачка на пів години про сортування масивів: 'Сортування бульбашкою'.": {
        "status": "proposal",
        "proposal": {
            "title": "Сортування бульбашкою",
            "topic": "алгоритми",
            "difficulty": "easy",
            "estimated_minutes": 30,
        },
    },
    "Додай задачу про бінарне дерево пошуку.": {
        "status": "needs_clarification",
        "reason": "Не вказано складність і орієнтовний час виконання",
    },
    "Задача 'Хеш-таблиця', тема структури даних, складність medium, час 25 хв.": {
        "status": "proposal",
        "proposal": {
            "title": "Хеш-таблиця",
            "topic": "структури даних",
            "difficulty": "medium",
            "estimated_minutes": 52,  # Intentional semantic mismatch (25 vs 52)
        },
    },
    "Задача 'Швидке сортування', тема алгоритми, складність medium, час 35 хв.": {
        "status": "proposal",
        "proposal": {
            "title": "Швидке сортування",
            "topic": "алгоритми",
            "difficulty": "extreme",  # Intentional schema error
            "estimated_minutes": 35,
        },
    },
}


def propose_task_from_text(text: str) -> dict[str, Any]:
    """Return a structured task proposal or clarification request for the given text."""
    mode = os.getenv("AI_PROVIDER_MODE", "mock").strip().lower()
    if mode == "unavailable":
        raise AIUnavailableError("AI-компонент тимчасово недоступний (імітація збою)")
    if mode == "live":
        raise AIUnavailableError("Живий провайдер LLM не налаштований у цьому середовищі")
    if mode != "mock":
        raise AIUnavailableError(f"Невідомий режим AI_PROVIDER_MODE={mode}")

    if text in _MOCK_RESPONSES:
        return _MOCK_RESPONSES[text]

    return {
        "status": "needs_clarification",
        "reason": "Потрібне уточнення: повідомлення не містить достатньо даних для автоматичного розбору",
    }
