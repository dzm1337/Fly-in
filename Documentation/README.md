*This project has been created as part of the 42 curriculum by dde-paul*

## Description

FLY-IN is a drone routing simulation system that navigates a fleet of drones from a start zone to an end zone through a network of connected zones. The goal is to deliver all drones to the destination in the **fewest possible simulation turns**, while respecting strict movement and capacity constraints.

**The system handles:**
- Distribution of drones across multiple paths
- Zone and connection capacity constraints
- Restricted zones requiring 2 turns to traverse
- Blocked zones that cannot be entered
- Priority zones that are preferred in pathfinding
- Simultaneous drone movement with conflict resolution

## Instructions

### Requirements
- Python 3.10+
- pygame

### Installation

```bash
make install
```

### Run

```bash
make run
```

The program displays a map selection menu. Choose a map by entering its number.

### Options

```bash
python src/main.py --no-visualizer   # run without pygame visualizer
python src/main.py --no-output       # run without terminal output
```

### Other Commands

```bash
make lint         # run flake8 and mypy
make lint-strict  # run flake8 and strict mypy
make clean        # remove cache files
make debug        # run with pdb debugger
```

## Algorithm — Choices and Implementation Strategy

### Design Philosophy

The core challenge of this project is not just finding a path, but finding the best distribution of drones across multiple paths to minimize the total number of simulation turns.

A naive approach — sending all drones through the shortest path — causes massive congestion at bottlenecks. The algorithm solves this by separating the problem into three distinct layers.

### Layer 1 — Dijkstra: Finding the Optimal Single Path

The foundation of the pathfinding system is a standard Dijkstra implementation using Python's `heapq` min-heap.

**Why Dijkstra?**
- Guarantees the shortest path in a weighted graph
- Efficient: O((V + E) log V)
- Naturally handles different zone costs

**Key design choices:**

**Cost model**

Each zone type has a movement cost:

| Zone type | Cost |
|---|---|
| normal | 1 turn |
| priority | 1 turn |
| restricted | 2 turns |
| blocked | ∞ (inaccessible) |

**Priority tiebreak**

When two paths reach the same zone with equal cost, the path that passed through more priority zones is preferred. This is tracked via a separate `priority_score` dictionary updated alongside `dist`.

This means the algorithm does not just find the cheapest path — it finds the cheapest path that prefers priority zones.

**Lazy deletion**

The heap may contain outdated entries for the same node. When a shorter path is found, a new entry is pushed without removing the old one (heapq does not support updates). Stale entries are detected and discarded:

```python
if current_cost > dist[current_zone]:
    continue
```

**Banned nodes and edges**

The internal `_dijkstra` method supports optional `banned_nodes` and `banned_edges` parameters. These are used by the Yen algorithm to force the pathfinder to explore alternative routes by temporarily blocking parts of the graph.

### Layer 2 — Yen's K-Shortest Paths: Generating Alternatives

**Why not just run Dijkstra once?**

With multiple drones, a single optimal path is not enough. If all drones share the same route, they congest at every bottleneck. Yen's algorithm generates up to k distinct loopless paths, giving the assignment layer real alternatives to distribute drones across.

**How Yen works in this implementation:**

1. Find the first path with Dijkstra (no restrictions)
2. For each subsequent path:
   - Take the last found path
   - For each node (`spur_node`) in that path:
     - Block the edges that already-found paths use after this point (to force a different route from here)
     - Block the nodes before this point (to prevent loops)
     - Run `_dijkstra(spur_node, end, banned_nodes, banned_edges)`
     - Combine `root_path[:-1] + spur_path` as a candidate
   - Sort all candidates by `(cost, -priority_count, length)`
   - Pick the best candidate as the next official path

**Why root_path[:-1]?**

The `spur_node` is already the first element of `spur_path`, so it must be removed from the end of `root_path` to avoid duplication.

**Complexity:** O(k · V · (V + E) log V)

