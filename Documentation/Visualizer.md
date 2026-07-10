---
title: Visualizer
tags: [fly-in, visualization, ui]
---

# Visualizer

## What is it?

The `Visualizer` is a **pygame-based graphical interface** that animates the drone simulation turn by turn.

It receives the graph and the simulation turn snapshots, and renders everything in real time with smooth animations and interactive controls.

## How it is launched

```python
run_visualizer(graph, simulation.turns)
```

This instantiates a Visualizer and calls `.run()` which starts the main pygame event loop.

## Constants

```python
SIDEBAR_BG = (30, 30, 30)           # sidebar background color
SIDEBAR_LINE = (100, 100, 100)      # sidebar border color
CONN_COLOR = (150, 150, 150)        # default connection line color
DRONE_SIZE = 42                     # base drone sprite size in pixels
ZONE_IMG_SIZE = 52                  # base zone pokeball size in pixels
POKEBALL_CYCLE_SPEED = 0.5          # seconds per frame for rainbow zones
```

## Initialization — `__init__`

Sets up the entire visualizer:

**Playback state:**
```python
self.current_turn = 0               # which turn is displayed
self.is_paused = True               # starts paused
self.animation_progress = 1.0       # 0.0 = start, 1.0 = end
self.animation_speed = 0.01         # how fast animation_progress advances
self.finishing = False              # True when last turn is playing
```

**Camera state:**
```python
self.zoom = 0.85                    # default zoom level
self.pan_x = self.pan_y = 0.0       # camera offset in pixels
self.dragging = False               # True when mouse is held for panning
self.drag_prev = (0, 0)             # last mouse position during drag
```

**Image caches:**
```python
self._zone_cache: dict[tuple[str, bool, int], pygame.Surface]
self._drone_cache: dict[int, pygame.Surface]
```

Avoid rescaling images every frame. Cache is invalidated when zoom changes.

**Startup sequence:**
```
pygame.init()
  → _init_layout()           compute sidebar and game area widths
  → _detect_cycling_zones()  find zones with color=rainbow
  → _load_assets()           load all images from assets/
  → _compute_scaling()       fit graph coordinates to screen
```

## Layout — `_init_layout`

Divides the screen into two areas:

```
┌─────────────────────────┬──────────┐
│                         │          │
│       game area         │ sidebar  │
│                         │          │
└─────────────────────────┴──────────┘
```

```python
self.sidebar_width = max(180, self.WIDTH // 7)
self.game_width = self.WIDTH - self.sidebar_width
```

## Rainbow zones — `_detect_cycling_zones`

Zones with `color=rainbow` in their metadata are stored in `self._cycling_zones`.

These zones cycle through all pokeball types over time instead of showing a fixed image.

## Background — `_make_background`

Generates a procedural starfield if no background image is found:
- A vertical gradient from dark blue-black at the top to slightly lighter at the bottom
- 200 randomly placed stars (dots or small circles)
- Same random seed every time (Random(42)) for consistency

## Asset loading — `_load_assets`

Loads all required images from the `assets/` folder:

```python
self._drone_base            # pokemon.png
self._zone_bases[zone_type] # (pokeball_<type>.png, open_pokeball_<type>.png)
```

For each zone type:
- `pokeball_<type>.png` → closed pokeball (empty zone)
- `open_pokeball_<type>.png` → open pokeball (occupied zone)

If any required image is missing, raises `FileNotFoundError`.

## Image scaling — cache system

Images are never rescaled on the fly during rendering. Instead, they are cached after the first scale:

```python
def _get_scaled_zone(self, size, zone_type, is_open) -> Surface:
    key = (zone_type, is_open, size)
    if key not in self._zone_cache:
        self._zone_cache[key] = smoothscale(base, (size, size))
    return self._zone_cache[key]
```

Same pattern for drones via `_get_scaled_drone()`. Cache is cleared with `_clear_caches()` whenever zoom changes.

## Coordinate system — `_compute_scaling` and `_to_screen`

Zone coordinates in the map file are arbitrary integers. `_compute_scaling` fits them to the screen:

```python
scale_x = (game_width - padding) / map_width
scale_y = (screen_height - padding) / map_height
center_x = (min_x + max_x) / 2
center_y = (min_y + max_y) / 2
```

`_to_screen` converts a zone coordinate to screen pixels:

```python
screen_x = (zone_x - center_x) * scale_x * zoom + game_width // 2 + pan_x
screen_y = (zone_y - center_y) * scale_y * zoom + height // 2 + pan_y
```

This ensures the graph is always centered on screen regardless of the original map coordinates.

## Drawing — connections — `_draw_connections`

- Iterates all adjacency pairs (each edge drawn once using a frozenset)
- Draws a gray line between zone screen positions
- If `max_link_capacity > 1`, draws a small x2 / x3 label at the midpoint of the connection

