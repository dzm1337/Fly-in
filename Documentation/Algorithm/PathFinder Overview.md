---
title: PathFinder Overview
tags: [fly-in, algorithm, architecture]
---

# PathFinder Overview

## What is it?

The `PathFinder` is the "brain" of the project. Its responsibility is to analyze the graph and determine the best possible route for each drone before the simulation begins.

It is completely independent of the [[Simulation Overview|Simulation engine]]. It only produces the plan (a list of paths).

## Layered Architecture

The pathfinding process happens in three distinct layers of increasing abstraction:

| Layer             | Responsibility                                        | Algorithm                  |
| ----------------- | ----------------------------------------------------- | -------------------------- |
| **1. Search**     | Find the single best path between two points          | [[Dijkstra]]               |
| **2. Candidates** | Find multiple alternative loopless paths              | [[Yen's K-Shortest Paths]] |
| **3. Strategy**   | Distribute drones across paths to maximize throughput | [[Assign]]                 |

## Core Logic Flow

When `PathFinder.run()` is called, it follows this sequence:

1. **Calculate K:** Decide how many candidate paths are needed based on drone count
   - `k = min(2, max(1, drone_count))`
1. **Generate Candidates:** Run [[Yen's K-Shortest Paths]] to get a list of optimal routes
2. **Sort Candidates:** Perform a static sort by base cost and priority count
3. **Distribute Drones:** Run the [[Assign]] heuristic to choose the best path for each drone
4. **Round-Robin:** Interleave the assigned paths to reduce initial congestion

## Key Performance Metrics

To make intelligent decisions, the PathFinder calculates several metrics for every path:

**Static Metrics (Path-based)**
- **Path Cost:** Sum of movement costs of zones in the path
- **Priority Count:** Number of preferred zones in the path
- **[[Bottleneck]]:** The minimum capacity along the path (zones and connections)

**Dynamic Metrics (Assignment-based)**
- **[[Projected Finish]]:** Estimated arrival of the last drone using a [[Wave Model]]
- **[[Overlap Penalty]]:** A score representing contention with other active paths

## Why this approach?

Simply giving every drone the "shortest path" would lead to massive congestion at bottlenecks. By generating multiple candidates and using a capacity-aware assignment heuristic, the PathFinder balances two goals:
1. Minimizing individual travel time (Path Cost)
2. Maximizing system throughput (Flow/Waves)

## Results

Using this architecture, the system achieves:
- **Challenger Map:** 43 turns (beating the 45-turn reference record)
- **Scalability:** Handles large fleets (25+ drones) efficiently

## Related Notes

- [[Dijkstra]]
- [[Yen's K-Shortest Paths]]
- [[Assign]]
- [[Simulation Overview]]
