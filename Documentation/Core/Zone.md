---
title: Zone
tags: [fly-in, core, data-structure]
---

# Zone

## What is it?

A `Zone` represents a **single node in the network** that drones can occupy or pass through during the simulation.

It stores the zone's identity, position, type, and capacity.

## Structure

```python
class Zone:
    name: str
    coords: tuple[int, int]
    zone_type: str
    color: str
    max_drones: int
```

## Attributes

**name**

The unique identifier of the zone. Used everywhere in the project to reference zones:
- in the [[Graph]] adjacency list
- in drone paths
- in simulation snapshots

**coords**

The (x, y) position of the zone on the map. Used only by the [[Visualizer]] to render the zone on screen.

Has no effect on pathfinding or simulation logic.

**zone_type**

Determines how drones interact with this zone.

Default: `normal`

See also: [[Zone Types]]

**color**

An optional visual hint for the [[Visualizer]].

Default: `none`

Has no effect on pathfinding or simulation logic.

**max_drones**

The maximum number of drones that can occupy this zone simultaneously.

Default: `1`

Note: `max_drones` is ignored for `start_hub` and `end_hub`. Both have unlimited capacity by definition.

## Methods

**apply_metadata(metadata: dict)**

Applies optional metadata parsed from the map file.

```python
zone.apply_metadata({
    "zone": "restricted",
    "color": "red",
    "max_drones": "2",
})
```

Updates:
- `zone_type` if `zone` key is present
- `color` if `color` key is present
- `max_drones` if `max_drones` key is present

**get_cost() → int | float**

Returns the movement cost to enter this zone.

| Zone type | Cost |
|---|---|
| normal | 1 |
| priority | 1 |
| restricted | 2 |
| blocked | ∞ |

Used by [[Dijkstra]] to calculate path costs.

## Example

**Map line:**

```
hub: roof1 3 4 [zone=restricted color=red max_drones=2]
```

**Resulting zone:**

```python
Zone(
    name      = "roof1",
    coords    = (3, 4),
    zone_type = "restricted",
    color     = "red",
    max_drones = 2,
)

zone.get_cost() → 2
```

## Related

- [[Zone Types]]
- [[Graph]]
- [[Parser]]
- [[Dijkstra]]
- [[Simulation Overview]]
