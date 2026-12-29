import pickle
import pandas as pd
import networkx as nx
from pathlib import Path
from itertools import islice

from schemas.biomedical import Node, Edge, Graph, NodeType, RelationType


class PrimeKGTools:
    def __init__(self, graph: Graph):
        self._graph = graph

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

        limit = max(1, min(limit, 20))

        results = self._graph.search_nodes(
            name=name,
            node_type=(NodeType(node_type) if node_type else None),
            limit=limit + 1
        )

        return {
            "truncated": len(results) > limit,
            "nodes": [node.model_dump(mode="json") for node in results[:limit]]
        }

    def get_edges(self, node_name: str, relation: str = "", display_relation: str = "", limit: int = 20) -> dict:
            """
            Retrieve relationships connected to a biomedical
            entity in PrimeKG.

            Args:
                node_name: Exact entity name obtained from
                    the search_nodes tool.
                relation: Relationship type, such as indication,
                    drug_protein or disease_protein.
                    Leave empty for all relationship types.
                display_relation: Specific relationship label,
                    such as target, enzyme or transporter.
                limit: Maximum number of returned relationships.
            """

            limit = max(1, min(limit, 20))

            results = self._graph.get_edges(
                node_name=node_name,
                relation=(RelationType(relation) if relation else None),
                display_relation=display_relation or None,
                limit=limit + 1
            )

            return {
                "truncated": len(results) > limit,
                "edges": [edge.model_dump(mode="json") for edge in results[:limit]]
            }

    def get_edges_between(self, src_name: str, tgt_name: str, limit: int = 20) -> dict:
            """
            Retrieve direct relationships between two
            biomedical entities in PrimeKG.

            Args:
                src_name: Exact name of the first entity.
                tgt_name: Exact name of the second entity.
                limit: Maximum number of returned relationships.
            """

            limit = max(1, min(limit, 20))

            results = self._graph.get_edges_between(src_name=src_name, tgt_name=tgt_name)

            return {
                "truncated": len(results) > limit,
                "edges": [edge.model_dump(mode="json") for edge in results[:limit]]
            }

    def get_shortest_paths(self, src_name: str, tgt_name: str, limit: int = 20) -> dict:
        """
        Retrieve the shortest paths between entities matching the given names.

        Args:
            src_name: Name or partial name of the starting entity.
            tgt_name: Name or partial name of the target entity.
            limit: Maximum number of shortest paths to return.
        """
        source_results = self.search_nodes(name=src_name, limit=20)
        target_results = self.search_nodes(name=tgt_name, limit=20)

        if not source_results["nodes"]:
            raise ValueError(f"No nodes found matching '{src_name}'")
        if not target_results["nodes"]:
            raise ValueError(f"No nodes found matching '{tgt_name}'")

        source_nodes = [Node.model_validate(node) for node in source_results["nodes"]]
        target_nodes = [Node.model_validate(node) for node in target_results["nodes"]]
        network = self._graph.networkx_format

        paths = []
        seen_paths = set()
        for source in source_nodes:
            for target in target_nodes:
                if source == target or not nx.has_path(network, source, target):
                    continue

                for path in islice(nx.shortest_simple_paths(network, source, target), limit + 1):
                    path_key = tuple(
                        (node.node_type.value, node.node_name, node.node_source, node.node_id) for node in path
                    )
                    reverse_path_key = tuple(reversed(path_key))
                    canonical_path_key = min(path_key, reverse_path_key)
                    if canonical_path_key not in seen_paths:
                        seen_paths.add(canonical_path_key)
                        paths.append(path)

        paths.sort(
            key=lambda path: (
                len(path),
                tuple(
                    (node.node_type.value, node.node_name, node.node_source, node.node_id) for node in path
                ),
            )
        )

        return {
            "truncated": (source_results["truncated"] or target_results["truncated"] or len(paths) > limit),
            "paths": [[node.model_dump(mode="json") for node in path] for path in paths[:limit]],
        }

    def get_common_entities(self, src_name: str, tgt_name: str, limit: int = 20) -> dict:
        """
        Find entities directly connected to matches for both names.

        Args:
            src_name: Name or partial name of the source entity.
            tgt_name: Name or partial name of the target entity.
            limit: Maximum number of common entities to return.
        """
        limit = max(1, min(limit, 20))
        source_results = self.search_nodes(name=src_name, limit=20)
        target_results = self.search_nodes(name=tgt_name, limit=20)

        if not source_results["nodes"]:
            raise ValueError(f"No nodes found matching '{src_name}'")
        if not target_results["nodes"]:
            raise ValueError(f"No nodes found matching '{tgt_name}'")

        source_nodes = [Node.model_validate(node) for node in source_results["nodes"]]
        target_nodes = [Node.model_validate(node) for node in target_results["nodes"]]
        network = self._graph.networkx_format

        subgraph_nodes = set(source_nodes + target_nodes)
        for node in tuple(subgraph_nodes):
            subgraph_nodes.update(network.neighbors(node))
        target_subgraph = network.subgraph(subgraph_nodes)

        common_entities = {
            entity
            for source in source_nodes
            for target in target_nodes
            if source != target
            for entity in nx.common_neighbors(target_subgraph, source, target)
        }
        results = sorted(
            common_entities,
            key=lambda node: (
                node.node_type.value,
                node.node_name,
                node.node_source,
                node.node_id,
            ),
        )

        return {
            "truncated": (source_results["truncated"] or target_results["truncated"] or len(results) > limit),
            "common_entities": [node.model_dump(mode="json") for node in results[:limit]],
        }

    def get_tools(self) -> list:
        """
        Return the tools available to the research agent.
        """

        return [
            self.search_nodes,
            self.get_edges,
            self.get_edges_between,
            self.get_shortest_paths,
            self.get_common_entities,
        ]


def get_primekg(raw_file_name: str, pkl_file_name: str) -> Graph:
    # convert file to path object
    pkl_path = Path(pkl_file_name).resolve()
    # if Graph object already exists for PrimeKG load it and return it
    if pkl_path.exists():
        #
        with open(pkl_path, "rb") as stream:
            graph_obj = pickle.load(stream)
        
        return graph_obj

    # convert file to path object
    file_path = Path(raw_file_name).resolve()

    if not file_path.is_file():
        raise ValueError(f"File not found: {file_path}")

    # parse input file
    df = pd.read_csv(file_path, sep=",", dtype={"x_id": str, "y_id": str})

    # rename the "off-label use" relation to match the other's format
    df["relation"] = [{"off-label use": "off_label_use"}.get(e, e) for e in df["relation"].tolist()]

    #
    all_nodes, all_edges = [], []
    for row in df.itertuples(index=False):
        source_node = Node(
            node_id=row.x_id, 
            node_name=row.x_name,
            node_type=row.x_type,
            node_source=row.x_source,
            )
        target_node = Node(
            node_id=row.y_id, 
            node_name=row.y_name,
            node_type=row.y_type,
            node_source=row.y_source,
            )
        relationship = Edge(
            source=source_node,
            target=target_node,
            relation=row.relation,
            display_relation=row.display_relation,
        )

        all_nodes.append(source_node)
        all_nodes.append(target_node)
        all_edges.append(relationship)

    # generate graph object
    my_graph = Graph(
        nodes=sorted(set(all_nodes), key=lambda node: (node.node_type.value, node.node_name)),
        edges=all_edges,
        )
    
    # save output graph object
    with open(pkl_path, "wb") as stream:
        pickle.dump(my_graph, stream)

    return my_graph
