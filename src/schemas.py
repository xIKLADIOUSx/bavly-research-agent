"""A small structured-output experiment; research schemas come in Phase 3."""

from pydantic import BaseModel, Field


class LearningSummary(BaseModel):
    """A validated explanation of a learning topic."""

    topic: str = Field(min_length=1, description="The concept being explained")
    explanation: str = Field(min_length=1, description="A short plain-language explanation")
    key_points: list[str] = Field(min_length=1, max_length=5, description="One to five key points")
