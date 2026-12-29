from enum import Enum
import networkx as nx
from functools import cached_property
from pydantic import BaseModel, Field, ConfigDict


class NodeType(str, Enum):
    DRUG = "drug"
    DISEASE = "disease"
    GENE_PROTEIN = "gene/protein"
    PATHWAY = "pathway"
    PHENOTYPE = "effect/phenotype"
    BIOLOGICAL_PROCESS = "biological_process"
    MOLECULAR_FUNCTION = "molecular_function"
    CELLULAR_COMPONENT = "cellular_component"
    ANATOMY = "anatomy"
    EXPOSURE = "exposure"


class RelationType(str, Enum):

    # Drug relationships
    INDICATION = "indication"
    CONTRAINDICATION = "contraindication"
    OFF_LABEL_USE = "off_label_use"
    DRUG_DRUG = "drug_drug"
    DRUG_PROTEIN = "drug_protein"
    DRUG_EFFECT = "drug_effect"

    # Disease relationships
    DISEASE_DISEASE = "disease_disease"
    DISEASE_PROTEIN = "disease_protein"
    DISEASE_PHENOTYPE_POSITIVE = "disease_phenotype_positive"
    DISEASE_PHENOTYPE_NEGATIVE = "disease_phenotype_negative"

    # Protein relationships
    PROTEIN_PROTEIN = "protein_protein"

    # Pathway relationships
    PATHWAY_PATHWAY = "pathway_pathway"
    PATHWAY_PROTEIN = "pathway_protein"

    # Biological process relationships
    BIOPROCESS_BIOPROCESS = "bioprocess_bioprocess"
    BIOPROCESS_PROTEIN = "bioprocess_protein"

    # Molecular function relationships
    MOLFUNC_MOLFUNC = "molfunc_molfunc"
    MOLFUNC_PROTEIN = "molfunc_protein"

    # Cellular component relationships
    CELLCOMP_CELLCOMP = "cellcomp_cellcomp"
    CELLCOMP_PROTEIN = "cellcomp_protein"

    # Phenotype relationships
    PHENOTYPE_PHENOTYPE = "phenotype_phenotype"
    PHENOTYPE_PROTEIN = "phenotype_protein"

    # Anatomy relationships
    ANATOMY_ANATOMY = "anatomy_anatomy"
    ANATOMY_PROTEIN_PRESENT = "anatomy_protein_present"
    ANATOMY_PROTEIN_ABSENT = "anatomy_protein_absent"

    # Exposure relationships
    EXPOSURE_EXPOSURE = "exposure_exposure"
    EXPOSURE_DISEASE = "exposure_disease"
    EXPOSURE_PROTEIN = "exposure_protein"
    EXPOSURE_BIOPROCESS = "exposure_bioprocess"
    EXPOSURE_CELLCOMP = "exposure_cellcomp"
    EXPOSURE_MOLFUNC = "exposure_molfunc"


class DrugFeatures(BaseModel):
    """
    Supplementary pharmacological and chemical information.

    Corresponds to drug_features.csv.
    """

    node_index: int = Field(ge=0)

    # General information
    description: str | None = None
    indication: str | None = None
    state: str | None = None

    # Pharmacological information
    mechanism_of_action: str | None = None
    pharmacodynamics: str | None = None
    half_life: str | None = None
    protein_binding: str | None = None

    # Drug classification
    atc_1: str | None = None
    atc_2: str | None = None
    atc_3: str | None = None
    atc_4: str | None = None
    category: str | None = None
    group: str | None = None

    # Biological information
    pathway: str | None = None

    # Chemical information
    molecular_weight: str | None = None
    tpsa: str | None = None
    clogp: str | None = None


