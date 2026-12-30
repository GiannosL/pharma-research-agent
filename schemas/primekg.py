import networkx as nx
from pydantic import BaseModel, ConfigDict


class PrimeKG(BaseModel):
    #
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)
    #
    node_dictionary: dict[str, list[str]]
    edge_dictionary: dict[str, list[tuple[str, str]]]
    #
    node_types: list[str]
    nodes_per_type: dict[str, int]
    #
    edge_types: list[str]
    edges_per_type: dict[str, int]
    #
    graph: nx.MultiGraph
