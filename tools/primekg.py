import pandas as pd
from pathlib import Path
from schemas.biomedical import Node, Edge, Graph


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

