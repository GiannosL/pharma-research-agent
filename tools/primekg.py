import math
import pickle
import pandas as pd
import networkx as nx
from pathlib import Path
from itertools import chain, islice

from schemas.primekg import PrimeKG


class PrimeKGTools:
    def __init__(self, graph: PrimeKG):
        # PrimeKG object
        self._graph = graph
        # maximum limit for lists returned by the tools
        self._max_result_limit = 100

        ## pathway scoring
        # relationship-type -based node specificity
        self._node_specificities = _get_relationship_based_node_specificity(
            graph=graph.graph, 
            relations=graph.edge_types,
            )
        #
        self._alpha = 0.5
        self._beta = 1.0
        self._gamma = 0.5

    def search_nodes(self, name: str, node_type: str = "", limit: int = 20) -> dict:
        """
        Search PrimeKG for biomedical entities.

        Args:
            name: Name or partial name of an entity.
            node_type: Entity type, such as drug,
                disease, gene/protein or pathway.
                Leave empty to search all types.
            limit: Maximum number of returned entities.
        """
        # maximum results returned
        limit = max(1, min(limit, self._max_result_limit))

        query = name.strip().casefold()
        if not query:
            return {"truncated": False, "nodes": []}

        type_filter = node_type.strip().casefold()
        results = [
            {"node_type": current_node_type, "node_name": node_name}
            for current_node_type, node_names in self._graph.node_dictionary.items()
            if not type_filter or current_node_type.casefold() == type_filter
            for node_name in node_names
            if query in node_name.casefold()
        ]
        results.sort(
            key=lambda node: (
                node["node_name"].casefold() != query,
                node["node_name"].casefold(),
            )
        )

        res_dict = {"truncated": len(results) > limit, "nodes": results[:limit]}

        return res_dict

    def get_edges(self, node_name: str, relation: str = "", display_relation: str = "", limit: int = 20) -> dict:
        """Retrieve edges connected to a node in PrimeKG.

        Args:
            node_name: Exact entity name to search for.
            relation: Relationship type; leave empty to include all types.
            display_relation: Not available in the current PrimeKG data model.
            limit: Maximum number of returned relationships.
        """
        limit = max(1, min(limit, self._max_result_limit))

        query = node_name.strip().casefold()
        if not query:
            return {"truncated": False, "edges": []}

        if display_relation.strip():
            raise ValueError("Filtering by display_relation is unavailable; PrimeKG stores relation only.")

        relation_filter = relation.strip().casefold()
        results = [
            {"source": source, "target": target, "relation": edge_type}
            for edge_type, edge_pairs in self._graph.edge_dictionary.items()
            if not relation_filter or edge_type.casefold() == relation_filter
            for source, target in edge_pairs
            if query in (source.casefold(), target.casefold())
        ]
        results.sort(
            key=lambda edge: (edge["relation"].casefold(), edge["source"].casefold(), edge["target"].casefold())
        )

        return {
            "truncated": len(results) > limit,
            "edges": results[:limit],
        }

    def get_edges_between(self, src_name: str, tgt_name: str, limit: int = 20) -> dict:
        """Retrieve direct relationships between two PrimeKG entities.

        Args:
            src_name: Name of the first entity.
            tgt_name: Name of the second entity.
            limit: Maximum number of returned relationships.
        """
        limit = max(1, min(limit, self._max_result_limit))
        #
        source_query = src_name.strip().casefold()
        target_query = tgt_name.strip().casefold()
        if not source_query or not target_query:
            return {"truncated": False, "edges": []}
       # 
        results = [
            {"source": source, "target": target, "relation": edge_type}
            for edge_type, edge_pairs in self._graph.edge_dictionary.items()
            for source, target in edge_pairs
            if (source.casefold() == source_query and target.casefold() == target_query)
            or (source.casefold() == target_query and target.casefold() == source_query)
        ]
        results.sort(
            key=lambda edge: (
                edge["relation"].casefold(),
                edge["source"].casefold(),
                edge["target"].casefold(),
            )
        )

        return {"truncated": len(results) > limit, "edges": results[:limit],}

    def get_pathways_between(self, src_name: str, tgt_name: str, limit: int = 20) -> dict:
        """
        Retrieve the shortest paths between entities matching the given names.

        Args:
            src_name: Name or partial name of the starting entity.
            tgt_name: Name or partial name of the target entity.
            limit: Maximum number of shortest paths to return.

        Returns:
            { 
            "truncated": True | False,
            "paths": [[(src, rel, tgt), (tgt, rel', tgt'), ...], ...]
            }
        """
        limit = max(1, min(limit, self._max_result_limit))
        source_results = self.search_nodes(name=src_name, limit=20)
        target_results = self.search_nodes(name=tgt_name, limit=20)

        if not source_results["nodes"]:
            raise ValueError(f"No nodes found matching '{src_name}'")
        if not target_results["nodes"]:
            raise ValueError(f"No nodes found matching '{tgt_name}'")

        source_nodes = {node["node_name"] for node in source_results["nodes"]}
        target_nodes = {node["node_name"] for node in target_results["nodes"]}
        network = nx.Graph(self._graph.graph)
        paths = []
        seen_paths = set()
        for source in source_nodes:
            for target in target_nodes:
                if source == target or not nx.has_path(network, source, target):
                    continue

                for path in islice(nx.shortest_simple_paths(network, source, target), limit + 1):
                    path = tuple(path)
                    path_key = min(path, tuple(reversed(path)))
                    if path_key not in seen_paths:
                        seen_paths.add(path_key)
                        paths.append(path)

        paths.sort(
            key=lambda path: (len(path), tuple(node.casefold() for node in path), path)
        )

        # add relationship type and create triplets
        ranked_paths = []
        for my_path in paths:
            my_triplet = []
            path_cost = 0.0
            
            for src, tgt in zip(my_path[:-1], my_path[1:]):
                features = network.get_edge_data(src, tgt)
                rel = features["relation"]
                #
                my_triplet.append((src, rel, tgt))
                # accumulate edge costs
                path_cost += self._calculate_edge_cost(src, tgt, rel)

            # calculate pathway relevance
            relevance = 1 / (1 + path_cost)
            #
            ranked_paths.append({"path": my_triplet, "cost": path_cost, "relevance": relevance})

        # sort pathways by descending relevance
        ranked_paths.sort(key=lambda path: path["relevance"], reverse=True)

        return {
            "truncated": (source_results["truncated"] or target_results["truncated"] or len(paths) > limit),
            "paths": ranked_paths[:limit],
            }
    
    def get_common_entities(self, src_name: str, tgt_name: str, limit: int = 20) -> dict:
        """
        Find entities directly connected to matches for both names.

        Args:
            src_name: Name or partial name of the source entity.
            tgt_name: Name or partial name of the target entity.
            limit: Maximum number of common entities to return.
        """
        limit = max(1, min(limit, self._max_result_limit))
        source_results = self.search_nodes(name=src_name, limit=20)
        target_results = self.search_nodes(name=tgt_name, limit=20)

        if not source_results["nodes"]:
            raise ValueError(f"No nodes found matching '{src_name}'")
        if not target_results["nodes"]:
            raise ValueError(f"No nodes found matching '{tgt_name}'")

        source_nodes = {node["node_name"] for node in source_results["nodes"]}
        target_nodes = {node["node_name"] for node in target_results["nodes"]}
        network = nx.Graph(self._graph.graph)
        common_entities = {
            entity
            for source in source_nodes
            for target in target_nodes
            if source != target
            for entity in nx.common_neighbors(network, source, target)
        }
        results = sorted(common_entities, key=lambda node: (node.casefold(), node))

        return {
            "truncated": (source_results["truncated"] or target_results["truncated"] or len(results) > limit),
            "common_entities": results[:limit],
        }

    def get_tools(self) -> list:
        """
        Return the tools available to the research agent.
        """

        return [
            self.search_nodes,
            self.get_edges,
            #self.get_edges_between,
            self.get_pathways_between,
            self.get_common_entities,
        ]

    def _calculate_edge_cost(self, src: str, tgt: str, rel: str) -> float:

        relation_weight = 0.5

        source_specificity = self._node_specificities[rel][src]
        target_specificity = self._node_specificities[rel][tgt]

        edge_specificity = (source_specificity + target_specificity) / 2

        cost = self._alpha + self._beta * (1 - relation_weight) + self._gamma * (1 - edge_specificity)

        return cost

