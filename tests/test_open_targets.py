from tools.open_targets import get_relations
from schemas.biomedical import (
    Disease,
    Drug,
    DrugDiseaseRelationships,
    DrugTargetRelationships,
    EdgeDictionary,
    Target,
    TargetDiseaseRelationships,
)


def _relationships() -> EdgeDictionary:
    drug = Drug(id="drug-1")
    target = Target(id="target-1")
    disease = Disease(id="disease-1")

    return {
        "drug_target": DrugTargetRelationships(
            drugs=[drug],
            targets=[target],
            relationships=[(drug, target), (drug, target)],
            scores=["1", "2"],
        ),
        "drug_disease": DrugDiseaseRelationships(
            drugs=[drug],
            disease=[disease],
            relationships=[(drug, disease)],
            scores=["1"],
        ),
        "target_disease": TargetDiseaseRelationships(
            targets=[target],
            diseases=[disease],
            relationships=[(target, disease)],
            scores=[1.0],
        ),
    }


def test_get_relations_assigns_related_ids_for_each_node_type():
    relationships = _relationships()

    drug = get_relations(Drug(id="drug-1"), relationships)
    target = get_relations(Target(id="target-1"), relationships)
    disease = get_relations(Disease(id="disease-1"), relationships)

    assert drug.related_targets == ["target-1"]
    assert drug.related_diseases == ["disease-1"]
    assert target.related_drugs == ["drug-1"]
    assert target.related_diseases == ["disease-1"]
    assert disease.related_drugs == ["drug-1"]
    assert disease.related_targets == ["target-1"]


def test_get_relations_sets_empty_lists_when_node_has_no_matches():
    node = get_relations(Drug(id="unknown"), _relationships())

    assert node.related_targets == []
    assert node.related_diseases == []
