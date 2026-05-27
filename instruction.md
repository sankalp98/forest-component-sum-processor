# Forest Component Sum Processor

## Instructions

You will be given a `forest.json` file containing a weighted forest and a list of operations. Your task is to process the operations in order and answer component-sum queries.

Implement it in:

`/app/forest_processor.py`

The program should read:

`/app/forest.json`

and write:

- `/app/output.txt`
- `/app/errors.txt`

Use only the Python standard library.

## Task

The input graph is intended to be a forest. Each node has an integer weight.

The program must support these operations:

- `delete_edge`: remove an existing edge from the forest
- `update_weight`: change the weight of a node
- `query_sum`: return the sum of weights in the connected component containing a node

Operations should be processed in the order they appear.

## Input

The input file contains:

- `nodes`, a list of node objects
- `edges`, a list of undirected edges
- `operations`, a list of operations

Each node has:

- `id`, a unique integer identifier
- `weight`, an integer

Each edge has:

- `u`, one node ID
- `v`, another node ID

A `delete_edge` operation contains:

- `u`
- `v`

An `update_weight` operation contains:

- `id`
- `weight`

A `query_sum` operation contains:

- `id`

## Notes

Edges are undirected, so edge `(1, 2)` is the same as `(2, 1)`.

Deleting an edge may split one component into two components.

Updating a node changes only that node's weight.

There may be invalid operations or noise in the input. Invalid operations should be reported and should not change the forest.

## Output

Return two separate outputs:

- `output.txt`
- `errors.txt`

The `output.txt` file should contain one line per successful query:

`query_number, component_sum`

The first successful query is query number `1`.

The `errors.txt` file is for invalid operations.

Each line should contain the operation index and reason.

If there are no invalid operations, create an empty `errors.txt`.
