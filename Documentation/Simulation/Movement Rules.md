---
title: Movement Rules
tags: [fly-in, simulation, movement]
---

# Movement Rules

## What is it?

The movement rules define **how drones can move** through the network during the simulation.

All rules are enforced turn by turn by the [[Simulation Overview|Simulation]] engine.

## Basic Principles

- The simulation proceeds in **discrete turns**
- At each turn, every drone may **move or wait**
- Drones move **simultaneously**
- A drone always follows its **assigned path** in order

## Zone Capacity

By default, a zone can contain **at most 1 drone** at a time.

Zones with `max_drones=N` metadata can contain up to **N drones** simultaneously.

### Special exceptions

| Zone | Rule |
|---|---|
| start_hub | Unlimited capacity (all drones start here) |
| end_hub | Unlimited capacity (delivered drones accumulate here) |

## Connection Capacity

Each connection has a `max_link_capacity` (default: `1`).

This limits how many drones can **traverse the same connection simultaneously** in a single turn.

## Movement Types

### Normal Move (1 turn)

Applies to `normal` and `priority` zones.

**Conditions:**
- Destination zone must have available capacity
- Connection must have available capacity
- Drone moves instantly within the same turn

```
turn N: drone at zone A
turn N+1: drone at zone B
```

### Restricted Move (2 turns)

Applies to `restricted` zones.

**Conditions:**
- Destination zone must have available capacity (including drones already arriving this turn)
- Connection must have available capacity
- Drone enters **transit** for 1 additional turn

```
turn N: drone leaves zone A, enters transit toward zone B
turn N+1: drone arrives at zone B
```

> A drone in transit **must** arrive on the next turn. It cannot wait on the connection for an empty space.

### Waiting (0 turns)

A drone stays in place when:
- Its next zone is at full capacity
- The connection is at full capacity
- No valid swap is possible

## Conflict Resolution

### Capacity check order

When multiple drones try to enter the same zone:

1. Drones moving **out** of a zone free capacity for that **same turn**
2. The freed capacity is available for incoming drones **immediately**

This allows drones to "chain" through zones in a single turn.

### Movement priority

When multiple drones compete for the same zone, they are sorted by:

1. Further along their path (higher `path_index`)
2. Higher remaining path cost
3. Longer total path
4. Lower drone ID (tiebreak)

### Swap

Two drones can **swap positions** in a single turn if:

- Zone A is full and drone 1 wants to move to zone A
- Zone B is full and drone 2 wants to move to zone B
- Drone 1 is at zone B and drone 2 is at zone A
- Neither zone is `restricted`
- The connection has capacity for **2 drones simultaneously**

```
before: drone 1 at B, drone 2 at A
after:  drone 1 at A, drone 2 at B
```

### Multi-pass resolution

Each turn runs up to **5 passes** of movement attempts.

This handles cases where drone A is blocking drone B, but drone A can only move after drone C moves first.

Each pass tries to move all remaining drones. If no drone moved in a pass, the turn ends.

## Blocked Zones

`blocked` zones are completely inaccessible.

- Drones cannot enter them
- No path can pass through them
- They are excluded during [[Dijkstra]] pathfinding

## Summary Table

| Zone type | Cost | Instant? | Can enter? |
|---|---|---|---|
| normal | 1 turn | ✅ | ✅ |
| priority | 1 turn | ✅ | ✅ |
| restricted | 2 turns | ❌ (transit) | ✅ |
| blocked | ∞ | ❌ | ❌ |

## Related

- [[Zone Types]]
- [[Simulation Overview]]
- [[Graph]]
- [[Bottleneck]]
