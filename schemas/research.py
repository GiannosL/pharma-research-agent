from typing import Literal
from pydantic import BaseModel, Field


class ResearchStep(BaseModel):
    step_id: int
    objective: str
    expected_evidence: str
    dependencies: list[int] = Field(default_factory=list)

    status: Literal["pending", "in_progress", "completed", "failed"] = "pending"


class ResearchPlan(BaseModel):
    research_question: str
    steps: list[ResearchStep]
    completion_criteria: list[str]


class Evidence(BaseModel):
    evidence_id: str

    source: str
    source_identifier: str
    source_url: str | None = None

    finding: str

    evidence_type: Literal["knowledge_graph", "publication", "clinical_trial", "bioactivity", "computational"]

    research_step_id: int
    entity_ids: list[str] = Field(default_factory=list)
