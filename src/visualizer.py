import math
import os
import random

import pygame

from src.graph import Graph

SIDEBAR_BG = (30, 30, 30)
SIDEBAR_LINE = (100, 100, 100)
CONN_COLOR = (150, 150, 150)

DRONE_SIZE = 42
ZONE_IMG_SIZE = 52


class Visualizer:
    def __init__(self, graph: Graph, turns: list[dict[int, str]]) -> None:
        self.graph = graph
        self.turns = turns
        self.nb_drones = graph.nb_drones
        self.total_turns = len(turns) - 1

        # playback
        self.current_turn = 0
        self.is_paused = True
        self.animation_progress: float = 1.0
        self.animation_speed: float = 0.01
        self.finishing: bool = False

        # camera
        self.zoom: float = 0.85
        self.pan_x: float = 0.0
        self.pan_y: float = 0.0
        self.dragging: bool = False
        self.drag_prev: tuple[int, int] = (0, 0)

        # screen
        pygame.init()
        info = pygame.display.Info()
        self.WIDTH = min(1600, info.current_w - 60)
        self.HEIGHT = min(950, info.current_h - 80)
        self.screen = pygame.display.set_mode(
            (self.WIDTH, self.HEIGHT),
            pygame.RESIZABLE,
        )
        pygame.display.set_caption("FLY-IN  —  Pokemon Visualiser")

        self.sidebar_width = max(180, self.WIDTH // 7)
        self.game_width = self.WIDTH - self.sidebar_width

        self._assets_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets",
        )

        # fonts
        self.font_zone = pygame.font.SysFont("Arial", 22, bold=True)
        self.font_title = pygame.font.SysFont("Arial", 20)
        self.font_text = pygame.font.SysFont("Arial", 15)
        self.font_small = pygame.font.SysFont("Arial", 13)

        # scaling
        self._scale_x: float = 1.0
        self._scale_y: float = 1.0
        self._center_x: float = 0.0
        self._center_y: float = 0.0
        self._label_zoom_threshold: float = 0.6
        self.ZONE_RADIUS: int = 20

        # ── Load assets ──────────────────────────────────────────────────

        self._bg_original = self._load_image(
            ["background.png", "background.jpg", "background.jpeg"],
            "Background",
        )
        self._bg = self._scale_background()

        self._drone_base = self._load_image(
            ["pokemon.png", "pokemon.jpg", "drone.png"],
            "Pokemon/Drone",
        )
        if self._drone_base is None:
            self._drone_base = self._make_fallback_drone()

        # zone types we support
        self._zone_types = [
            "normal",
            "blocked",
            "restricted",
            "priority",
            "start",
            "end",
        ]

        # load closed + open pokeball per type
        self._closed_bases: dict[str, pygame.Surface | None] = {}
        self._open_bases: dict[str, pygame.Surface | None] = {}

        for zt in self._zone_types:
            self._closed_bases[zt] = self._load_image(
                [f"pokeball_{zt}.png", f"pokeball_{zt}.jpg", "pokeball.png"],
                f"Pokeball closed ({zt})",
            )
            self._open_bases[zt] = self._load_image(
                [
                    f"open_pokeball_{zt}.png",
                    f"open_pokeball_{zt}.jpg",
                    "open_pokeball.png",
                ],
                f"Pokeball open ({zt})",
            )

        # caches: {zone_type: {size: Surface}}
        self._drone_cache: dict[int, pygame.Surface] = {}
        self._closed_caches: dict[str, dict[int, pygame.Surface]] = {
            zt: {} for zt in self._zone_types
        }
        self._open_caches: dict[str, dict[int, pygame.Surface]] = {
            zt: {} for zt in self._zone_types
        }

        self._compute_scaling()

    # ── Image loader ──────────────────────────────────────────────────────────

    def _load_image(
        self,
        filenames: list[str],
        label: str,
    ) -> pygame.Surface | None:
        for filename in filenames:
            for path in [
                os.path.join("assets", filename),
                os.path.join(self._assets_dir, filename),
            ]:
                try:
                    img = pygame.image.load(path).convert_alpha()
                    print(f"  [visualizer] {label} loaded: {path}")
                    return img
                except (pygame.error, FileNotFoundError) as e:
                    print(e)
                    continue
        print(f"  [visualizer] No {label} image found, using fallback")
        return None

    # ── Fallbacks ─────────────────────────────────────────────────────────────

    def _scale_background(self) -> pygame.Surface:
        if self._bg_original is not None:
            return pygame.transform.scale(
                self._bg_original,
                (self.game_width, self.HEIGHT),
            )
        return self._make_fallback_background()

    def _make_fallback_background(self) -> pygame.Surface:
        surf = pygame.Surface((self.game_width, self.HEIGHT))
        for y in range(self.HEIGHT):
            t = y / max(self.HEIGHT, 1)
            r = int(5 + 12 * t)
            g = int(5 + 10 * t)
            b = int(18 + 25 * t)
            pygame.draw.line(surf, (r, g, b), (0, y), (self.game_width, y))
        rng = random.Random(42)
        for _ in range(200):
            x = rng.randint(0, max(1, self.game_width - 1))
            y = rng.randint(0, max(1, self.HEIGHT - 1))
            brightness = rng.randint(80, 220)
            sz = rng.choice([1, 1, 1, 2])
            color = (brightness, brightness, min(255, brightness + 20))
            if sz == 1:
                surf.set_at((x, y), color)
            else:
                pygame.draw.circle(surf, color, (x, y), sz)
        return surf

    def _make_fallback_drone(self) -> pygame.Surface:
        size = 64
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        for r in range(c, 4, -1):
            alpha = int(80 * (r / c))
            pygame.draw.circle(surf, (80, 140, 255, alpha), (c, c), r)
        pygame.draw.circle(surf, (180, 220, 255), (c, c), 10)
        pygame.draw.circle(surf, (240, 250, 255), (c, c), 6)
        pygame.draw.circle(surf, (255, 255, 255), (c, c), 3)
        return surf

    def _make_fallback_pokeball(
        self,
        zone_type: str,
        is_open: bool,
    ) -> pygame.Surface:
        size = 64
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        r = c - 2

        type_colors = {
            "normal": (50, 100, 255),
            "blocked": (220, 50, 50),
            "restricted": (255, 165, 0),
            "priority": (50, 200, 50),
            "start": (50, 200, 120),
            "end": (200, 50, 50),
        }
        top_color = type_colors.get(zone_type, (150, 150, 150))

        if is_open:
            lighter = tuple(min(c + 60, 255) for c in top_color)
            pygame.draw.circle(surf, lighter, (c, c), r)
            pygame.draw.rect(surf, (240, 240, 240), (0, c, size, c))
            pygame.draw.circle(surf, (40, 40, 40), (c, c), r, 3)
            pygame.draw.line(surf, (40, 40, 40), (c - r, c), (c + r, c), 3)
            pygame.draw.circle(surf, (240, 240, 240), (c, c), r // 3 + 4)
            pygame.draw.circle(surf, lighter, (c, c), r // 3)
        else:
            pygame.draw.circle(surf, top_color, (c, c), r)
            pygame.draw.rect(surf, (240, 240, 240), (0, c, size, c))
            pygame.draw.circle(surf, (40, 40, 40), (c, c), r, 3)
            pygame.draw.line(surf, (40, 40, 40), (c - r, c), (c + r, c), 3)
            pygame.draw.circle(surf, (240, 240, 240), (c, c), r // 3 + 4)
            pygame.draw.circle(surf, (40, 40, 40), (c, c), r // 3, 2)

        return surf

    # ── Cached scaled getters ─────────────────────────────────────────────────

    def _get_scaled_drone(self, size: int) -> pygame.Surface:
        if size not in self._drone_cache:
            self._drone_cache[size] = pygame.transform.smoothscale(
                self._drone_base,
                (size, size),
            )
        return self._drone_cache[size]

    def _get_scaled_zone(
        self,
        size: int,
        zone_type: str,
        is_open: bool,
    ) -> pygame.Surface:
        if is_open:
            cache = self._open_caches.setdefault(zone_type, {})
            base = self._open_bases.get(zone_type)
            if size not in cache:
                if base is not None:
                    cache[size] = pygame.transform.smoothscale(
                        base,
                        (size, size),
                    )
                else:
                    fb = self._make_fallback_pokeball(zone_type, True)
                    cache[size] = pygame.transform.smoothscale(
                        fb,
                        (size, size),
                    )
            return cache[size]
        else:
            cache = self._closed_caches.setdefault(zone_type, {})
            base = self._closed_bases.get(zone_type)
            if size not in cache:
                if base is not None:
                    cache[size] = pygame.transform.smoothscale(
                        base,
                        (size, size),
                    )
                else:
                    fb = self._make_fallback_pokeball(zone_type, False)
                    cache[size] = pygame.transform.smoothscale(
                        fb,
                        (size, size),
                    )
            return cache[size]

    def _clear_caches(self) -> None:
        self._drone_cache.clear()
        for c in self._closed_caches.values():
            c.clear()
        for c in self._open_caches.values():
            c.clear()

    # ── Scaling and coordinates ───────────────────────────────────────────────

    def _compute_scaling(self) -> None:
        zones = self.graph.get_zones()
        if not zones:
            return
        xs = [z.coords[0] for z in zones.values()]
        ys = [z.coords[1] for z in zones.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        map_w = max(max_x - min_x, 1)
        map_h = max(max_y - min_y, 1)
        padding = 100
        self._scale_x = min((self.game_width - padding) / map_w, 150.0)
        self._scale_y = min((self.HEIGHT - padding) / map_h, 150.0)
        self.ZONE_RADIUS = max(
            12,
            int((self._scale_x + self._scale_y) / 2 * 0.22),
        )
        self._center_x = (min_x + max_x) / 2.0
        self._center_y = (min_y + max_y) / 2.0
        n = len(zones)
        self._label_zoom_threshold = 0.6 if n < 35 else 1.45
        self._clear_caches()

    def _to_screen(self, zx: float, zy: float) -> tuple[int, int]:
        sx = (
            (zx - self._center_x) * self._scale_x * self.zoom
            + self.game_width // 2
            + self.pan_x
        )
        sy = (
            (zy - self._center_y) * self._scale_y * self.zoom
            + self.HEIGHT // 2
            + self.pan_y
        )
        return (int(sx), int(sy))

    def _on_resize(self, w: int, h: int) -> None:
        self.WIDTH = w
        self.HEIGHT = h
        self.sidebar_width = max(180, w // 7)
        self.game_width = w - self.sidebar_width
        self._bg = self._scale_background()
        self._clear_caches()
        self._compute_scaling()

    def _zone_display_type(self, name: str) -> str:
        if self.graph.start_zone and name == self.graph.start_zone.name:
            return "start"
        if self.graph.end_zone and name == self.graph.end_zone.name:
            return "end"
        return self.graph.get_zones()[name].zone_type

    def _zones_with_drones(self) -> set[str]:
        """Return set of zone names that currently have a pokemon in them."""
        snap = self.turns[self.current_turn]
        occupied: set[str] = set()
        for pos in snap.values():
            if "-" not in pos:
                occupied.add(pos)
            else:
                # drone in transit "A-B": if animation near end, B is occupied
                parts = pos.split("-", 1)
                if self.animation_progress > 0.8:
                    occupied.add(parts[1])
                if self.animation_progress < 0.2:
                    occupied.add(parts[0])
        return occupied

    def _draw_connections(self) -> None:
        adj = self.graph.get_adjacency_list()
        done: set[frozenset[str]] = set()
        width = max(1, int(3 * self.zoom))

        for z1, nbs in adj.items():
            for z2 in nbs:
                k = frozenset({z1, z2})
                if k in done:
                    continue
                done.add(k)
                zone1 = self.graph.get_zones().get(z1)
                zone2 = self.graph.get_zones().get(z2)
                if not zone1 or not zone2:
                    continue
                p1 = self._to_screen(zone1.coords[0], zone1.coords[1])
                p2 = self._to_screen(zone2.coords[0], zone2.coords[1])
                is_active = self._is_edge_active(z1, z2)
                color = (180, 190, 255) if is_active else CONN_COLOR
                w = width + 1 if is_active else width
                pygame.draw.line(self.screen, color, p1, p2, w)

                cap = self.graph.connections.get((z1, z2), 1)
                if cap > 1:
                    mx = (p1[0] + p2[0]) // 2
                    my = (p1[1] + p2[1]) // 2
                    lbl = self.font_small.render(
                        f"x{cap}",
                        True,
                        (180, 180, 180),
                    )
                    lr = lbl.get_rect(center=(mx, my))
                    bg_rect = lr.inflate(8, 4)
                    pygame.draw.rect(
                        self.screen,
                        (30, 30, 50),
                        bg_rect,
                        border_radius=3,
                    )
                    self.screen.blit(lbl, lr)

    def _is_edge_active(self, z1: str, z2: str) -> bool:
        snap = self.turns[self.current_turn]
        target = frozenset({z1, z2})
        for pos in snap.values():
            if "-" in pos:
                parts = pos.split("-", 1)
                if frozenset(parts) == target:
                    return True
        return False

    # ── Drawing: zones ────────────────────────────────────────────────────────

    def _draw_zones(self) -> None:
        img_size = max(16, int(ZONE_IMG_SIZE * self.zoom))
        show_labels = self.zoom >= self._label_zoom_threshold
        occupied = self._zones_with_drones()

        for name, zone in self.graph.get_zones().items():
            cx, cy = self._to_screen(zone.coords[0], zone.coords[1])
            zt = self._zone_display_type(name)
            has_pokemon = name in occupied

            zone_img = self._get_scaled_zone(img_size, zt, is_open=has_pokemon)
            img_rect = zone_img.get_rect(center=(cx, cy))
            self.screen.blit(zone_img, img_rect)

            if show_labels:
                label = self.font_zone.render(name, True, (255, 255, 255))
                lx = cx - label.get_width() // 2
                ly = cy - img_size // 2 - 24
                label_bg = label.get_rect(topleft=(lx, ly)).inflate(8, 4)
                bg_surf = pygame.Surface(
                    (label_bg.width, label_bg.height),
                    pygame.SRCALPHA,
                )
                bg_surf.fill((20, 20, 20, 160))
                self.screen.blit(bg_surf, label_bg.topleft)
                self.screen.blit(label, (lx, ly))

    # ── Drawing: drones ───────────────────────────────────────────────────────

    def _get_drone_screen_pos(
        self,
        did: int,
        snap: dict[int, str],
        prev_snap: dict[int, str] | None,
    ) -> tuple[int, int] | None:
        zones = self.graph.get_zones()
        tok = snap.get(did, "")
        if not tok:
            return None

        cur_px = self._token_to_screen(tok)
        if cur_px is None:
            return None

        if prev_snap is None or self.animation_progress >= 1.0:
            return cur_px

        prev_tok = prev_snap.get(did, "")
        if not prev_tok:
            return cur_px

        prev_px = self._token_to_screen(prev_tok)
        if prev_px is None:
            return cur_px

        if prev_px == cur_px:
            return cur_px

        t = self._ease(self.animation_progress)
        target_name = tok.split("-")[-1] if "-" in tok else tok
        target_zone = zones.get(target_name)
        if target_zone and target_zone.zone_type == "restricted":
            t = t * t

        return (
            int(prev_px[0] + (cur_px[0] - prev_px[0]) * t),
            int(prev_px[1] + (cur_px[1] - prev_px[1]) * t),
        )

    def _token_to_screen(self, tok: str) -> tuple[int, int] | None:
        zones = self.graph.get_zones()
        if "-" in tok:
            parts = tok.split("-", 1)
            zone = zones.get(parts[1])
            if zone is None:
                return None
            return self._to_screen(zone.coords[0], zone.coords[1])
        zone = zones.get(tok)
        if zone is None:
            return None
        return self._to_screen(zone.coords[0], zone.coords[1])

    def _draw_drones(self) -> None:
        snap = self.turns[self.current_turn]
        prev_snap = (
            self.turns[self.current_turn - 1]
            if self.current_turn > 0
            else None
        )

        raw_positions: dict[int, tuple[int, int]] = {}
        for did in range(self.nb_drones):
            pos = self._get_drone_screen_pos(did, snap, prev_snap)
            if pos is not None:
                raw_positions[did] = pos

        groups: dict[tuple[int, int], list[int]] = {}
        for did, pos in raw_positions.items():
            qk = (pos[0] // 25, pos[1] // 25)
            groups.setdefault(qk, []).append(did)

        for qk, dids in groups.items():
            center = raw_positions[dids[0]]
            total = len(dids)
            for i, did in enumerate(dids):
                cx, cy = center
                if total > 1:
                    angle = (i / total) * 2 * math.pi
                    spread = max(12, int(18 * self.zoom))
                    cx += int(math.cos(angle) * spread)
                    cy += int(math.sin(angle) * spread)
                self._blit_drone(cx, cy, did)

    def _blit_drone(self, cx: int, cy: int, did: int) -> None:
        base_size = max(20, int(DRONE_SIZE * self.zoom))
        scaled = self._get_scaled_drone(base_size)
        rect = scaled.get_rect(center=(cx, cy))
        self.screen.blit(scaled, rect)

        lbl = self.font_small.render(f"P{did + 1}", True, (255, 255, 255))
        lbl_rect = lbl.get_rect(center=(cx, cy + base_size // 2 + 10))
        bg = lbl_rect.inflate(6, 2)
        bg_surf = pygame.Surface((bg.width, bg.height), pygame.SRCALPHA)
        bg_surf.fill((20, 20, 20, 180))
        self.screen.blit(bg_surf, bg.topleft)
        self.screen.blit(lbl, lbl_rect)

    @staticmethod
    def _ease(t: float) -> float:
        return t * t * (3.0 - 2.0 * t)

    # ── Sidebar ───────────────────────────────────────────────────────────────

    def _draw_sidebar(self) -> None:
        sx = self.game_width
        sidebar_rect = pygame.Rect(sx, 0, self.sidebar_width, self.HEIGHT)
        pygame.draw.rect(self.screen, SIDEBAR_BG, sidebar_rect)
        pygame.draw.line(
            self.screen,
            SIDEBAR_LINE,
            (sx, 0),
            (sx, self.HEIGHT),
            2,
        )

        y = 15
        t = self.font_title.render(
            "FLY-IN Pokemon Edition",
            True,
            (100, 200, 255),
        )
        self.screen.blit(t, (sx + 10, y))
        y += 35

        t = self.font_title.render(
            f"Turn: {self.current_turn}/{self.total_turns}",
            True,
            (255, 255, 255),
        )
        self.screen.blit(t, (sx + 10, y))
        y += 28

        if self.is_paused and not self.finishing:
            status, scolor = "PAUSED", (255, 100, 100)
        else:
            status, scolor = "PLAYING", (100, 255, 100)
        t = self.font_title.render(f"Status: {status}", True, scolor)
        self.screen.blit(t, (sx + 10, y))
        y += 28

        speed_val = round(self.animation_speed * 200 / 2, 1)
        t = self.font_title.render(
            f"Speed: {speed_val}",
            True,
            (200, 200, 200),
        )
        self.screen.blit(t, (sx + 10, y))
        y += 35

        t = self.font_title.render("Commands:", True, (200, 200, 200))
        self.screen.blit(t, (sx + 10, y))
        y += 22

        commands = [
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
        for cmd in commands:
            t = self.font_text.render(cmd, True, (180, 180, 180))
            self.screen.blit(t, (sx + 10, y))
            y += 18

        y += 20
        pygame.draw.line(
            self.screen,
            SIDEBAR_LINE,
            (sx + 10, y),
            (sx + self.sidebar_width - 10, y),
        )
        y += 10

        t = self.font_title.render("Pokemon:", True, (200, 200, 200))
        self.screen.blit(t, (sx + 10, y))
        y += 24

        end_name = self.graph.end_zone.name if self.graph.end_zone else ""
        snap = self.turns[self.current_turn]
        max_visible = max(1, (self.HEIGHT - y - 30) // 18)

        for did in range(min(self.nb_drones, max_visible)):
            tok = snap.get(did, "?")
            if tok == end_name:
                status_text = "CAPTURED!"
                color = (100, 255, 100)
            elif "-" in tok:
                parts = tok.split("-", 1)
                status_text = f"-> {parts[1]}"
                color = (255, 200, 100)
            else:
                status_text = f"at {tok}"
                color = (200, 200, 200)

            t = self.font_text.render(
                f"P{did + 1}: {status_text}",
                True,
                color,
            )
            self.screen.blit(t, (sx + 10, y))
            y += 18

        if self.nb_drones > max_visible:
            t = self.font_small.render(
                f"... +{self.nb_drones - max_visible} more",
                True,
                (140, 140, 140),
            )
            self.screen.blit(t, (sx + 10, y))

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
                        (self.WIDTH, self.HEIGHT),
                        pygame.RESIZABLE,
                    )
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        self.dragging = True
                        self.drag_prev = event.pos
                    elif event.button == 4:
                        self.zoom = min(self.zoom * 1.1, 4.0)
                        self._clear_caches()
                    elif event.button == 5:
                        self.zoom = max(self.zoom / 1.1, 0.3)
                        self._clear_caches()
                elif event.type == pygame.MOUSEBUTTONUP:
                    if event.button == 1:
                        self.dragging = False
                elif event.type == pygame.MOUSEMOTION:
                    if self.dragging:
                        dx = event.pos[0] - self.drag_prev[0]
                        dy = event.pos[1] - self.drag_prev[1]
                        self.pan_x += dx
                        self.pan_y += dy
                        self.drag_prev = event.pos
                elif event.type == pygame.KEYDOWN:
                    self._handle_key(event.key)

            keys = pygame.key.get_pressed()
            if (
                keys[pygame.K_EQUALS]
                or keys[pygame.K_PLUS]
                or keys[pygame.K_KP_PLUS]
            ):
                self.zoom = min(self.zoom * 1.02, 4.0)
                self._clear_caches()
            if keys[pygame.K_MINUS] or keys[pygame.K_KP_MINUS]:
                self.zoom = max(self.zoom / 1.02, 0.3)
                self._clear_caches()

            if not self.is_paused or self.finishing:
                self.animation_progress += self.animation_speed
                if self.animation_progress >= 1.0:
                    self.animation_progress = 1.0
                    if self.finishing:
                        self.finishing = False
                        self.is_paused = True
                    elif self.current_turn < self.total_turns:
                        self.current_turn += 1
                        self.animation_progress = 0.0
                        if self.current_turn >= self.total_turns:
                            self.finishing = True
                    else:
                        self.is_paused = True

            self.screen.blit(self._bg, (0, 0))
            self._draw_connections()
            self._draw_zones()
            self._draw_drones()
            self._draw_sidebar()

            pygame.display.flip()
            clock.tick(60)

        pygame.quit()

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_SPACE:
            if self.finishing:
                self.finishing = False
                self.animation_progress = 1.0
                self.is_paused = True
                return
            if self.current_turn >= self.total_turns:
                self.current_turn = 0
                self.animation_progress = 0.0
            self.is_paused = not self.is_paused
        elif key == pygame.K_LEFT:
            self.finishing = False
            self.is_paused = True
            self.current_turn = max(0, self.current_turn - 1)
            self.animation_progress = 1.0
        elif key == pygame.K_RIGHT:
            self.finishing = False
            self.is_paused = True
            self.current_turn = min(self.total_turns, self.current_turn + 1)
            self.animation_progress = 1.0
        elif key == pygame.K_UP:
            if self.animation_speed < 0.1:
                self.animation_speed += 0.005
        elif key == pygame.K_DOWN:
            if self.animation_speed > 0.01:
                self.animation_speed -= 0.005
        elif key == pygame.K_r:
            self.zoom = 0.85
            self.pan_x = 0.0
            self.pan_y = 0.0
            self._clear_caches()
        elif key == pygame.K_s:
            self.finishing = False
            self.is_paused = True
            self.current_turn = 0
            self.animation_progress = 1.0
        elif key == pygame.K_e:
            self.finishing = False
            self.is_paused = True
            self.current_turn = self.total_turns
            self.animation_progress = 1.0
        elif key in (pygame.K_q, pygame.K_ESCAPE):
            pygame.event.post(pygame.event.Event(pygame.QUIT))


def run_visualizer(graph: Graph, turns: list[dict[int, str]]) -> None:
    vis = Visualizer(graph, turns)
    vis.run()
