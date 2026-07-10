---
title: Overlap Penalty
tags: [fly-in, algorithm, assignment]
---

# Overlap Penalty

## What is it?

The overlap penalty is a score that measures how much a candidate path **competes with other paths that already have drones assigned**.

It is used during the [[Assign]] step to prefer paths that avoid congestion points shared with other active paths.

## Why it matters

Two paths can each look good individually, but if they share a critical zone or connection, drones from both paths will compete for the same limited capacity.

### Example

```
path A: start → X → B → end
path B: start → Y → X → end
```

Both paths pass through zone `X`.

If `X.max_drones = 1`, only one drone can be there at a time. Sending drones through both paths creates congestion at `X`.

The overlap penalty detects this and penalizes path B when path A is already active.

## How it is calculated

For a candidate path and a list of already-active paths:

```
penalty = shared_internal_zones + shared_edges
```

### Step by step

1. Get the **internal nodes** of the candidate path (all zones except `start` and `end`)
2. Get the **edges** of the candidate path (all consecutive zone pairs, normalized)
3. For each active path, compute:
   - Intersection of internal nodes
   - Intersection of edges
4. Sum all intersections

## Example

### Candidate path
```
start → A → B → end
internal nodes: {A, B}
edges: {(A, B), (B, end), (start, A)}
```

### Active path 1
```
start → A → C → end
internal nodes: {A, C}
edges: {(A, C), (C, end), (start, A)}

shared nodes: {A} → +1
shared edges: {(start, A)} → +1
subtotal: 2
```

### Active path 2
```
start → D → B → end
internal nodes: {D, B}
edges: {(D, B), (B, end), (start, D)}

shared nodes: {B} → +1
shared edges: {(B, end)} → +1
subtotal: 2
```

### Total penalty
```
2 + 2 = 4
```

## What counts as shared?

### Internal nodes

Only zones **between** `start` and `end` are counted.

`start` and `end` are excluded because all drones share them by definition and they have no capacity limit.

### Edges

Each edge is represented as a **normalized tuple**:

```python
tuple(sorted((u, v)))
```

This ensures `(A, B)` and `(B, A)` are treated as the same edge, since the graph is undirected.

## Limitations

The overlap penalty is a simple heuristic. It counts shared resources but does not weight them by capacity.

**Example of limitation:**
Sharing a zone with `max_drones = 5` is less problematic than sharing a zone with `max_drones = 1`, but both add `+1` to the penalty.

A more sophisticated version could weight each shared resource by its inverse capacity, but the current version keeps things simple and fast.

## Role in the key

In the [[Assign]] scoring key, overlap penalty is the third criterion:

```python
(
    projected_finish,    # primary: minimize estimated finish time
    path_cost,           # secondary: prefer cheaper paths
    overlap_penalty,     # tertiary: prefer less contested paths
    -priority_count,     # quaternary: prefer more priority zones
    path_length,         # quinary: prefer shorter paths
)
```

## Related

- [[Assign]]
- [[Bottleneck]]
- [[Wave Model]]
- [[Zone Types]]
