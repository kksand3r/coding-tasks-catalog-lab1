"""Pydantic models and domain constants for the coding tasks catalog."""

from typing import Literal
from pydantic import BaseModel, Field, field_validator

ALLOWED_DIFFICULTIES = ("easy", "medium", "hard")
MIN_MINUTES = 5
MAX_MINUTES = 180


class ManualTaskCreate(BaseModel):
    """Request payload for creating a coding task manually."""

    title: str = Field(..., min_length=3, max_length=120)
    topic: str = Field(..., min_length=2, max_length=50)
    difficulty: Literal["easy", "medium", "hard"]
    estimated_minutes: int = Field(..., ge=MIN_MINUTES, le=MAX_MINUTES)

    @field_validator("title", "topic")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank")
        return cleaned


class CodingTask(ManualTaskCreate):
    """Stored coding task representation returned by the API."""

    id: str


class FromTextRequest(BaseModel):
    """Request payload for creating a coding task from short natural text."""

    text: str = Field(..., min_length=5, max_length=500)

    @field_validator("text")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("Text must contain at least 5 non-whitespace characters")
        return cleaned


class FromTextCreatedResponse(BaseModel):
    """Successful response when an AI proposal passes validation and is saved."""

    status: Literal["created"] = "created"
    task: CodingTask


class RejectionResponse(BaseModel):
    """Structured rejection response when a task is not created."""

    status: str
    reason: str
    saved: bool = False