def get_primekg(
        file_path: str, 
        graph_path: str, 
        allowed_types: set[str] = {"gene/protein", "drug", "effect/phenotype", "disease"},
        ) -> PrimeKG:
    # convert file to path object
    graph_path = Path(graph_path).resolve()
    # if Graph object already exists for PrimeKG load it and return it
    if graph_path.exists():
        with open(graph_path, "rb") as stream:
            graph_obj = pickle.load(stream)
        return graph_obj

    # convert file to path object
    file_path = Path(file_path).resolve()

    # parse input file
    if not file_path.is_file():
        raise ValueError(f"File not found: {file_path}")
    #
    df = pd.read_csv(file_path, sep=",", dtype=str)
    # subset edge types of interest
    df = df[(df["x_type"].isin(allowed_types)) & (df["y_type"].isin(allowed_types))]

    # node dictionary
    node_dict = _get_node_dictionary(df=df)
    edge_dict = _get_edge_dictionary(df=df)

    my_primekg = PrimeKG(
        node_dictionary=node_dict,
        edge_dictionary=edge_dict,
        node_types=sorted(node_dict.keys()),
        nodes_per_type=_count_type_entities(d=node_dict),
        edge_types=sorted(edge_dict.keys()),
        edges_per_type=_count_type_entities(d=edge_dict),
        graph=_get_graph(node_dictionary=node_dict, edge_dictionary=edge_dict),
    )

    
    # save output graph object
    with open(graph_path, "wb") as stream:
        pickle.dump(my_primekg, stream)

    return my_primekg


