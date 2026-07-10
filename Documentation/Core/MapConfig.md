---
title: MapConfig
tags: [fly-in, core, file-io]
---

# MapConfig

## What is it?

`MapConfig` is a utility class responsible for **loading and preprocessing the map file** before the [[Parser]] validates it.

It handles:
- Reading the file from disk
- Stripping comments and empty lines
- Splitting lines into parameter name and value

## Responsibilities

### 1. File Loading

Reads the map file line by line and returns a list of `(line_number, content)` tuples.

Comments (starting with `#`) are stripped before processing. Empty lines are ignored.

```python
def load(self) -> list[tuple[int, str]]:
```

**Example input file:**

```
# this is a comment
nb_drones: 5
start_hub: hub 0 0
hub: roof1 3 4  # inline comment
```

**Result:**

```python
[
    (1, "nb_drones: 5"),
    (2, "start_hub: hub 0 0"),
    (3, "hub: roof1 3 4"),
]
```

### 2. Line Splitting

Splits a line into its parameter name and value at the first `:`.

```python
@staticmethod
def split_line(line_num: int, content: str) -> tuple[str, int]:
```

**Example:**

```
"nb_drones: 5"  →  ("nb_drones", "5")
"hub: roof1 3 4"  →  ("hub", "roof1 3 4")
```

Raises a `KeyError` if the line does not contain `:`.

## What it does NOT do

`MapConfig` does not validate the content of the lines. That is the responsibility of the [[Parser]].

`MapConfig` only handles:
- File I/O
- Comment stripping
- Basic line splitting

## Error handling

**File not found / Permission error**

If the file cannot be opened, the program prints the error and exits immediately.

```python
except (FileNotFoundError, PermissionError) as e:
    print(e)
    exit(1)
```

## Example

**Map file:**

```
# drone routing map
nb_drones: 3       # 3 drones
start_hub: hub 0 0
hub: roof1 3 4
connection: hub-roof1
```

**After `load()`:**

```python
[
    (1, "nb_drones: 3"),
    (2, "start_hub: hub 0 0"),
    (3, "hub: roof1 3 4"),
    (4, "connection: hub-roof1"),
]
```

**After `split_line()` on each:**

```python
("nb_drones", "3")
("start_hub", "hub 0 0")
("hub", "roof1 3 4")
("connection", "hub-roof1")
```

## Related

- [[Parser]]
- [[Graph]]
