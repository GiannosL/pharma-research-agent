from typing import Literal

from pydantic import BaseModel, Field


class ReactomeProtein(BaseModel):
    id: str
    database: Literal["ensembl", "uniprot"]
    related_pathways: list[str] = Field(default_factory=list)
    related_reactions: list[str] = Field(default_factory=list)


class ReactomePathway(BaseModel):
    id: str
    name: str | None = None
    url: str | None = None
    evidence: str | None = None
    species: str | None = None
    is_human_disease_pathway: bool = False
    related_proteins: list[str] = Field(default_factory=list)


class ReactomeReactionParticipant(BaseModel):
    protein_id: str
    role: Literal[
        "input",
        "output",
        "entityFunctionalStatus",
        "catalystActivity",
        "regulatedBy",
    ]


class ReactomeReaction(BaseModel):
    id: str
    participants: list[ReactomeReactionParticipant] = Field(default_factory=list)


class ReactomeNetwork(BaseModel):
    proteins: dict[str, ReactomeProtein]
    pathways: dict[str, ReactomePathway]
    reactions: dict[str, ReactomeReaction]