def _count_type_entities(d: dict) -> dict[str, int]:
    # store counts per node type
    count_dict = {}

    # get counts
    for key, value in d.items():
        count_dict[key] = len(value)

    return count_dict


def _get_graph(
        node_dictionary: dict[str, list[str]], 
        edge_dictionary: dict[str, list[tuple[str, str]]]
        ) -> nx.MultiGraph:
    # empty graph object
    graph = nx.MultiGraph()

    # add nodes to the graph
    graph.add_nodes_from(chain.from_iterable(node_dictionary.values()))
    
    # add edges with edge type to the graph
    for my_edge_type, my_edge_list in edge_dictionary.items():
        for my_edge in my_edge_list:
            graph.add_edge(my_edge[0], my_edge[1], relation=my_edge_type)

    return graph


def _get_node_dictionary(df: pd.DataFrame) -> dict[str, list[str]]:
    # store the unique node names
    node_dictionary = {}

    # sorted node types
    node_types = sorted(df["x_type"].unique())

    for my_node_type in node_types:
        # unique names in sorted order
        tmp_df = df[df["x_type"] == my_node_type]
        node_list = [n.lower() for n in tmp_df["x_name"].unique()]
        node_dictionary[my_node_type] = sorted(node_list)

    return node_dictionary


def _get_edge_dictionary(df: pd.DataFrame) -> dict[str, list[tuple[str, str]]]:
    # store the unique source and destination pairs
    edge_dictionary = {}

    # sorted edge types
    edge_types = sorted(df["relation"].unique())

    for edge_type in edge_types:
        # unique edges in sorted order
        tmp_df = df[df["relation"] == edge_type]
        edge_dictionary[edge_type] = sorted(
            {(source.lower(), target.lower()) for source, target in zip(tmp_df["x_name"], tmp_df["y_name"])}
        )

    return edge_dictionary


def _get_relationship_based_node_specificity(graph: nx.Graph, relations: list) -> dict:
    raw_node_degrees = {relation: dict.fromkeys(graph.nodes, 0) for relation in relations}

    for source, target, edge_data in graph.edges(data=True):
        relation = edge_data["relation"]
        raw_node_degrees[relation][source] += 1
        raw_node_degrees[relation][target] += 1

    # drop nodes that have degree zero within each relation
    node_degrees = {}
    for node_type, node_degree_dict in raw_node_degrees.items():
        node_degrees[node_type] = {}
        for node_, degree_ in node_degree_dict.items():
            if degree_ > 0:
                node_degrees[node_type][node_] = degree_

    # calculate node specificities
    specificity_dict = {}
    for node_type, node_degree_dict in node_degrees.items():
        specificity_dict[node_type] = {}
        for node_, degree_ in node_degree_dict.items():
            specificity_dict[node_type][node_] = _get_specificity(node_degree=degree_)

    return specificity_dict


def _get_specificity(node_degree: int) -> float:
    """Calculate specificity of results given degree popularity (node degree)."""
    return math.log2(3) / math.log2(2 + node_degree)