### Layer 3 — Drone Assignment: Distributing Drones Intelligently

**Why greedy assignment?**

An exhaustive search over all possible drone-to-path assignments would be computationally infeasible. A greedy approach that places one drone at a time, always choosing the locally best option, produces near-optimal results at a fraction of the cost.

**How it works:**

For each drone (in sequence), every candidate path is evaluated using a scoring key:

```python
(
    projected_finish,    # primary: when the last drone on this path arrives
    path_cost,           # secondary: base travel cost
    overlap_penalty,     # tertiary: contention with other active paths
    -priority_count,     # quaternary: prefer more priority zones
    path_length,         # quinary: prefer fewer hops
)
```

The path with the smallest key receives the next drone.

**Projected Finish — Wave Model**

The central metric is `projected_finish`: an estimate of when the last drone assigned to a path will arrive.

It uses a wave model:

```
capacity = min(zone_bottleneck, link_bottleneck)
waves    = (drones_on_path + capacity - 1) // capacity
finish   = path_cost + waves - 1
```

- **capacity** — how many drones can flow simultaneously (the bottleneck)
- **waves** — how many groups of drones are needed (integer ceiling division)
- **finish** — the estimated arrival turn of the last drone

The `-1` accounts for the first wave already being included in the base path cost. Only additional waves add extra turns.

This model allows the algorithm to compare paths not just by their individual cost, but by their throughput under load.

**Overlap Penalty**

Two paths may look good individually but share a critical zone or connection. The overlap penalty counts how many internal zones and edges a candidate path shares with already-active paths:

```
penalty = shared_internal_zones + shared_edges
```

This discourages routing drones through the same bottlenecks, reducing congestion even when the wave model alone does not capture it.

**Round-Robin Distribution**

After counting how many drones go to each path, the final list is built using round-robin ordering. Instead of grouping all drones of the same path together:

```
A A A B B C   ← grouped (bad)
A B C A B A   ← round-robin (better)
```

This interleaves drones across paths from the start, reducing initial congestion and improving simulation throughput.

**Why No Local Search?**

The original implementation included local search and pair-swap phases that ran full simulations for each candidate swap. While theoretically more optimal, in practice:
- They were computationally expensive
- The greedy assign + wave model already produces near-optimal results
- The simpler version achieves 43 turns on the challenger map (reference record: 45 turns)

This demonstrates that a well-designed heuristic can outperform a complex search strategy.

## Visual Representation

The visualizer is built with pygame and provides a real-time, interactive animation of the simulation. It is designed to make the drone routing process immediately understandable to any observer.

### How it enhances understanding

**Zone states are instantly readable**

Each zone is rendered as a pokeball image:
- Closed pokeball → zone is empty
- Open pokeball → zone is occupied by at least one drone

This makes it immediately obvious which zones are active at any point in the simulation, without needing to read any text.

**Zone types are color-coded**

Each zone type has a distinct pokeball:

| Zone type  | Pokeball type            |
| ---------- | ------------------------ |
| normal     | Regular Pokeball         |
| restricted | Ultra Ball               |
| priority   | Master Ball              |
| blocked    | Super Ball               |
| start      | Friend Ball              |
| end        | Heavy Ball               |
| rainbow    | Cycles through all types |

This allows the viewer to instantly understand the graph topology and identify bottlenecks, priority corridors, and danger zones.

**Drone movement is animated smoothly**

Drone positions are interpolated between turns using a smooth-step easing function:

```python
t = t * t * (3.0 - 2.0 * t)
```

This makes movement feel natural rather than teleporting. Drones heading toward restricted zones use an additional quadratic slowdown, visually reflecting the extra turn cost.

**Multiple drones in the same zone are spread in a circle**

When several drones share a zone, they are arranged in a circle around the zone center using trigonometry. This prevents overlapping sprites and makes it clear how many drones are present.