class DiseaseFeatures(BaseModel):
    """
    Supplementary clinical and biological disease information.

    Corresponds to disease_features.csv.
    """

    node_index: int = Field(ge=0)

    # Disease identification
    mondo_id: str | None = None
    mondo_name: str | None = None

    # PrimeKG disease grouping
    group_id_bert: str | None = None
    group_name_bert: str | None = None

    # MONDO and UMLS
    mondo_definition: str | None = None
    umls_description: str | None = None

    # Orphanet
    orphanet_definition: str | None = None
    orphanet_prevalence: str | None = None
    orphanet_epidemiology: str | None = None
    orphanet_clinical_description: str | None = None
    orphanet_management_and_treatment: str | None = None

    # Mayo Clinic
    mayo_symptoms: str | None = None
    mayo_causes: str | None = None
    mayo_risk_factors: str | None = None
    mayo_complications: str | None = None
    mayo_prevention: str | None = None
    mayo_see_doc: str | None = None


class Node(BaseModel):
    """
    Representation of a biomedical entity in PrimeKG.
    """
    model_config = ConfigDict(frozen=True)

    node_id: str
    node_type: NodeType
    node_name: str
    node_source: str

    def __str__(self) -> str:
        return f"{self.node_name} [{self.node_type.value}] ({self.node_source}:{self.node_id})"
    

class Edge(BaseModel):
    """ A relationship between two biomedical entities. """
    source: Node
    target: Node

    relation: RelationType
    display_relation: str

    knowledge_source: str = "PrimeKG"
    
    @property
    def edge_key(self) -> tuple:
        return self.source, self.relation, self.target

    def __str__(self) -> str:
        return f"{self.source.node_name}--{self.relation.value}--{self.target.node_name}"


class Graph(BaseModel):
    """
    An ordered sequence of connected biomedical entities.
    """
    nodes: list[Node] = Field(default_factory=list)
    edges: list[Edge] = Field(default_factory=list)

    @property
    def node_count(self) -> int:
        return len(self.nodes)

    @property
    def edge_count(self) -> int:
        return len(self.edges)

    @cached_property
    def networkx_format(self) -> nx.Graph:
        graph = nx.Graph()
        graph.add_nodes_from(self.nodes)
        graph.add_edges_from(
            (
                edge.source,
                edge.target,
                {
                    "relation": edge.relation,
                    "display_relation": edge.display_relation,
                    "knowledge_source": edge.knowledge_source,
                },
            )
            for edge in self.edges
        )
        return graph

    def count_nodes_of_type(self, node_type: NodeType) -> int:
        return len(self.nodes_of_type(node_type=node_type))

    def nodes_of_type(self, node_type: NodeType) -> list[Node]:
        typed_nodes = []
        for n in self.nodes:
            if n.node_type == node_type:
                typed_nodes.append(n)

        return typed_nodes

    def get_node(self, id: int) -> Node:
        #
        if id > len(self.nodes):
            raise ValueError("ID higher than then number of nodes")

        return self.nodes[id]

    def search_nodes(self, name: str, node_type: NodeType | None = None, limit:int=20) -> list[Node]:
        #
        query = name.strip().casefold()

        if not query or limit <= 0:
            return []

        results = []

        for node in self.nodes:

            if node_type is not None:
                if node.node_type != node_type:
                    continue

            if query in node.node_name.casefold():
                results.append(node)

        results.sort(key=lambda n: (n.node_name.casefold() != query, n.node_name))

        return results[:limit]

    def get_edges(self, node_name: str, relation: RelationType | None = None, display_relation: str | None = None, limit: int = 100) -> list[Edge]:

        results = []

        if limit <= 0:
            return results

        for edge in self.edges:

            if node_name not in (edge.source.node_name, edge.target.node_name):
                continue

            if relation is not None:
                if edge.relation != relation:
                    continue

            if display_relation is not None:
                if edge.display_relation != display_relation:
                    continue

            results.append(edge)

            if len(results) >= limit:
                break

        return results

    def get_edges_between(self, src_name: str, tgt_name: str) -> list[Edge]:
        common_edges = []
        for edge in self.edges:
            if (
                edge.source.node_name == src_name
                and edge.target.node_name == tgt_name
            ) or (
                edge.source.node_name == tgt_name
                and edge.target.node_name == src_name
            ):
                common_edges.append(edge)

        return common_edges
