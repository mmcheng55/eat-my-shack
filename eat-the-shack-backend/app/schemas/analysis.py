from typing import Any
from uuid import UUID
from pydantic import BaseModel, Field


class ProblematicNodesResponse(BaseModel):
    recent_node: str | None = None
    connected_wrong_nodes: list[str] = Field(default_factory=list)
    connection_paths: list[dict[str, Any]] = Field(default_factory=list)
    suggested_review_path: list[dict[str, Any]] = Field(default_factory=list)
    cluster_stats: dict[str, Any] = Field(default_factory=dict)


class ScopeNodesResponse(BaseModel):
    course_id: UUID
    scope_nodes: list[str] = Field(default_factory=list)


class QuizQuestion(BaseModel):
    question: str
    options: list[str] | None = None
    answer: str | None = None
    explanation: str | None = None


class QuizRequest(BaseModel):
    num_questions: int = 5
    difficulty: str | None = None
    # Placeholder: attach any extra context the frontend wants to feed into quiz generation
    additional_context: dict[str, Any] | None = None


class QuizResponse(BaseModel):
    course_id: UUID
    questions: list[QuizQuestion]

