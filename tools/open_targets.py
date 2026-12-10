import duckdb
import pandas as pd
from pathlib import Path
from schemas.biomedical import (
    Drug, 
    Target, 
    Disease, 
    EdgeDictionary,
    DrugTargetRelationships, 
    DrugDiseaseRelationships, 
    TargetDiseaseRelationships,
)

OPEN_TARGET_RELATIONSHIPS = {
    "target_disease": "association_overall_direct_target_disease",
    "drug_disease": "clinical_indication_drug_disease",
    "drug_target": "clinical_target_drug_target",
}


def get_entities(open_targets: Path) -> dict[str, list[Drug | Target | Disease]]:
    """Extract unique drug, target, and disease entities from Open Targets data."""
    files = _find_files(directory_name=open_targets)
    entities: dict[str, list[Drug | Target | Disease]] = {}

    with duckdb.connect() as con:
        for entity_type, (entity_model, sources) in OPEN_TARGET_ENTITY_SOURCES.items():
            entity_ids = set()
            source_found = False

            for dataset, column in sources:
                parquet_files = files.get(dataset, [])
                if not parquet_files:
                    continue

                source_found = True
                results = con.execute(
                    f"""
                    SELECT DISTINCT {column}
                    FROM read_parquet(?)
                    WHERE {column} IS NOT NULL
                    """,
                    [parquet_files],
                ).fetchall()
                entity_ids.update(result[0] for result in results)

            if not source_found:
                raise FileNotFoundError(
                    f"No Parquet files found for {entity_type} entities in {open_targets}"
                )

            entities[entity_type] = [
                entity_model(id=entity_id) for entity_id in sorted(entity_ids)
            ]

    return entities


def get_relationships(open_targets: Path) -> EdgeDictionary:
    """ Construct edge lists for all Open Targets relationship types. """
    #
    columns = {
        "target_disease": "targetId, diseaseId, associationScore",
        "drug_disease": "drugId, diseaseId, maxClinicalStage",
        "drug_target": "drugId, targetId, maxClinicalStage",
    }
    #
    files = _find_files(directory_name=open_targets)

    #
    relationships = {}
    with duckdb.connect() as con:
        #
        for relationship, dataset in OPEN_TARGET_RELATIONSHIPS.items():
            my_files = files[dataset]

            results = con.execute(
                f"""
                SELECT DISTINCT {columns[relationship]}
                FROM read_parquet(?)
                """,
                [my_files]
            ).fetchall()

            # Target - Disease
            if relationship == "target_disease":

                targets = {tid: Target(id=tid) for tid, _, _ in results}
                diseases = {did: Disease(id=did) for _, did, _ in results}

                relationships[relationship] = TargetDiseaseRelationships(
                    targets=list(targets.values()),
                    diseases=list(diseases.values()),
                    relationships=[(targets[tid], diseases[did]) for tid, did, _ in results],
                    scores=[score for _, _, score in results]
                )

            # Drug - Disease
            elif relationship == "drug_disease":

                drugs = {did: Drug(id=did) for did, _, _ in results}
                diseases = {did: Disease(id=did) for _, did, _ in results}

                relationships[relationship] = DrugDiseaseRelationships(
                    drugs=list(drugs.values()),
                    disease=list(diseases.values()),
                    relationships=[(drugs[drug_id], diseases[disease_id]) for drug_id, disease_id, _ in results],
                    scores=[score for _, _, score in results]
                )

            # Drug - Target
            elif relationship == "drug_target":

                drugs = {did: Drug(id=did) for did, _, _ in results}
                targets = {tid: Target(id=tid) for _, tid, _ in results}

                relationships[relationship] = DrugTargetRelationships(
                    drugs=list(drugs.values()),
                    targets=list(targets.values()),
                    relationships=[(drugs[did], targets[tid]) for did, tid, _ in results],
                    scores=[score for _, _, score in results]
                )

    return relationships


def get_relations(node: Drug | Target | Disease, relationships: EdgeDictionary) -> Drug | Target | Disease:
    """Assign the node's related entity IDs and return the updated node."""
    if isinstance(node, Drug):
        node.related_targets = list(dict.fromkeys(
            target.id
            for drug, target in relationships["drug_target"].relationships
            if drug.id == node.id
        ))
        node.related_diseases = list(dict.fromkeys(
            disease.id
            for drug, disease in relationships["drug_disease"].relationships
            if drug.id == node.id
        ))
    elif isinstance(node, Target):
        node.related_drugs = list(dict.fromkeys(
            drug.id
            for drug, target in relationships["drug_target"].relationships
            if target.id == node.id
        ))
        node.related_diseases = list(dict.fromkeys(
            disease.id
            for target, disease in relationships["target_disease"].relationships
            if target.id == node.id
        ))
    else:
        node.related_drugs = list(dict.fromkeys(
            drug.id
            for drug, disease in relationships["drug_disease"].relationships
            if disease.id == node.id
        ))
        node.related_targets = list(dict.fromkeys(
            target.id
            for target, disease in relationships["target_disease"].relationships
            if disease.id == node.id
        ))

    return node


def _find_files(directory_name: Path) -> dict[str, list[str]]:
    """ Return Parquet file paths grouped by their dataset subdirectory. """
    #
    files_by_dataset = {}
    for subdirectory in sorted(directory_name.iterdir()):
        #
        if not subdirectory.is_dir():
            continue
        #
        parquet_files = sorted(
            file_path for file_path in subdirectory.rglob("*.parquet") if file_path.is_file()
        )
        files_by_dataset[subdirectory.name] = [str(file_path) for file_path in parquet_files]

    return files_by_dataset