**Active connections are highlighted**

Connections currently used by drones in transit are rendered in a distinct color, making it easy to follow the flow of traffic through the network.

**The sidebar provides real-time context**

The sidebar panel displays:
- Current turn and total turns
- Play/Pause status and animation speed
- Zone type legend (only showing types present in the current map)
- Full list of keyboard commands
- Per-drone status: waiting, in transit, or delivered

Together, these elements allow a viewer unfamiliar with the project to understand what is happening at a glance, without needing to read the simulation output.

### Controls

| Key | Action |
|---|---|
| Space | Play / Pause |
| ← / → | Previous / Next turn |
| ↑ / ↓ | Speed up / slow down |
| Scroll | Zoom |
| Drag | Pan camera |
| R | Reset view |
| S | Go to first turn |
| E | Go to last turn |
| Q | Quit |

## Performance Results

| Map | Drones | Target | Result |
|---|---|---|---|
| Easy — Linear path | 2 | ≤ 6 | ✅ |
| Easy — Simple fork | 4 | ≤ 8 | ✅ |
| Easy — Basic capacity | 4 | ≤ 6 | ✅ |
| Medium — Dead end trap | 5 | ≤ 12 | ✅ |
| Medium — Circular loop | 6 | ≤ 15 | ✅ |
| Medium — Priority puzzle | 5 | ≤ 12 | ✅ |
| Hard — Maze nightmare | 8 | ≤ 30 | ✅ |
| Hard — Capacity hell | 12 | ≤ 35 | ✅ |
| Hard — Ultimate challenge | 15 | ≤ 45 | ✅ |
| Challenger — Impossible Dream | 25 | ≤ 45 | 43 ✅ |

## Resources

