---
title: Graph
tags: [fly-in, core, data-structure]
---

# Graph

## What is it?

The `Graph` is the core data structure of the project.

It represents the **network of zones and connections** that drones navigate through during the simulation.

## Structure

```python
class Graph:
    nb_drones: int
    zones: dict[str, Zone]
    adjacency_list: dict[str, list[str]]
    start_zone: Zone | None
    end_zone: Zone | None
    connections: dict[tuple[str, str], int]
```

### Components

**zones**

A dictionary mapping zone names to [[Zone]] objects.

```python
zones["hub"] = Zone("hub", (0, 0))
```

**adjacency_list**

A dictionary mapping each zone name to a list of its directly connected neighbors.

```python
adjacency_list["hub"] = ["roof1", "corridorA"]
```

Used by [[Dijkstra]] to explore neighbors during pathfinding.

**connections**

A dictionary mapping pairs of zone names to their `max_link_capacity`.

```python
connections[("hub", "roof1")] = 2
connections[("roof1", "hub")] = 2
```

Both directions are stored, so lookups always work regardless of the order of the zone names. Default capacity is `1` if not specified in the map file.

**start_zone / end_zone**

References to the [[Zone]] objects that represent the starting and ending points of the simulation.

All drones begin at `start_zone` and must reach `end_zone`.

**nb_drones**

The total number of drones to be routed.

## How it is built

The `Graph` is constructed by the [[Parser]] as it reads the map file:

```
nb_drones: 5          → graph.add_drones(5)
start_hub: hub 0 0    → graph.add_zone(zone, is_start=True)
hub: roof1 3 4        → graph.add_zone(zone)
connection: hub-roof1 → graph.add_adjacency("hub", "roof1", capacity)
```

## Key methods

**add_zone(zone, is_start, is_end)**

Adds a zone to the graph.
- Registers it in `zones`
- Initializes its adjacency list
- Sets `start_zone` or `end_zone` if applicable

**add_adjacency(z1, z2, max_link_capacity)**

Adds a bidirectional connection between two zones.
- Appends each zone to the other's adjacency list
- Stores the capacity in both directions in `connections`

**get_zones()**

Returns the full `zones` dictionary.

**get_adjacency_list()**

Returns the full `adjacency_list` dictionary.

## Example

**Map file:**

```
nb_drones: 3
start_hub: hub 0 0
hub: roof1 3 4
hub: goal 10 10
connection: hub-roof1
connection: roof1-goal [max_link_capacity=2]
```

**Resulting graph:**

```python
zones = {
    "hub":   Zone("hub",   (0, 0),  start),
    "roof1": Zone("roof1", (3, 4)),
    "goal":  Zone("goal",  (10, 10), end),
}

adjacency_list = {
    "hub":   ["roof1"],
    "roof1": ["hub", "goal"],
    "goal":  ["roof1"],
}

connections = {
    ("hub", "roof1"):   1,
    ("roof1", "hub"):   1,
    ("roof1", "goal"):  2,
    ("goal", "roof1"):  2,
}
```

## Related

- [[Zone]]
- [[Parser]]
- [[Dijkstra]]
- [[Simulation Overview]]
