---
title: Dijkstra
tags: [fly-in, algorithm, pathfinding]
---

# Dijkstra

## What is it?

Dijkstra is a **shortest path algorithm** that finds the path with the lowest total cost between two nodes in a weighted graph.

In this project, it finds the optimal path from `start` to `end`, taking into account zone movement costs and avoiding blocked zones.

## How it works

Uses a **min-heap** (`heapq`) to always process the node with the lowest known cost first.

**Core idea:**
1. Start at `start` with cost `0`
2. For each neighbor of the current node:
   - Calculate the new cost to reach it
   - If it is cheaper than the known cost, update and add to heap
3. Repeat until the heap is empty
4. Reconstruct the path using `prev`

## Cost Model

Each zone has a movement cost based on its type:

| Zone type | Cost |
|---|---|
| normal | 1 turn |
| priority | 1 turn |
| restricted | 2 turns |
| blocked | ∞ (inaccessible) |

## Priority Tiebreak

When two paths reach the same zone with **equal cost**, the one that passed through more `priority` zones is preferred.

This is tracked using a `priority_score` dictionary:

```python
priority_score[neighbor] = priority_score[current] + (
    1 if neighbor is priority else 0
)
```

Update condition:

```python
if new_cost < dist[neighbor] or (
    new_cost == dist[neighbor]
    and new_priority_score > priority_score[neighbor]
):
    # update
```

## Lazy Deletion

The heap may contain outdated entries for the same node. When a better path is found, a new entry is pushed to the heap but the old one is not removed (heapq does not support that).

When an outdated entry is popped, it is simply discarded:

```python
if current_cost > dist[current_zone]:
    continue
```

This is called lazy deletion.

## Banned Nodes and Edges

The `_dijkstra` method supports optional parameters:

```python
def _dijkstra(
    self,
    start: str,
    end: str,
    banned_nodes: set[str] | None = None,
    banned_edges: set[tuple[str, str]] | None = None,
) -> list[str] | None:
```

These are used by [[Yen's K-Shortest Paths]] to force the algorithm to find alternative routes by blocking certain zones and connections.

**Rules:**
- Banned nodes are skipped, except `start` and `end`
- Banned edges are checked in both directions

## Path Reconstruction

After the algorithm finishes, the path is reconstructed using the `prev` dictionary, which stores the predecessor of each node:

```python
prev[neighbor] = current_zone
```

Reconstruction walks backwards from `end` to `start`:

```
end → prev[end] → prev[prev[end]] → ... → start
```

Then the list is reversed to get the correct order.

## Complexity

```
O((V + E) log V)
```

Where:
- **V** = number of zones
- **E** = number of connections

## Related

- [[Yen's K-Shortest Paths]]
- [[Zone Types]]
- [[Assign]]
