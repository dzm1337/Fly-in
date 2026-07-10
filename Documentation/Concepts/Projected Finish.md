---
title: Projected Finish
tags: [fly-in, algorithm, assignment]
---

# Projected Finish

## What is it?

The projected finish is an **estimate of when the last drone assigned to a path will arrive** at the end zone.

It is used during the [[Assign]] step to compare candidate paths and decide which one should receive the next drone.

## Formula

```
capacity = path_bottleneck
waves = (drones_on_path + capacity - 1) // capacity
finish = path_cost + waves - 1
```

## Breaking it down

### capacity

How many drones can flow through the path simultaneously:
```
capacity = min(zone_bottleneck, link_bottleneck)
```

See also: [[Bottleneck]]

### waves

How many groups of drones are needed to send all assigned drones through the path.

If the path has `capacity = 2` and `3 drones`:
```
wave 1: drone 1, drone 2
wave 2: drone 3
```

Calculated using integer ceiling division without `math.ceil`:

```python
waves = (drones_on_path + capacity - 1) // capacity
```

**Why this works:**

Normal integer division always rounds down:
```
5 // 2 = 2   ← wrong, we need 3
```

Adding `capacity - 1` before dividing forces the rounding up:
```
(5 + 2 - 1) // 2
= 6 // 2
= 3  ✅
```

If drones is perfectly divisible by capacity:
```
(4 + 2 - 1) // 2
= 5 // 2
= 2  ✅
```

The `+ capacity - 1` acts as a nudge that pushes any remainder over the next integer boundary before the floor division happens.

**General rule:**
```
ceil(a / b) == (a + b - 1) // b
```

See also: [[Wave Model]]

### finish

The estimated turn when the last drone arrives:
```
finish = path_cost + waves - 1
```

The `-1` accounts for the fact that the first wave is already included in the base path cost. Only subsequent waves add extra turns.

| waves | extra turns | finish |
|---|---|---|
| 1 | 0 | path_cost |
| 2 | 1 | path_cost + 1 |
| 3 | 2 | path_cost + 2 |

## Example

```
path_cost = 4
capacity  = 2
drones    = 5

waves  = (5 + 2 - 1) // 2 = 3
finish = 4 + 3 - 1        = 6
```

**Turn by turn:**
```
turn 1: drone 1, drone 2 enter path
turn 2: drone 3, drone 4 enter path
turn 3: drone 5 enters path
turn 4: drone 1, drone 2 arrive ✅
turn 5: drone 3, drone 4 arrive ✅
turn 6: drone 5 arrives         ✅
```

Last drone arrives at turn 6. ✅

## Why not simulate exactly?

Running a full [[Simulation Overview|Simulation]] for every candidate path and every drone placement would be extremely expensive.

The projected finish is a cheap approximation that allows the [[Assign]] step to make fast decisions without running the full simulation engine.

It is not perfect — the real simulation may differ due to:
- Waiting caused by zone conflicts
- Restricted zones adding transit turns
- Swap mechanics between drones

But it is good enough to guide the assignment heuristic toward better solutions.

## Role in the key

In the [[Assign]] scoring key, projected finish is the primary criterion:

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

- [[Wave Model]]
- [[Bottleneck]]
- [[Assign]]
- [[Simulation Overview]]
