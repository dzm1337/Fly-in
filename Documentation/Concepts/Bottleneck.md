---
title: Bottleneck
tags: [fly-in, algorithm, capacity]
---

# Bottleneck

## What is it?

A bottleneck is the **most restrictive point** along a path.

It determines how many drones can flow through a path simultaneously, regardless of how wide the rest of the path is.

## Analogy

Imagine a highway that is 4 lanes wide, but has one section that narrows to 1 lane.

No matter how wide the rest of the road is, only 1 car can pass through at a time. That narrow section is the bottleneck.

## Two types of bottleneck

### Zone Bottleneck

The minimum `max_drones` among all **internal zones** of the path.

- Ignores `start` and `end` (they have no capacity limit)
- Looks at every zone in between

Example:
```
path = [start, A, B, C, end]
A.max_drones = 3
B.max_drones = 1 ← bottleneck
C.max_drones = 2

zone_bottleneck = 1
```

### Link Bottleneck

The minimum `max_link_capacity` among all **connections** of the path.

Example:
```
path = [start, A, B, C, end]
start → A capacity = 3
A → B capacity = 1 ← bottleneck
B → C capacity = 2
C → end capacity = 4

link_bottleneck = 1
```

### Path Bottleneck

The overall bottleneck of a path is the minimum between the two:

```
path_bottleneck = min(zone_bottleneck, link_bottleneck)
```

This is the **real capacity** of the path — how many drones can move through it simultaneously.

## Why it matters

The bottleneck is used in two places:

### 1. Projected Finish

To estimate when the last drone on a path will arrive:

```
waves = ceil(drones_on_path / path_bottleneck)
finish = path_cost + waves - 1
```
	
A path with a high bottleneck can handle many drones efficiently. A path with a low bottleneck becomes slow with many drones.

See also: [[Wave Model]], [[Projected Finish]]

### 2. Drone Assignment

To decide which path should receive the next drone.

A path with a higher bottleneck is generally preferred when many drones need to be routed.

See also: [[Assign]]

## Example

Two paths, 6 drones:

| Path | Cost | Bottleneck | Waves | Finish |
|---|---|---|---|---|
| A | 4 | 1 | 6 | 9 |
| B | 5 | 3 | 2 | 6 |

Even though path A is shorter, path B finishes earlier because its bottleneck is much larger.

## Special cases

### No internal zones

If the path goes directly from `start` to `end` with no intermediate zones, `zone_bottleneck` returns `∞`.

In this case, only `link_bottleneck` matters.

### No capacity metadata

If a connection has no `max_link_capacity` defined, the default value is `1`.

## Related

- [[Wave Model]]
- [[Projected Finish]]
- [[Assign]]
- [[Zone Types]]
