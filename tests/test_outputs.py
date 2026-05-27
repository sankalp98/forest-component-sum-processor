import json
import subprocess
import sys
from pathlib import Path

APP_DIR = Path("/app")
INPUT_PATH = APP_DIR / "forest.json"
SCRIPT_PATH = APP_DIR / "forest_processor.py"
OUTPUT_PATH = APP_DIR / "output.txt"
ERRORS_PATH = APP_DIR / "errors.txt"


def run_processor(payload):
    INPUT_PATH.write_text(json.dumps(payload), encoding="utf-8")

    for path in [OUTPUT_PATH, ERRORS_PATH]:
        if path.exists():
            path.unlink()

    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH)],
        cwd=str(APP_DIR),
        text=True,
        capture_output=True,
        timeout=10,
    )

    assert result.returncode == 0, (
        f"Processor exited with non-zero status.\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )

    assert OUTPUT_PATH.exists(), "output.txt was not created"
    assert ERRORS_PATH.exists(), "errors.txt was not created"

    return read_output(), read_errors()


def read_lines(path):
    if not path.exists():
        return []
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def read_output():
    rows = []
    for line in read_lines(OUTPUT_PATH):
        parts = [p.strip() for p in line.split(",", 1)]
        assert len(parts) == 2, f"Invalid output line format: {line}"
        rows.append((int(parts[0]), int(parts[1])))
    return rows


def read_errors():
    rows = []
    for line in read_lines(ERRORS_PATH):
        parts = [p.strip() for p in line.split(",", 1)]
        assert len(parts) == 2, f"Invalid error line format: {line}"
        rows.append((int(parts[0]), parts[1]))
    return rows


def test_delete_edge_splits_component_not_union_find_behavior():
    payload = {
        "nodes": [
            {"id": 1, "weight": 10},
            {"id": 2, "weight": 20},
            {"id": 3, "weight": 30},
            {"id": 4, "weight": 40},
            {"id": 5, "weight": 50},
        ],
        "edges": [
            {"u": 1, "v": 2},
            {"u": 2, "v": 3},
            {"u": 3, "v": 4},
            {"u": 4, "v": 5},
        ],
        "operations": [
            {"type": "query_sum", "id": 1},
            {"type": "delete_edge", "u": 3, "v": 4},
            {"type": "query_sum", "id": 1},
            {"type": "query_sum", "id": 5},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 150),
        (2, 60),
        (3, 90),
    ]
    assert errors == []


def test_multiple_deletions_and_updates_after_split():
    payload = {
        "nodes": [
            {"id": 1, "weight": 1},
            {"id": 2, "weight": 2},
            {"id": 3, "weight": 3},
            {"id": 4, "weight": 4},
        ],
        "edges": [
            {"u": 1, "v": 2},
            {"u": 2, "v": 3},
            {"u": 3, "v": 4},
        ],
        "operations": [
            {"type": "delete_edge", "u": 2, "v": 3},
            {"type": "update_weight", "id": 3, "weight": 30},
            {"type": "query_sum", "id": 1},
            {"type": "query_sum", "id": 3},
            {"type": "delete_edge", "u": 3, "v": 4},
            {"type": "query_sum", "id": 3},
            {"type": "query_sum", "id": 4},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 3),
        (2, 34),
        (3, 30),
        (4, 4),
    ]
    assert errors == []


def test_edges_are_undirected_and_repeated_delete_is_invalid():
    payload = {
        "nodes": [
            {"id": 1, "weight": 5},
            {"id": 2, "weight": 7},
            {"id": 3, "weight": 11},
        ],
        "edges": [
            {"u": 1, "v": 2},
            {"u": 2, "v": 3},
        ],
        "operations": [
            {"type": "delete_edge", "u": 2, "v": 1},
            {"type": "query_sum", "id": 1},
            {"type": "query_sum", "id": 2},
            {"type": "delete_edge", "u": 1, "v": 2},
            {"type": "query_sum", "id": 3},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 5),
        (2, 18),
        (3, 18),
    ]

    assert len(errors) == 1
    assert errors[0][0] == 3
    assert "edge" in errors[0][1].lower()


def test_invalid_operations_do_not_mutate_state():
    payload = {
        "nodes": [
            {"id": 1, "weight": 1},
            {"id": 2, "weight": 2},
            {"id": 3, "weight": 3},
        ],
        "edges": [
            {"u": 1, "v": 2},
            {"u": 2, "v": 3},
        ],
        "operations": [
            {"type": "query_sum", "id": 1},
            {"type": "delete_edge", "u": 1, "v": 3},
            {"type": "query_sum", "id": 1},
            {"type": "update_weight", "id": 99, "weight": 100},
            {"type": "update_weight", "id": 2, "weight": 10},
            {"type": "query_sum", "id": 1},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 6),
        (2, 6),
        (3, 14),
    ]

    error_indices = {idx for idx, _ in errors}
    assert error_indices == {1, 3}


def test_isolated_nodes_negative_weights_and_zero_weights():
    payload = {
        "nodes": [
            {"id": 1, "weight": -5},
            {"id": 2, "weight": 0},
            {"id": 3, "weight": 7},
        ],
        "edges": [
            {"u": 1, "v": 2},
        ],
        "operations": [
            {"type": "query_sum", "id": 3},
            {"type": "query_sum", "id": 1},
            {"type": "update_weight", "id": 2, "weight": 10},
            {"type": "query_sum", "id": 1},
            {"type": "delete_edge", "u": 1, "v": 2},
            {"type": "query_sum", "id": 2},
            {"type": "query_sum", "id": 1},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 7),
        (2, -5),
        (3, 5),
        (4, 10),
        (5, -5),
    ]
    assert errors == []


def test_non_contiguous_node_ids_are_supported():
    payload = {
        "nodes": [
            {"id": 10, "weight": 4},
            {"id": 20, "weight": 6},
            {"id": 30, "weight": 8},
            {"id": 99, "weight": 100},
        ],
        "edges": [
            {"u": 10, "v": 20},
            {"u": 20, "v": 30},
        ],
        "operations": [
            {"type": "query_sum", "id": 10},
            {"type": "delete_edge", "u": 20, "v": 30},
            {"type": "query_sum", "id": 10},
            {"type": "query_sum", "id": 30},
            {"type": "query_sum", "id": 99},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 18),
        (2, 10),
        (3, 8),
        (4, 100),
    ]
    assert errors == []


def test_query_numbering_ignores_updates_deletes_invalid_ops_and_noise():
    payload = {
        "nodes": [
            {"id": 1, "weight": 10},
            {"id": 2, "weight": 20},
            {"id": 3, "weight": 30},
        ],
        "edges": [
            {"u": 1, "v": 2},
            {"u": 2, "v": 3},
        ],
        "operations": [
            {"type": "update_weight", "id": 1, "weight": 100},
            {"type": "query_sum", "id": 1},
            "noise",
            {"type": "delete_edge", "u": 1, "v": 2},
            {"type": "query_sum", "id": 1},
            123,
            {"type": "bad_operation"},
            {"type": "query_sum", "id": 3},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 150),
        (2, 100),
        (3, 50),
    ]

    error_indices = {idx for idx, _ in errors}
    assert 6 in error_indices
    assert 2 not in error_indices
    assert 5 not in error_indices


def test_invalid_query_is_reported_and_not_numbered():
    payload = {
        "nodes": [
            {"id": 1, "weight": 2},
            {"id": 2, "weight": 3},
        ],
        "edges": [
            {"u": 1, "v": 2},
        ],
        "operations": [
            {"type": "query_sum", "id": 1},
            {"type": "query_sum", "id": 99},
            {"type": "query_sum", "id": 2},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 5),
        (2, 5),
    ]

    assert len(errors) == 1
    assert errors[0][0] == 1
    assert "node" in errors[0][1].lower() or "id" in errors[0][1].lower()


def test_delete_leaf_then_update_parent_component():
    payload = {
        "nodes": [
            {"id": 1, "weight": 5},
            {"id": 2, "weight": 5},
            {"id": 3, "weight": 5},
            {"id": 4, "weight": 5},
        ],
        "edges": [
            {"u": 1, "v": 2},
            {"u": 2, "v": 3},
            {"u": 2, "v": 4},
        ],
        "operations": [
            {"type": "query_sum", "id": 2},
            {"type": "delete_edge", "u": 2, "v": 4},
            {"type": "query_sum", "id": 4},
            {"type": "update_weight", "id": 2, "weight": 20},
            {"type": "query_sum", "id": 1},
            {"type": "query_sum", "id": 4},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 20),
        (2, 5),
        (3, 30),
        (4, 5),
    ]
    assert errors == []


def test_delete_middle_edge_then_both_sides_have_independent_updates():
    payload = {
        "nodes": [
            {"id": 1, "weight": 1},
            {"id": 2, "weight": 1},
            {"id": 3, "weight": 1},
            {"id": 4, "weight": 1},
            {"id": 5, "weight": 1},
            {"id": 6, "weight": 1},
        ],
        "edges": [
            {"u": 1, "v": 2},
            {"u": 2, "v": 3},
            {"u": 3, "v": 4},
            {"u": 4, "v": 5},
            {"u": 5, "v": 6},
        ],
        "operations": [
            {"type": "delete_edge", "u": 3, "v": 4},
            {"type": "update_weight", "id": 1, "weight": 10},
            {"type": "update_weight", "id": 6, "weight": 20},
            {"type": "query_sum", "id": 2},
            {"type": "query_sum", "id": 5},
            {"type": "delete_edge", "u": 5, "v": 6},
            {"type": "query_sum", "id": 6},
            {"type": "query_sum", "id": 4},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 12),
        (2, 22),
        (3, 20),
        (4, 2),
    ]
    assert errors == []


def test_missing_fields_and_bad_operation_shapes():
    payload = {
        "nodes": [
            {"id": 1, "weight": 1},
            {"id": 2, "weight": 2},
        ],
        "edges": [
            {"u": 1, "v": 2},
        ],
        "operations": [
            {"type": "query_sum", "id": 1},
            {"type": "delete_edge", "u": 1},
            {"type": "update_weight", "weight": 10},
            {"type": "query_sum"},
            {"u": 1, "v": 2},
            {"type": "query_sum", "id": 2},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 3),
        (2, 3),
    ]

    error_indices = {idx for idx, _ in errors}
    assert error_indices == {1, 2, 3, 4}


def test_zero_weight_update_and_delete_all_edges():
    payload = {
        "nodes": [
            {"id": 1, "weight": 10},
            {"id": 2, "weight": 20},
            {"id": 3, "weight": 30},
        ],
        "edges": [
            {"u": 1, "v": 2},
            {"u": 2, "v": 3},
        ],
        "operations": [
            {"type": "update_weight", "id": 2, "weight": 0},
            {"type": "query_sum", "id": 1},
            {"type": "delete_edge", "u": 1, "v": 2},
            {"type": "query_sum", "id": 1},
            {"type": "query_sum", "id": 2},
            {"type": "delete_edge", "u": 2, "v": 3},
            {"type": "query_sum", "id": 2},
            {"type": "query_sum", "id": 3},
        ],
    }

    output, errors = run_processor(payload)

    assert output == [
        (1, 40),
        (2, 10),
        (3, 30),
        (4, 0),
        (5, 30),
    ]
    assert errors == []