**References**
- [Dijkstra's Algorithm — Wikipedia](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Yen's K-Shortest Paths — Wikipedia](https://en.wikipedia.org/wiki/Yen%27s_algorithm)
- [heapq — Python documentation](https://docs.python.org/3/library/heapq.html)
- [pygame — documentation](https://www.pygame.org/docs/)

**AI Usage**

AI was used as a learning and guidance tool throughout this project, specifically for:
- *This project has been created as part of the 42 curriculum by dde-paul*

## Description

FLY-IN is a drone routing simulation system that navigates a fleet of drones from a start zone to an end zone through a network of connected zones. The goal is to deliver all drones to the destination in the fewest possible simulation turns, while respecting strict movement and capacity constraints.

**System capabilities:**
- Distribution of drones across multiple paths
- Zone and connection capacity constraints
- Restricted zones requiring 2 turns to traverse
- Blocked zones that cannot be entered
- Priority zones that are preferred in pathfinding
- Simultaneous drone movement with conflict resolution

## Instructions

### Requirements
- Python 3.10+
- pygame

### Installation & Running
```bash
make install
make run
```

The program will display a map selection menu.

### Options
```bash
python src/main.py --no-visualizer   # run without pygame
python src/main.py --no-output       # run without terminal output
```

### Commands
```bash
make lint        # flake8 and mypy
make clean       # remove cache files
make debug       # run with pdb debugger
make lint-strict # flake8 and strict mypy
```

## Algorithm

### Overview

The pathfinding system is built in 3 layers:
1. **_dijkstra()** — finds the optimal single path
2. **_yen()** — generates k shortest loopless paths
3. **_assign()** — distributes drones across candidate paths

### Dijkstra

A standard Dijkstra implementation using a min-heap (`heapq`).

**Key design choices:**
- **Cost model:** normal/priority = 1, restricted = 2, blocked = ∞
- **Priority tiebreak:** paths with more priority zones are preferred
- **Lazy deletion:** outdated heap entries discarded using `current_cost > dist[current_zone]`
- **Banned nodes/edges:** supports blocking for Yen algorithm

### Yen's K-Shortest Paths

Generates up to k loopless shortest paths using Yen's algorithm:
1. Takes the last found path
2. For each `spur_node`:
   - Blocks edges used by already-found paths
   - Blocks nodes from `root_path` to avoid loops
   - Runs `_dijkstra(spur_node, end, banned_nodes, banned_edges)`
   - Combines `root_path[:-1] + spur_path` as candidate
3. Picks best candidate (cost, priority count, length)
4. Adds to found paths

### Drone Assignment

Greedy assignment distributing drones one at a time. For each drone, evaluates every candidate path using:

```python
(
    projected_finish,    # when last drone arrives
    path_cost,            # base cost
    overlap_penalty,     # shared zones/edges
    -priority_count,     # more priority = preferred
    path_length,         # fewer hops = preferred
)
```

**Projected finish** (wave model):
```
capacity = min(zone_bottleneck, link_bottleneck)
waves = ceil(drones_on_path / capacity)
finish = path_cost + waves - 1
```

**Overlap penalty** counts shared zones/edges with active paths to avoid bottlenecks.

Uses **round-robin distribution** to interleave drones, improving throughput.

### Complexity

| Component                  | Complexity               |
| -------------------------- | ------------------------ |
| Dijkstra                   | O((V + E) log V)         |
| Yen (k paths)              | O(k · V · (V + E) log V) |
| Assign (n drones, k paths) | O(n · k)                 |

## Visual Representation

Built with pygame, provides real-time animation.

### Features

**Zone rendering** — pokeball images
- Closed = empty, Open = occupied
- Color represents zone type (normal, restricted, priority, blocked, start, end)
- `color=rainbow` cycles through all types

**Drone rendering** — Pokémon sprites
- Multiple drones spread in a circle
- Labeled with drone ID

**Connection rendering** — lines
- Active connections highlighted
- Capacity labels when `max_link_capacity > 1`

**Smooth animation** — interpolated movement
- Restricted zones use slower easing curve

**Sidebar** — turn count, status, zone legend, commands, per-drone status

### Controls

| Key    | Action               |
| ------ | -------------------- |
| Space  | Play / Pause         |
| ← / →  | Previous / Next turn |
| ↑ / ↓  | Speed up / slow down |
| Scroll | Zoom                 |
| Drag   | Pan camera           |
| R      | Reset view           |
| S      | Go to first turn     |
| E      | Go to last turn      |
| Q      | Quit                 |

## Performance Results

| Map | Drones | Target | Result |
|---|---|---|---|
| Easy — Linear path | 2 | ≤ 6 | ✅ |
| Easy — Simple fork | 4 | ≤ 8 | ✅ |
| Easy — Basic capacity | 4 | ≤ 6 | ✅ |
| Medium — Dead end trap | 5 | ≤ 12 | ✅ |
| Medium — Circular loop | 6 | ≤ 15 | ✅ |
| Medium — Priority puzzle | 5 | ≤ 12 | ✅ |
| Hard — Maze nightmare | 8 | ≤ 30 | ✅ |
| Hard — Capacity hell | 12 | ≤ 35 | ✅ |
| Hard — Ultimate challenge | 15 | ≤ 45 | ✅ |
| Challenger — Impossible Dream | 25 | ≤ 45 | 43 ✅ |


## Example

### Input file
```
nb_drones: 2
start_hub: hub 0 0 [color=green]
end_hub: goal 5 5 [color=yellow]
hub: A 2 2 [zone=normal]
connection: hub-A
connection: A-goal
```

### Expected output
```
D1-A
D2-A
D1-goal
D2-goal

Turns: 2
Delivered: 2 / 2
```


## Resources

**References:**
- [Dijkstra's Algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Yen's K-Shortest Paths](https://en.wikipedia.org/wiki/Yen%27s_algorithm)
- [heapq](https://docs.python.org/3/library/heapq.html)
- [pygame](https://www.pygame.org/docs/)

**AI Usage:**
- README structuration.
