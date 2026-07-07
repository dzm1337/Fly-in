import math
import os
import random
import time

import pygame

from src.graph import Graph

SIDEBAR_BG = (30, 30, 30)
SIDEBAR_LINE = (100, 100, 100)
CONN_COLOR = (150, 150, 150)
DRONE_SIZE = 42
ZONE_IMG_SIZE = 52
ZONE_TYPES = ("normal", "blocked", "restricted", "priority", "start", "end")
POKEBALL_CYCLE_SPEED = 0.5  # seconds per pokeball type
COMMANDS = [
    "+/-  Zoom in/out",
    "Scroll  Zoom",
    "Drag  Pan camera",
    "Space  Play/Pause",
    "Left/Right  Prev/Next",
    "Up/Down  Speed +/-",
    "R  Reset view",
    "S  Go to start",
    "E  Go to end",
    "Q  Quit",
]


class Visualizer:
    def __init__(self, graph: Graph, turns: list[dict[int, str]]) -> None:
        self.graph = graph
        self.turns = turns
        self.nb_drones = graph.nb_drones
        self.total_turns = len(turns) - 1

        self.current_turn = 0
        self.is_paused = True
        self.animation_progress = 1.0
        self.animation_speed = 0.01
        self.finishing = False

        self.zoom = 0.85
        self.pan_x = self.pan_y = 0.0
        self.dragging = False
        self.drag_prev = (0, 0)

        pygame.init()
        info = pygame.display.Info()
        self.WIDTH = min(1600, info.current_w - 60)
        self.HEIGHT = min(950, info.current_h - 80)
        self.screen = pygame.display.set_mode(
            (self.WIDTH, self.HEIGHT), pygame.RESIZABLE
        )
        pygame.display.set_caption("FLY-IN  —  Pokemon Visualiser")

        self._assets_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets",
        )
        self.font_zone = pygame.font.SysFont("Arial", 22, bold=True)
        self.font_title = pygame.font.SysFont("Arial", 20)
        self.font_text = pygame.font.SysFont("Arial", 15)
        self.font_small = pygame.font.SysFont("Arial", 13)

        self._scale_x = self._scale_y = 1.0
        self._center_x = self._center_y = 0.0
        self._label_zoom_threshold = 0.6
        self.ZONE_RADIUS = 20

        self._cycling_zones: set[str] = set()

        self._init_layout()
        self._detect_cycling_zones()
        self._load_assets()
        self._compute_scaling()

    def _init_layout(self) -> None:
        self.sidebar_width = max(180, self.WIDTH // 7)
        self.game_width = self.WIDTH - self.sidebar_width

    def _detect_cycling_zones(self) -> None:
        """Zones with color=rainbow cycle through all pokeball images."""
        for name, zone in self.graph.get_zones().items():
            color = getattr(zone, "color", None)
            if color and str(color).lower() == "rainbow":
                self._cycling_zones.add(name)

    # ── Asset loading ─────────────────────────────────────────────────────────

    def _load_assets(self) -> None:
        self._bg_original = self._load_image(
            ["background.png", "background.jpg", "background.jpeg"],
            "Background",
        )
        self._bg = self._make_background()

        drone_img = self._load_image(
            ["pokemon.png", "pokemon.jpg", "drone.png"], "Pokemon/Drone"
        )
        self._drone_base = drone_img or self._make_fallback_drone()

        self._zone_bases: dict[str, tuple[pygame.Surface, pygame.Surface]] = {}
        for zt in ZONE_TYPES:
            closed = self._load_image(
                [f"pokeball_{zt}.png", f"pokeball_{zt}.jpg", "pokeball.png"],
                f"Pokeball closed ({zt})",
            ) or self._make_fallback_pokeball(zt, False)
            opened = self._load_image(
                [
                    f"open_pokeball_{zt}.png",
                    f"open_pokeball_{zt}.jpg",
                    "open_pokeball.png",
                ],
                f"Pokeball open ({zt})",
            ) or self._make_fallback_pokeball(zt, True)
            self._zone_bases[zt] = (closed, opened)

        self._zone_cache: dict[tuple[str, bool, int], pygame.Surface] = {}
        self._drone_cache: dict[int, pygame.Surface] = {}

    def _load_image(
        self, filenames: list[str], label: str
    ) -> pygame.Surface | None:
        for fn in filenames:
            for path in [
                os.path.join("assets", fn),
                os.path.join(self._assets_dir, fn),
            ]:
                try:
                    img = pygame.image.load(path).convert_alpha()
                    print(f"  [visualizer] {label} loaded: {path}")
                    return img
                except (pygame.error, FileNotFoundError):
                    continue
        print(f"  [visualizer] No {label} image found, using fallback")
        return None

    def _clear_caches(self) -> None:
        self._zone_cache.clear()
        self._drone_cache.clear()

    # ── Fallbacks ─────────────────────────────────────────────────────────────

    def _make_background(self) -> pygame.Surface:
        if self._bg_original is not None:
            return pygame.transform.scale(
                self._bg_original, (self.game_width, self.HEIGHT)
            )
        surf = pygame.Surface((self.game_width, self.HEIGHT))
        for y in range(self.HEIGHT):
            t = y / max(self.HEIGHT, 1)
            pygame.draw.line(
                surf,
                (int(5 + 12 * t), int(5 + 10 * t), int(18 + 25 * t)),
                (0, y),
                (self.game_width, y),
            )
        rng = random.Random(42)
        for _ in range(200):
            x, y = (
                rng.randint(0, max(1, self.game_width - 1)),
                rng.randint(0, max(1, self.HEIGHT - 1)),
            )
            b = rng.randint(80, 220)
            sz = rng.choice([1, 1, 1, 2])
            color = (b, b, min(255, b + 20))
            if sz == 1:
                surf.set_at((x, y), color)
            else:
                pygame.draw.circle(surf, color, (x, y), sz)
        return surf

    def _make_fallback_drone(self) -> pygame.Surface:
        surf = pygame.Surface((64, 64), pygame.SRCALPHA)
        c = 32
        for r in range(c, 4, -1):
            pygame.draw.circle(
                surf, (80, 140, 255, int(80 * r / c)), (c, c), r
            )
        for radius, color in [
            (10, (180, 220, 255)),
            (6, (240, 250, 255)),
            (3, (255, 255, 255)),
        ]:
            pygame.draw.circle(surf, color, (c, c), radius)
        return surf

    @staticmethod
    def _pokeball_colors(
        zone_type: str,
    ) -> tuple[tuple[int, ...], tuple[int, ...]]:
        mapping = {
            "normal": ((50, 100, 255), (30, 70, 200)),
            "blocked": ((180, 40, 40), (120, 20, 20)),
            "restricted": ((255, 140, 0), (200, 100, 0)),
            "priority": ((255, 215, 0), (200, 170, 0)),
            "start": ((50, 200, 120), (30, 160, 90)),
            "end": ((220, 50, 80), (180, 30, 60)),
        }
        return mapping.get(zone_type, ((150, 150, 150), (100, 100, 100)))

    def _make_fallback_pokeball(
        self, zone_type: str, is_open: bool
    ) -> pygame.Surface:
        surf = pygame.Surface((64, 64), pygame.SRCALPHA)
        c, r = 32, 30
        top, accent = self._pokeball_colors(zone_type)

        if is_open:
            lighter = tuple(min(v + 60, 255) for v in top)
            pygame.draw.circle(surf, lighter, (c, c), r)
            pygame.draw.rect(surf, (240, 240, 240), (0, c, 64, c))
            pygame.draw.circle(surf, (40, 40, 40), (c, c), r, 3)
            pygame.draw.line(surf, (40, 40, 40), (c - r, c), (c + r, c), 3)
            pygame.draw.circle(surf, (240, 240, 240), (c, c), r // 3 + 4)
            pygame.draw.circle(surf, lighter, (c, c), r // 3)
        else:
            pygame.draw.circle(surf, top, (c, c), r)
            pygame.draw.rect(surf, (240, 240, 240), (0, c, 64, c))
            pygame.draw.circle(surf, (40, 40, 40), (c, c), r, 3)
            pygame.draw.line(surf, accent, (c - r, c), (c + r, c), 4)
            pygame.draw.line(surf, (40, 40, 40), (c - r, c), (c + r, c), 2)
            pygame.draw.circle(surf, (240, 240, 240), (c, c), r // 3 + 4)
            pygame.draw.circle(surf, (40, 40, 40), (c, c), r // 3, 2)
        return surf

    # ── Cached scaled getters ─────────────────────────────────────────────────

    def _get_scaled_drone(self, size: int) -> pygame.Surface:
        if size not in self._drone_cache:
            self._drone_cache[size] = pygame.transform.smoothscale(
                self._drone_base, (size, size)
            )
        return self._drone_cache[size]

    def _get_scaled_zone(
        self, size: int, zone_type: str, is_open: bool
    ) -> pygame.Surface:
        key = (zone_type, is_open, size)
        if key not in self._zone_cache:
            resolved = zone_type if zone_type in self._zone_bases else "normal"
            base = self._zone_bases[resolved][int(is_open)]
            self._zone_cache[key] = pygame.transform.smoothscale(
                base, (size, size)
            )
        return self._zone_cache[key]

    def _get_cycling_zone_surface(
        self, size: int, has_pokemon: bool
    ) -> pygame.Surface:
        idx = int(time.time() / POKEBALL_CYCLE_SPEED) % len(ZONE_TYPES)
        return self._get_scaled_zone(
            size, ZONE_TYPES[idx], is_open=has_pokemon
        )

    # ── Coordinate transforms ─────────────────────────────────────────────────

    def _compute_scaling(self) -> None:
        zones = self.graph.get_zones()
        if not zones:
            return
        xs = [z.coords[0] for z in zones.values()]
        ys = [z.coords[1] for z in zones.values()]
        map_w, map_h = max(max(xs) - min(xs), 1), max(max(ys) - min(ys), 1)
        pad = 100
        self._scale_x = min((self.game_width - pad) / map_w, 150.0)
        self._scale_y = min((self.HEIGHT - pad) / map_h, 150.0)
        self.ZONE_RADIUS = max(
            12, int((self._scale_x + self._scale_y) / 2 * 0.22)
        )
        self._center_x = (min(xs) + max(xs)) / 2.0
        self._center_y = (min(ys) + max(ys)) / 2.0
        self._label_zoom_threshold = 0.6 if len(zones) < 35 else 1.45
        self._clear_caches()

    def _to_screen(self, zx: float, zy: float) -> tuple[int, int]:
        return (
            int(
                (zx - self._center_x) * self._scale_x * self.zoom
                + self.game_width // 2
                + self.pan_x
            ),
            int(
                (zy - self._center_y) * self._scale_y * self.zoom
                + self.HEIGHT // 2
                + self.pan_y
            ),
        )

    def _on_resize(self, w: int, h: int) -> None:
        self.WIDTH, self.HEIGHT = w, h
        self._init_layout()
        self._bg = self._make_background()
        self._compute_scaling()

    # ── Zone helpers ──────────────────────────────────────────────────────────

    def _resolve_zone_type(self, name: str) -> str:
        if name in self._cycling_zones:
            return "cycling"
        if self.graph.start_zone and name == self.graph.start_zone.name:
            return "start"
        if self.graph.end_zone and name == self.graph.end_zone.name:
            return "end"
        zone = self.graph.get_zones().get(name)
        if zone is None:
            return "normal"
        zone_type = getattr(zone, "zone_type", "normal")
        return zone_type if zone_type in ZONE_TYPES else "normal"

    def _occupied_zones(self) -> set[str]:
        occupied: set[str] = set()
        for pos in self.turns[self.current_turn].values():
            if "-" not in pos:
                occupied.add(pos)
            else:
                a, b = pos.split("-", 1)
                if self.animation_progress < 0.2:
                    occupied.add(a)
                if self.animation_progress > 0.8:
                    occupied.add(b)
        return occupied

    def _is_edge_active(self, z1: str, z2: str) -> bool:
        target = frozenset({z1, z2})
        return any(
            "-" in pos and frozenset(pos.split("-", 1)) == target
            for pos in self.turns[self.current_turn].values()
        )

    # ── Drawing ───────────────────────────────────────────────────────────────

    def _draw_connections(self) -> None:
        adj = self.graph.get_adjacency_list()
        done: set[frozenset] = set()
        width = max(1, int(3 * self.zoom))
        zones = self.graph.get_zones()

        for z1, neighbors in adj.items():
            for z2 in neighbors:
                key = frozenset({z1, z2})
                if key in done:
                    continue
                done.add(key)
                zo1, zo2 = zones.get(z1), zones.get(z2)
                if not zo1 or not zo2:
                    continue
                p1, p2 = (
                    self._to_screen(*zo1.coords),
                    self._to_screen(*zo2.coords),
                )
                active = self._is_edge_active(z1, z2)
                pygame.draw.line(
                    self.screen,
                    (180, 190, 255) if active else CONN_COLOR,
                    p1,
                    p2,
                    width + (1 if active else 0),
                )
                cap = self.graph.connections.get((z1, z2), 1)
                if cap > 1:
                    mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
                    lbl = self.font_small.render(
                        f"x{cap}", True, (180, 180, 180)
                    )
                    lr = lbl.get_rect(center=(mx, my))
                    pygame.draw.rect(
                        self.screen,
                        (30, 30, 50),
                        lr.inflate(8, 4),
                        border_radius=3,
                    )
                    self.screen.blit(lbl, lr)

    def _draw_zones(self) -> None:
        img_size = max(16, int(ZONE_IMG_SIZE * self.zoom))
        show_labels = self.zoom >= self._label_zoom_threshold
        occupied = self._occupied_zones()

        for name, zone in self.graph.get_zones().items():
            cx, cy = self._to_screen(*zone.coords)
            zt = self._resolve_zone_type(name)
            has_pokemon = name in occupied

            if zt == "cycling":
                img = self._get_cycling_zone_surface(img_size, has_pokemon)
            else:
                img = self._get_scaled_zone(img_size, zt, is_open=has_pokemon)

            self.screen.blit(img, img.get_rect(center=(cx, cy)))

            if show_labels:
                self._draw_zone_label(name, cx, cy, img_size, zt)

    def _draw_zone_label(
        self, name: str, cx: int, cy: int, img_size: int, zone_type: str
    ) -> None:
        label_bg_colors = {
            "start": (20, 60, 40, 180),
            "end": (60, 20, 30, 180),
            "restricted": (50, 30, 10, 180),
            "priority": (50, 45, 10, 180),
            "blocked": (50, 15, 15, 180),
            "cycling": (40, 20, 60, 180),
            "normal": (20, 20, 20, 160),
        }
        bg_color = label_bg_colors.get(zone_type, (20, 20, 20, 160))

        label = self.font_zone.render(name, True, (255, 255, 255))
        lx = cx - label.get_width() // 2
        ly = cy - img_size // 2 - 24
        bg_rect = label.get_rect(topleft=(lx, ly)).inflate(8, 4)
        bg_surf = pygame.Surface(
            (bg_rect.width, bg_rect.height), pygame.SRCALPHA
        )
        bg_surf.fill(bg_color)
        self.screen.blit(bg_surf, bg_rect.topleft)
        self.screen.blit(label, (lx, ly))

    # ── Drones ────────────────────────────────────────────────────────────────

    def _token_to_screen(self, tok: str) -> tuple[int, int] | None:
        name = tok.split("-", 1)[-1] if "-" in tok else tok
        zone = self.graph.get_zones().get(name)
        return self._to_screen(*zone.coords) if zone else None

    def _get_drone_pos(
        self, did: int, snap: dict, prev_snap: dict | None
    ) -> tuple[int, int] | None:
        tok = snap.get(did, "")
        cur = self._token_to_screen(tok) if tok else None
        if not tok or cur is None:
            return None
        if prev_snap is None or self.animation_progress >= 1.0:
            return cur

        prev = self._token_to_screen(prev_snap.get(did, ""))
        if prev is None or prev == cur:
            return cur

        t = self._ease(self.animation_progress)
        target_name = tok.split("-")[-1] if "-" in tok else tok
        zone = self.graph.get_zones().get(target_name)
        if zone and getattr(zone, "zone_type", "normal") == "restricted":
            t *= t
        return (
            int(prev[0] + (cur[0] - prev[0]) * t),
            int(prev[1] + (cur[1] - prev[1]) * t),
        )

    def _draw_drones(self) -> None:
        snap = self.turns[self.current_turn]
        prev_snap = (
            self.turns[self.current_turn - 1]
            if self.current_turn > 0
            else None
        )

        positions = {
            did: pos
            for did in range(self.nb_drones)
            if (pos := self._get_drone_pos(did, snap, prev_snap)) is not None
        }

        groups: dict[tuple[int, int], list[int]] = {}
        for did, pos in positions.items():
            groups.setdefault((pos[0] // 25, pos[1] // 25), []).append(did)

        for dids in groups.values():
            cx, cy = positions[dids[0]]
            n = len(dids)
            spread = max(12, int(18 * self.zoom))
            for i, did in enumerate(dids):
                if n > 1:
                    angle = (i / n) * 2 * math.pi
                    dx, dy = (
                        int(math.cos(angle) * spread),
                        int(math.sin(angle) * spread),
                    )
                else:
                    dx = dy = 0
                self._blit_drone(cx + dx, cy + dy, did)

    def _blit_drone(self, cx: int, cy: int, did: int) -> None:
        size = max(20, int(DRONE_SIZE * self.zoom))
        scaled = self._get_scaled_drone(size)
        self.screen.blit(scaled, scaled.get_rect(center=(cx, cy)))

        lbl = self.font_small.render(f"P{did + 1}", True, (255, 255, 255))
        lr = lbl.get_rect(center=(cx, cy + size // 2 + 10))
        bg = pygame.Surface((lr.width + 6, lr.height + 2), pygame.SRCALPHA)
        bg.fill((20, 20, 20, 180))
        self.screen.blit(bg, (lr.x - 3, lr.y - 1))
        self.screen.blit(lbl, lr)

    @staticmethod
    def _ease(t: float) -> float:
        return t * t * (3.0 - 2.0 * t)

    # ── Sidebar ───────────────────────────────────────────────────────────────
    #
    def _draw_sidebar(self) -> None:
        sx = self.game_width
        pygame.draw.rect(
            self.screen, SIDEBAR_BG, (sx, 0, self.sidebar_width, self.HEIGHT)
        )
        pygame.draw.line(
            self.screen, SIDEBAR_LINE, (sx, 0), (sx, self.HEIGHT), 2
        )

        y = 15

        def text(msg: str, color: tuple, font=None) -> None:
            nonlocal y
            s = (font or self.font_title).render(msg, True, color)
            self.screen.blit(s, (sx + 10, y))
            y += s.get_height() + 4

        text("FLY-IN Pokemon Edition", (100, 200, 255))
        text(f"Turn: {self.current_turn}/{self.total_turns}", (255, 255, 255))

        paused = self.is_paused and not self.finishing
        text(
            f"Status: {'PAUSED' if paused else 'PLAYING'}",
            (255, 100, 100) if paused else (100, 255, 100),
        )
        text(f"Speed: {round(self.animation_speed * 100, 1)}", (200, 200, 200))

        y += 4
        text("Zone types:", (200, 200, 200))

        icon_size = 18
        legend = [
            ("start", "Start zone", (50, 200, 120)),
            ("end", "End zone", (220, 50, 80)),
            ("cycling", "Rainbow (cycling)", (200, 150, 255)),
            ("normal", "Normal", (50, 100, 255)),
            ("restricted", "Restricted", (255, 140, 0)),
            ("priority", "Priority", (255, 215, 0)),
            ("blocked", "Blocked", (180, 40, 40)),
        ]

        for zt, label, color in legend:
            if zt == "start":
                has_type = self.graph.start_zone is not None
            elif zt == "end":
                has_type = self.graph.end_zone is not None
            elif zt == "cycling":
                has_type = len(self._cycling_zones) > 0
            else:
                has_type = any(
                    self._resolve_zone_type(n) == zt
                    for n in self.graph.get_zones()
                )

            if not has_type:
                continue

            if zt == "cycling":
                icon = self._get_cycling_zone_surface(icon_size, False)
            else:
                icon = self._get_scaled_zone(icon_size, zt, is_open=False)
            icon_rect = icon.get_rect(topleft=(sx + 10, y))
            self.screen.blit(icon, icon_rect)

            lbl = self.font_text.render(label, True, color)
            self.screen.blit(
                lbl,
                (
                    sx + 10 + icon_size + 6,
                    y + (icon_size - lbl.get_height()) // 2,
                ),
            )
            y += max(icon_size, lbl.get_height()) + 4

        y += 8
        text("Commands:", (200, 200, 200))
        for cmd in COMMANDS:
            text(cmd, (180, 180, 180), self.font_text)

        y += 8
        pygame.draw.line(
            self.screen,
            SIDEBAR_LINE,
            (sx + 10, y),
            (sx + self.sidebar_width - 10, y),
        )
        y += 10
        text("Pokemon:", (200, 200, 200))

        end_name = self.graph.end_zone.name if self.graph.end_zone else ""
        snap = self.turns[self.current_turn]
        max_visible = max(1, (self.HEIGHT - y - 30) // 18)

        for did in range(min(self.nb_drones, max_visible)):
            tok = snap.get(did, "?")
            if tok == end_name:
                msg, color = "CAPTURED!", (100, 255, 100)
            elif "-" in tok:
                msg, color = f"-> {tok.split('-', 1)[1]}", (255, 200, 100)
            else:
                msg, color = f"at {tok}", (200, 200, 200)
            text(f"P{did + 1}: {msg}", color, self.font_text)

        if self.nb_drones > max_visible:
            text(
                f"... +{self.nb_drones - max_visible} more",
                (140, 140, 140),
                self.font_small,
            )

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self) -> None:
        clock = pygame.time.Clock()
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.VIDEORESIZE:
                    self._on_resize(event.w, event.h)
                    self.screen = pygame.display.set_mode(
                        (self.WIDTH, self.HEIGHT), pygame.RESIZABLE
                    )
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        self.dragging, self.drag_prev = True, event.pos
                    elif event.button in (4, 5):
                        factor = 1.1 if event.button == 4 else 1 / 1.1
                        self.zoom = max(0.3, min(4.0, self.zoom * factor))
                        self._clear_caches()
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.dragging = False
                elif event.type == pygame.MOUSEMOTION and self.dragging:
                    self.pan_x += event.pos[0] - self.drag_prev[0]
                    self.pan_y += event.pos[1] - self.drag_prev[1]
                    self.drag_prev = event.pos
                elif event.type == pygame.KEYDOWN:
                    self._handle_key(event.key)

            keys = pygame.key.get_pressed()
            if any(
                keys[k]
                for k in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS)
            ):
                self.zoom = min(self.zoom * 1.02, 4.0)
                self._clear_caches()
            if any(keys[k] for k in (pygame.K_MINUS, pygame.K_KP_MINUS)):
                self.zoom = max(self.zoom / 1.02, 0.3)
                self._clear_caches()

            self._update_playback()

            self.screen.blit(self._bg, (0, 0))
            self._draw_connections()
            self._draw_zones()
            self._draw_drones()
            self._draw_sidebar()
            pygame.display.flip()
            clock.tick(60)

        pygame.quit()

    def _update_playback(self) -> None:
        if self.is_paused and not self.finishing:
            return
        self.animation_progress = min(
            1.0, self.animation_progress + self.animation_speed
        )
        if self.animation_progress < 1.0:
            return
        if self.finishing:
            self.finishing, self.is_paused = False, True
        elif self.current_turn < self.total_turns:
            self.current_turn += 1
            self.animation_progress = 0.0
            if self.current_turn >= self.total_turns:
                self.finishing = True
        else:
            self.is_paused = True

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_SPACE:
            if self.finishing:
                self.finishing, self.animation_progress, self.is_paused = (
                    False,
                    1.0,
                    True,
                )
                return
            if self.current_turn >= self.total_turns:
                self.current_turn, self.animation_progress = 0, 0.0
            self.is_paused = not self.is_paused
        elif key == pygame.K_LEFT:
            self.finishing, self.is_paused = False, True
            self.current_turn = max(0, self.current_turn - 1)
            self.animation_progress = 1.0
        elif key == pygame.K_RIGHT:
            self.finishing, self.is_paused = False, True
            self.current_turn = min(self.total_turns, self.current_turn + 1)
            self.animation_progress = 1.0
        elif key == pygame.K_UP:
            self.animation_speed = min(self.animation_speed + 0.005, 0.1)
        elif key == pygame.K_DOWN:
            self.animation_speed = max(self.animation_speed - 0.005, 0.01)
        elif key == pygame.K_r:
            self.zoom, self.pan_x, self.pan_y = 0.85, 0.0, 0.0
            self._clear_caches()
        elif key == pygame.K_s:
            self.finishing, self.is_paused = False, True
            self.current_turn, self.animation_progress = 0, 1.0
        elif key == pygame.K_e:
            self.finishing, self.is_paused = False, True
            self.current_turn, self.animation_progress = self.total_turns, 1.0
        elif key in (pygame.K_q, pygame.K_ESCAPE):
            pygame.event.post(pygame.event.Event(pygame.QUIT))


def run_visualizer(graph: Graph, turns: list[dict[int, str]]) -> None:
    Visualizer(graph, turns).run()
