import pandas as pd
from pathlib import Path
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

    def get_tools(self) -> list:
        """
        Return the tools available to the research agent.
        """

        return [
            self.search_nodes,
            self.get_edges,
            self.get_edges_between
        ]

def get_primekg(file_name: str):
    # convert file to path object
    file_path = Path(file_name).resolve()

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

    return Graph(
        nodes=sorted(set(all_nodes), key=lambda node: (node.node_type.value, node.node_name)),
        edges=all_edges,
        )

