from pydantic import BaseModel


class Disease(BaseModel):
    id: str
    related_drugs: list[str] | None = None
    related_targets: list[str] | None = None


class Target(BaseModel):
    id: str
    related_drugs: list[str] | None = None
    related_diseases: list[str] | None = None


class Drug(BaseModel):
    id: str
    related_targets: list[str] | None = None
    related_diseases: list[str] | None = None


class Relationships(BaseModel):
    def __len__(self) -> int:
        return len(self.relationships)


class DrugTargetRelationships(Relationships):
    drugs: list[Drug] # unique drugs
    targets: list[Target] # unique targets
    relationships: list[tuple[Drug, Target]]
    scores: list[str] # APPROVAL


class DrugDiseaseRelationships(Relationships):
    drugs: list[Drug] # unique drugs
    disease: list[Disease] # unique diseases
    relationships: list[tuple[Drug, Disease]]
    scores: list[str] # APPROVAL


class TargetDiseaseRelationships(Relationships):
    targets: list[Target] # unique targets
    diseases: list[Disease] # unique diseases
    relationships: list[tuple[Target, Disease]]
    scores: list[float]


type EdgeDictionary = dict[str, DrugTargetRelationships | DrugDiseaseRelationships | TargetDiseaseRelationships]
