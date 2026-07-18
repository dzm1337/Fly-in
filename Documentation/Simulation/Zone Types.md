---
title: Zone Types
tags: [fly-in, simulation, zones]
---

# Zone Types

## What is it?

Zone types define the **behavior and cost** of each zone in the network.

Every zone has a type that affects:
- Whether drones can enter it
- How many turns it costs to enter
- Whether it is preferred in pathfinding

## Types

### normal

The default zone type.

| Property      | Value   |
| ------------- | ------- |
| Movement cost | 1 turn  |
| Accessible    | ✅       |
| Preferred     | neutral |

Standard zone with no special behavior. Drones move through it instantly in 1 turn.

### priority

A preferred zone.

| Property      | Value     |
| ------------- | --------- |
| Movement cost | 1 turn    |
| Accessible    | ✅         |
| Preferred     | ✅ highest |

Same cost as `normal`, but [[Dijkstra]] actively prefers paths that pass through more `priority` zones when costs are equal.

This is implemented via the `priority_score` tiebreak.

See also: [[Dijkstra]]

### restricted

A sensitive or dangerous zone.

| Property | Value |
|---|---|
| Movement cost | 2 turns |
| Accessible | ✅ |
| Preferred | ❌ avoided |

Drones entering a `restricted` zone go into **transit** for 1 additional turn before arriving.

**Important rules:**
- A drone in transit **must** arrive on the next turn
- It cannot wait on the connection
- Swaps are not allowed involving restricted zones

See also: [[Movement Rules]]

### blocked

An inaccessible zone.

| Property      | Value   |
| ------------- | ------- |
| Movement cost | ∞       |
| Accessible    | ❌       |
| Preferred     | ❌ never |

Drones cannot enter or pass through blocked zones.

[[Dijkstra]] skips blocked zones entirely during pathfinding. Any path passing through a blocked zone is invalid.

## Summary Table

| Type       | Cost    | Accessible | Preferred |
| ---------- | ------- | ---------- | --------- |
| normal     | 1 turn  | ✅          | neutral   |
| priority   | 1 turn  | ✅          | ✅ highest |
| restricted | 2 turns | ✅          | ❌ avoided |
| blocked    | ∞       | ❌          | ❌ never   |

## Special Zones

### start_hub

The zone where all drones begin.

- Unlimited capacity (all drones start here)
- `max_drones` metadata is ignored
- Zone type follows normal rules if specified

### end_hub

The zone where all drones must arrive.

- Unlimited capacity (delivered drones accumulate here)
- `max_drones` metadata is ignored
- Drones are considered delivered upon arrival

## How zone type is set

In the map file:

```
hub: roof1 3 4 [zone=restricted color=red]
```

If no `zone` metadata is provided, the default is `normal`.

Valid values: `normal`, `blocked`, `restricted`, `priority`

Any other value raises a parsing error.

See also: [[Parser]]

## How cost is used

The [[Zone]] class implements:

```python
def get_cost(self) -> int | float:
    if self.zone_type == "blocked":
        return float("inf")
    if self.zone_type == "restricted":
        return 2
    return 1  # normal, priority
```

This is used by [[Dijkstra]] to calculate the total cost of a path.

## Related

- [[Zone]]
- [[Dijkstra]]
- [[Movement Rules]]
- [[Simulation Overview]]
- [[Parser]]