## Drawing — zones — `_draw_zones`

For each zone:
1. Converts zone coordinates to screen position via `_to_screen`
2. Resolves zone type via `_resolve_zone_type`:
   - cycling if zone has `color=rainbow`
   - start or end if it matches graph start/end
   - otherwise uses `zone.zone_type`
3. Checks if zone is occupied this turn via `_occupied_zones`
4. Renders closed pokeball if empty, open pokeball if occupied
5. Draws name label above the pokeball if zoom is high enough

## Drawing — zone labels — `_draw_zone_label`

Draws a semi-transparent colored rectangle behind the zone name.

Label background color depends on zone type, defined in `LABEL_BG`:

```python
LABEL_BG = {
    "start":      (20, 60, 40, 180),
    "end":        (60, 20, 30, 180),
    "restricted": (50, 30, 10, 180),
    "priority":   (50, 45, 10, 180),
    "blocked":    (50, 15, 15, 180),
    "cycling":    (40, 20, 60, 180),
    "normal":     (20, 20, 20, 160),
}
```

Labels only appear when `zoom >= _label_zoom_threshold`.

## Drawing — drones — `_draw_drones`

For each drone:
1. Calls `_get_drone_pos` to get interpolated screen position
2. Groups drones that are in the same screen cell (pos // 25)
3. If multiple drones share a cell, spreads them in a circle using trigonometry:

```python
angle = (i / n) * 2 * math.pi
dx = cos(angle) * spread
dy = sin(angle) * spread
```

4. Calls `_blit_drone` to render sprite + label (P1, P2, etc.)

## Animation — `_get_drone_pos`

Interpolates drone position between previous and current turn:

```python
t = _ease(animation_progress)
x = prev_x + (cur_x - prev_x) * t
y = prev_y + (cur_y - prev_y) * t
```

For drones moving toward a restricted zone, applies extra quadratic slowdown:

```python
t *= t  # slower approach
```

## Easing — `_ease`

```python
def _ease(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)
```

Smooth-step function:
- Starts slow
- Accelerates in the middle
- Decelerates at the end

Makes drone movement feel natural instead of linear.

## Occupied zones — `_occupied_zones`

Returns the set of zone names that have at least one drone in the current turn snapshot.

For drones in transit ("source-destination" format):
- If `animation_progress < 0.2` → counts source as occupied
- If `animation_progress > 0.8` → counts destination as occupied

This makes pokeballs open and close at the right moment during animation.

## Sidebar — `_draw_sidebar`

Renders the right panel with:

| Section | Content |
|---|---|
| Header | Title, current turn, play/pause status, speed |
| Zone legend | Icon + label for each zone type present in the map |
| Commands | List of keyboard shortcuts |
| Pokemon list | Per-drone status (at zone / in transit / captured) |

**Drone status messages:**

```python
tok == end_name  → "CAPTURED!"           green
"-" in tok       → "-> <destination>"    orange
else             → "at <zone>"           gray
```

Only shows as many drones as fit vertically. If more drones exist, shows `... +N more`.

## Playback — `_update_playback`

Called every frame. Advances `animation_progress` by `animation_speed` each frame.

When `animation_progress` reaches 1.0:
- If finishing: marks last turn as done, pauses
- Otherwise: advances `current_turn`, resets `animation_progress` to 0.0
- If last turn reached: sets `finishing = True`

## Input — `_handle_key`

| Key | Action |
|---|---|
| Space | Play / Pause (resets to start if at end) |
| Left | Go to previous turn, pause |
| Right | Go to next turn, pause |
| Up | Increase speed (+0.005, max 0.1) |
| Down | Decrease speed (-0.005, min 0.01) |
| R | Reset zoom to 0.85 and pan to (0, 0) |
| S | Jump to first turn, pause |
| E | Jump to last turn, pause |
| Q / Escape | Post QUIT event |

Zoom keys (+, -, scroll) are handled in the main loop as held keys (continuous zoom while held).

## Main loop — `run`

Runs at 60 FPS using `clock.tick(60)`.

Each frame:

```
1. process events (quit, resize, mouse, keyboard)
2. handle held zoom keys
3. _update_playback()
4. blit background
5. _draw_connections()
6. _draw_zones()
7. _draw_drones()
8. _draw_sidebar()
9. pygame.display.flip()
```

## Window resize — `_on_resize`

When the window is resized:
- Updates WIDTH and HEIGHT
- Recomputes layout via `_init_layout`
- Regenerates background via `_make_background`
- Recomputes coordinate scaling via `_compute_scaling`

## Related

- [[Simulation Overview]]
- [[Zone Types]]
- [[Graph]]
- [[Movement Rules]]
