import pytest

from tools.reactome import get_network


def _write_reactome_files(directory):
    (directory / "Ensembl2Reactome.txt").write_text(
        "ENSG0001\tR-HSA-1\thttps://reactome.org/R-HSA-1\tPathway one\tIEA\tHomo sapiens\n",
        encoding="utf-8",
    )
    (directory / "HumanDiseasePathways.txt").write_text(
        "R-HSA-1\tDisease pathway one\n",
        encoding="utf-8",
    )
    (directory / "ProteinRoleReaction.txt").write_text(
        "P00001\tinput\tR-HSA-REACTION-1\n"
        "P00002\toutput\tR-HSA-REACTION-1\n"
        "P00003\tcatalystActivity\tR-HSA-REACTION-1\n",
        encoding="utf-8",
    )
    (directory / "UniProt2Reactome.txt").write_text(
        "P00001\tR-HSA-1\thttps://reactome.org/R-HSA-1\tPathway one\tIEA\tHomo sapiens\n",
        encoding="utf-8",
    )


def test_get_network_builds_reactome_entities_and_relationships(tmp_path):
    _write_reactome_files(tmp_path)

    network = get_network(tmp_path)

    assert network.proteins["ensembl:ENSG0001"].related_pathways == ["R-HSA-1"]
    assert network.proteins["uniprot:P00001"].related_pathways == ["R-HSA-1"]
    assert network.proteins["uniprot:P00001"].related_reactions == ["R-HSA-REACTION-1"]
    assert network.pathways["R-HSA-1"].is_human_disease_pathway
    assert network.pathways["R-HSA-1"].related_proteins == [
        "ensembl:ENSG0001",
        "uniprot:P00001",
    ]
    assert {
        (participant.protein_id, participant.role)
        for participant in network.reactions["R-HSA-REACTION-1"].participants
    } == {
        ("uniprot:P00001", "input"),
        ("uniprot:P00002", "output"),
        ("uniprot:P00003", "catalystActivity"),
    }


def test_get_network_reports_missing_reactome_files(tmp_path):
    with pytest.raises(FileNotFoundError, match="Ensembl2Reactome.txt"):
        get_network(tmp_path)
