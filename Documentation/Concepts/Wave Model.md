---
title: Wave Model
tags: [fly-in, algorithm, capacity]
---

# Wave Model

## What is it?

The wave model is a **simplified way of thinking about how drones flow through a path** when there are capacity constraints.

It is used to estimate how long it takes for all drones assigned to a path to arrive at the end zone.

## The core idea

Instead of simulating drone movement turn by turn, the wave model groups drones into **waves** based on the path bottleneck.

A wave is a group of drones that can move through the path simultaneously.

## Analogy

Imagine a narrow corridor that only fits **2 people** side by side.

If you have **6 people** trying to walk through:

```
wave 1: person 1, person 2
wave 2: person 3, person 4
wave 3: person 5, person 6
```

Each wave takes the same amount of time to walk through. The total time depends on how many waves you need.

## How it works

### 1. Capacity

The bottleneck of the path determines how many drones can move simultaneously:

```
capacity = min(zone_bottleneck, link_bottleneck)
```

See also: [[Bottleneck]]

### 2. Waves

The number of waves needed to send all drones through:

```
waves = (drones_on_path + capacity - 1) // capacity
```

This is integer ceiling division without `math.ceil`.

The `+ capacity - 1` nudges any remainder over the next integer boundary before the floor division:

```
5 drones, capacity 2: (5 + 2 - 1) // 2 = 6 // 2 = 3 waves
```

### 3. Finish

The estimated turn when the last drone arrives:

```
finish = path_cost + waves - 1
```

The `-1` exists because the **first wave is already included in the base path cost**. Only extra waves add turns.

| waves | finish |
|---|---|
| 1 | path_cost |
| 2 | path_cost + 1 |
| 3 | path_cost + 2 |

See also: [[Projected Finish]]

## Example

```
path_cost = 4
capacity = 2
drones = 5

waves = (5 + 2 - 1) // 2 = 3
finish = 4 + 3 - 1 = 6
```

**Turn by turn:**

```
turn 1: drone 1, drone 2 enter path
turn 2: drone 3, drone 4 enter path
turn 3: drone 5 enters path
turn 4: drone 1, drone 2 arrive ✅
turn 5: drone 3, drone 4 arrive ✅
turn 6: drone 5 arrives ✅
```

Last drone arrives at turn **6**. ✅

## Limitations

The wave model is a **simplified approximation**. It assumes drones flow perfectly without interference.

In reality, the [[Simulation Overview|Simulation]] may produce different results due to:
- Zone conflicts causing waiting
- Restricted zones requiring 2 turns to traverse
- Swap mechanics between drones
- Drones on different paths competing for shared zones

Despite these limitations, the wave model is a good enough estimate for the [[Assign]] heuristic to make fast and intelligent decisions without running the full simulation.

## Related

- [[Projected Finish]]
- [[Bottleneck]]
- [[Assign]]
- [[Simulation Overview]]
