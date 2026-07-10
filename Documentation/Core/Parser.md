---
title: Parser
tags: [fly-in, core, validation]
---

# Parser

## What is it?

The `Parser` is responsible for **reading, validating and building the graph** from a map file.

It uses [[MapConfig]] to load the raw lines and then validates each line according to the rules defined in the subject.

If any rule is violated, the program stops immediately with a clear error message indicating the line and cause.

## Responsibilities

### 1. Validate structure
- First line must be `nb_drones`
- Exactly one `start_hub` and one `end_hub`
- All other lines must be `hub` or `connection`

### 2. Validate zones
- Unique names
- Valid integer coordinates
- No dashes or spaces in zone names
- Valid zone type (`normal`, `blocked`, `restricted`, `priority`)
- Valid metadata syntax (`key=value`)
- Positive integer capacity values

### 3. Validate connections
- Both zones must already be defined
- No duplicate connections
- Valid `max_link_capacity` if specified

### 4. Build the graph
- Creates [[Zone]] objects with metadata
- Calls [[Graph]] methods to register zones and connections

## Flow

```
map file
  ↓
MapConfig.load() → list of (line_num, content)
  ↓
split_line() → (param_name, param_value)
  ↓
_handle_nb_drones() → graph.add_drones()
_handle_hub() → graph.add_zone()
_handle_connection() → graph.add_adjacency()
  ↓
Graph (ready to use)
```

## Validation rules

### nb_drones
- Must be the first line
- Must be a positive integer

### Zones (hub, start_hub, end_hub)
- Must have: `<name> <x> <y>`
- Name must not contain `-` or spaces
- Name must be unique
- Coordinates must be integers
- `start_hub` and `end_hub` must have different coordinates
- Metadata is optional but must be syntactically valid

### Connections
- Format: `<zone1>-<zone2>`
- Both zones must be defined before the connection
- No duplicate connections (`a-b` and `b-a` are duplicates)
- `max_link_capacity` must be a positive integer if specified

### Metadata

Valid metadata keys:

| Key | Valid for | Rule |
|---|---|---|
| zone | hub | Must be one of: `normal`, `blocked`, `restricted`, `priority` |
| color | hub | Must be alphabetic |
| max_drones | hub | Must be a positive integer |
| max_link_capacity | connection | Must be a positive integer |

## Error messages

All errors follow the format:

```
ERROR: line <N> — <cause>
```

**Examples:**

```
ERROR: line 3 — Duplicate zone name: 'roof1'
ERROR: line 7 — Zone type must be one of: normal, blocked, restricted, priority
ERROR: line 12 — Connection references undefined zone: 'unknown-roof1'
ERROR: line 15 — The same connection must not appear more than once [ hub-roof1 ]
```

## Example

**Map file:**

```
nb_drones: 3
start_hub: hub 0 0 [color=green]
end_hub: goal 10 10 [color=yellow]
hub: roof1 3 4 [zone=restricted color=red]
hub: roof2 6 2 [zone=normal max_drones=2]
connection: hub-roof1
connection: roof1-roof2
connection: roof2-goal [max_link_capacity=2]
```

**Result:**

```python
graph.nb_drones = 3
graph.start_zone = Zone("hub", (0, 0))
graph.end_zone   = Zone("goal", (10, 10))
graph.zones = {
    "hub":   Zone("hub",   (0, 0)),
    "goal":  Zone("goal",  (10, 10)),
    "roof1": Zone("roof1", (3, 4),  zone_type="restricted"),
    "roof2": Zone("roof2", (6, 2),  max_drones=2),
}
graph.connections = {
    ("hub",   "roof1"): 1,
    ("roof1", "hub"):   1,
    ("roof1", "roof2"): 1,
    ("roof2", "roof1"): 1,
    ("roof2", "goal"):  2,
    ("goal",  "roof2"): 2,
}
```

## Related

- [[MapConfig]]
- [[Graph]]
- [[Zone]]
- [[Zone Types]]
