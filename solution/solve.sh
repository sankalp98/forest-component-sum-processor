#!/bin/bash
set -e

cat > /app/forest_processor.py <<'PY'
import json
from collections import deque
from pathlib import Path

INPUT_PATH = Path("/app/forest.json")
OUTPUT_PATH = Path("/app/output.txt")
ERRORS_PATH = Path("/app/errors.txt")


def is_int(value):
    return type(value) is int


def normalize_edge(u, v):
    return (u, v) if u <= v else (v, u)


def component_sum(adj, weights, start):
    if start not in weights:
        return 0

    seen = {start}
    queue = deque([start])
    total = weights[start]

    while queue:
        node = queue.popleft()
        for neighbor in adj.get(node, []):
            if neighbor in seen:
                continue
            seen.add(neighbor)
            total += weights[neighbor]
            queue.append(neighbor)

    return total


def main():
    try:
        data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    except Exception:
        OUTPUT_PATH.write_text("", encoding="utf-8")
        ERRORS_PATH.write_text("", encoding="utf-8")
        return

    if not isinstance(data, dict):
        OUTPUT_PATH.write_text("", encoding="utf-8")
        ERRORS_PATH.write_text("", encoding="utf-8")
        return

    nodes = data.get("nodes", [])
    edges = data.get("edges", [])
    operations = data.get("operations", [])

    if not isinstance(nodes, list):
        nodes = []
    if not isinstance(edges, list):
        edges = []
    if not isinstance(operations, list):
        operations = []

    weights = {}
    for node in nodes:
        if not isinstance(node, dict):
            continue
        node_id = node.get("id")
        node_weight = node.get("weight")
        if not is_int(node_id) or not is_int(node_weight):
            continue
        weights[node_id] = node_weight

    adj = {node_id: [] for node_id in weights}
    edge_set = set()

    for edge in edges:
        if not isinstance(edge, dict):
            continue
        u = edge.get("u")
        v = edge.get("v")
        if not is_int(u) or not is_int(v) or u == v:
            continue
        if u not in weights or v not in weights:
            continue
        key = normalize_edge(u, v)
        if key in edge_set:
            continue
        edge_set.add(key)
        adj[u].append(v)
        adj[v].append(u)

    output_lines = []
    error_lines = []
    query_number = 0

    for op_index, op in enumerate(operations):
        if not isinstance(op, dict):
            continue

        op_type = op.get("type")

        if op_type == "query_sum":
            if "id" not in op:
                error_lines.append(f"{op_index}, missing field")
                continue

            node_id = op.get("id")
            if not is_int(node_id) or node_id not in weights:
                error_lines.append(f"{op_index}, unknown node")
                continue

            query_number += 1
            total = component_sum(adj, weights, node_id)
            output_lines.append(f"{query_number}, {total}")

        elif op_type == "delete_edge":
            if "u" not in op or "v" not in op:
                error_lines.append(f"{op_index}, missing field")
                continue

            u = op.get("u")
            v = op.get("v")
            if not is_int(u) or not is_int(v) or u == v:
                error_lines.append(f"{op_index}, invalid edge")
                continue
            if u not in weights or v not in weights:
                error_lines.append(f"{op_index}, unknown node")
                continue

            key = normalize_edge(u, v)
            if key not in edge_set:
                error_lines.append(f"{op_index}, edge not found")
                continue

            edge_set.remove(key)
            adj[u].remove(v)
            adj[v].remove(u)

        elif op_type == "update_weight":
            if "id" not in op or "weight" not in op:
                error_lines.append(f"{op_index}, missing field")
                continue

            node_id = op.get("id")
            node_weight = op.get("weight")
            if not is_int(node_id) or node_id not in weights:
                error_lines.append(f"{op_index}, unknown node")
                continue
            if not is_int(node_weight):
                error_lines.append(f"{op_index}, invalid weight")
                continue

            weights[node_id] = node_weight

        else:
            error_lines.append(f"{op_index}, invalid operation")

    OUTPUT_PATH.write_text(
        "\n".join(output_lines) + ("\n" if output_lines else ""),
        encoding="utf-8",
    )
    ERRORS_PATH.write_text(
        "\n".join(error_lines) + ("\n" if error_lines else ""),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
PY

python3 /app/forest_processor.py
