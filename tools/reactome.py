from pathlib import Path
from typing import Iterator, Literal

import duckdb

from schemas.reactome import (
    ReactomeNetwork,
    ReactomePathway,
    ReactomeProtein,
    ReactomeReaction,
    ReactomeReactionParticipant,
)


REACTOME_FILES = (
    "Ensembl2Reactome.txt",
    "HumanDiseasePathways.txt",
    "ProteinRoleReaction.txt",
    "UniProt2Reactome.txt",
)

ReactomeProteinRole = Literal[
    "input",
    "output",
    "entityFunctionalStatus",
    "catalystActivity",
    "regulatedBy",
]

PROTEIN_ROLE: dict[str, ReactomeProteinRole] = {
    "input": "input",
    "output": "output",
    "entityFunctionalStatus": "entityFunctionalStatus",
    "catalystActivity": "catalystActivity",
    "regulatedBy": "regulatedBy",
}


def get_network(reactome: Path) -> ReactomeNetwork:
    """Build a protein, pathway, and reaction network from Reactome TSV files."""
    files = {file_path.name: file_path for file_path in reactome.glob("*.txt")}
    missing_files = [name for name in REACTOME_FILES if name not in files]
    if missing_files:
        raise FileNotFoundError(
            f"Missing Reactome files in {reactome}: {', '.join(missing_files)}"
        )

    proteins: dict[str, ReactomeProtein] = {}
    pathways: dict[str, ReactomePathway] = {}
    reactions: dict[str, ReactomeReaction] = {}
    protein_pathways: dict[str, set[str]] = {}
    pathway_proteins: dict[str, set[str]] = {}
    protein_reactions: dict[str, set[str]] = {}
    reaction_participants: dict[str, set[tuple[str, ReactomeProteinRole]]] = {}

    with duckdb.connect() as con:
        for pathway_id, name in _read_tsv(con, files["HumanDiseasePathways.txt"]):
            pathways[pathway_id] = ReactomePathway(
                id=pathway_id,
                name=name,
                is_human_disease_pathway=True,
            )

        for file_name, database in (
            ("Ensembl2Reactome.txt", "ensembl"),
            ("UniProt2Reactome.txt", "uniprot"),
        ):
            for protein_id, pathway_id, url, name, evidence, species in _read_tsv(
                con, files[file_name]
            ):
                network_protein_id = f"{database}:{protein_id}"
                proteins.setdefault(
                    network_protein_id,
                    ReactomeProtein(id=network_protein_id, database=database),
                )
                pathway = pathways.get(pathway_id)
                if pathway is None:
                    pathways[pathway_id] = ReactomePathway(
                        id=pathway_id,
                        name=name,
                        url=url,
                        evidence=evidence,
                        species=species,
                    )
                else:
                    pathway.url = pathway.url or url
                    pathway.evidence = pathway.evidence or evidence
                    pathway.species = pathway.species or species
                    pathway.name = pathway.name or name

                protein_pathways.setdefault(network_protein_id, set()).add(pathway_id)
                pathway_proteins.setdefault(pathway_id, set()).add(network_protein_id)

        for protein_id, role, reaction_id in _read_tsv(
            con, files["ProteinRoleReaction.txt"]
        ):
            if role not in PROTEIN_ROLE:
                raise ValueError(f"Unknown Reactome protein role: {role}")

            network_protein_id = f"uniprot:{protein_id}"
            proteins.setdefault(
                network_protein_id,
                ReactomeProtein(id=network_protein_id, database="uniprot"),
            )
            reactions.setdefault(reaction_id, ReactomeReaction(id=reaction_id))
            protein_reactions.setdefault(network_protein_id, set()).add(reaction_id)
            reaction_participants.setdefault(reaction_id, set()).add(
                (network_protein_id, PROTEIN_ROLE[role])
            )

    for protein_id, related_pathways in protein_pathways.items():
        proteins[protein_id].related_pathways = sorted(related_pathways)
    for protein_id, related_reactions in protein_reactions.items():
        proteins[protein_id].related_reactions = sorted(related_reactions)
    for pathway_id, related_proteins in pathway_proteins.items():
        pathways[pathway_id].related_proteins = sorted(related_proteins)
    for reaction_id, participants in reaction_participants.items():
        reactions[reaction_id].participants = [
            ReactomeReactionParticipant(protein_id=protein_id, role=role)
            for protein_id, role in sorted(participants)
        ]

    return ReactomeNetwork(
        proteins=proteins,
        pathways=pathways,
        reactions=reactions,
    )


def _read_tsv(
    con: duckdb.DuckDBPyConnection,
    file_path: Path,
) -> Iterator[tuple[str, ...]]:
    """Read a headerless Reactome TSV in bounded batches."""
    cursor = con.execute(
        "SELECT * FROM read_csv(?, delim='\\t', header=false, all_varchar=true)",
        [str(file_path)],
    )
    while True:
        rows = cursor.fetchmany(10_000)
        if not rows:
            break
        yield from rows