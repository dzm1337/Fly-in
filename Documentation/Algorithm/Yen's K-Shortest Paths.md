---
title: Yen's K-Shortest Paths
tags: [fly-in, algorithm, pathfinding]
---

# Yen's K-Shortest Paths

## What is it?

Yen's algorithm generates the **k shortest loopless paths** between two nodes in a graph.

In this project, it is used to produce multiple candidate routes that the [[Drone Assignment]] step can distribute drones across.

## Why not just use Dijkstra?

[[Dijkstra]] finds only the **single best path**. With multiple drones, sending everyone through the same route causes congestion at bottlenecks.

Yen's algorithm solves this by finding **k alternative routes**, allowing drones to be spread across different paths.

## Core Concepts

### Spur Node

A `spur_node` is a point in the current path where the algorithm tries to **deviate** and find a different route.

Every node in the path (except the last) is tested as a spur node.

### Root Path

The `root_path` is the portion of the current path that is **kept unchanged** up to and including the spur node.

Example:
```
current path: start → A → B → C → end
spur_node = B (index 2)
root_path = [start, A, B]
spur_path = new path found from B to end
```

### Spur Path

The new path found by [[Dijkstra]] starting from the `spur_node`, with certain nodes and edges banned to force a different route.

### Total Path

The final candidate path is built by combining:
```
total_path = root_path[:-1] + spur_path
```

> `root_path[:-1]` removes the last element (the spur node) because it is already included at the start of `spur_path`. Without this, the spur node would appear twice.

## How it works

### Step 1 — Find the first path

Run [[Dijkstra]] normally to get the best path:
```python
shortest_paths = [dijkstra(start, end)]
```

### Step 2 — Generate alternatives

For each iteration until `k` paths are found:

1. Take the **last found path**
2. For each `spur_node` (every node except the last):

**Block edges:**
For every already-found path that shares the same `root_path`, block the edge it uses after the `spur_node`. This forces the new path to be different at this point.

**Block nodes:**
Block all nodes in `root_path` except the `spur_node` itself. This prevents the new path from looping back.

**Run Dijkstra:**
Find a new path from `spur_node` to `end` with those restrictions.

**Validate:**
- No repeated nodes (loopless)
- Not already in `shortest_paths`
- Not already in `candidates`

**Add to candidates:**
Store the total path with its score:
```python
(path_cost, -priority_count, length, total_path)
```

3. Sort candidates and pick the best one
4. Add it to shortest_paths

## Example

**Graph:**
```
start → A → B → end   (cost 3)
start → C → end        (cost 4)
start → A → D → end   (cost 5)
```

**Iteration 1 — finding path 2**

Last path: `start → A → B → end`

| spur_node | Blocked edge | Blocked nodes | Spur path found | Candidate |
|---|---|---|---|---|
| start | (start, A) | none | start → C → end | start → C → end |
| A | (A, B) | {start} | A → D → end | start → A → D → end |
| B | (B, end) | {start, A} | none | — |

Best candidate: `start → C → end` (cost 4)
Path 2: `start → C → end`

**Iteration 2 — finding path 3**

Last path: `start → C → end`

Remaining candidate from previous iteration:
`start → A → D → end` (cost 5)

Path 3: `start → A → D → end`

## Complexity

```
O(k · V · (V + E) log V)
```

Where:
- **k** = number of paths requested
- **V** = number of zones
- **E** = number of connections

## Related

- [[Dijkstra]]
- [[Assign]]
- [[PathFinder Overview]]
