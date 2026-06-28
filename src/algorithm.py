import heapq
from collections import defaultdict

from src.graph import Graph
from src.simulation import Simulation


class PathFinder:
    """Find candidate paths and assign one path per drone with bottleneck awareness."""

    def __init__(self, graph: Graph) -> None:
        if graph.start_zone is None or graph.end_zone is None:
            raise ValueError("Graph must contain start and end zones.")
        self.graph = graph
        self.start = graph.start_zone.name
        self.end = graph.end_zone.name
        self._cache: dict = {}
        self.zones = self.graph.get_zones()

    def _path_cost(self, path: list[str]) -> int:
        key = ("cost", tuple(path))
        if key not in self._cache:
            self._cache[key] = sum(
                int(self.zones[n].get_cost()) for n in path[1:]
            )
        return self._cache[key]

    def _priority_count(self, path: list[str]) -> int:
        key = ("prio", tuple(path))
        if key not in self._cache:
            self._cache[key] = sum(
                1 for n in path if self.zones[n].zone_type == "priority"
            )
        return self._cache[key]

    def _path_capacity(self, path: list[str]) -> int:
        key = ("cap", tuple(path))
        if key not in self._cache:
            limit = 10**9
            for name in path:
                if name not in (self.start, self.end):
                    limit = min(limit, self.zones[name].max_drones)
            for i in range(len(path) - 1):
                limit = min(
                    limit,
                    self.graph.connections.get((path[i], path[i + 1]), 1),
                )
            self._cache[key] = 1 if limit == 10**9 else limit
        return self._cache[key]

    def _find_shared_nodes(self, paths: list[list[str]]) -> dict[str, int]:
        """Node -> number of paths that use it."""
        node_usage: dict[str, set] = defaultdict(set)
        for idx, path in enumerate(paths):
            for node in path:
                node_usage[node].add(idx)
        return {n: len(s) for n, s in node_usage.items() if len(s) > 1}

    def _find_shared_edges(self, paths: list[list[str]]) -> dict[tuple, int]:
        """Edge -> number of paths that use it."""
        edge_usage: dict[tuple, set] = defaultdict(set)
        for idx, path in enumerate(paths):
            for i in range(len(path) - 1):
                edge = tuple(sorted([path[i], path[i + 1]]))
                edge_usage[edge].add(idx)
        return {e: len(s) for e, s in edge_usage.items() if len(s) > 1}

    def _calculate_contentious_capacity(
        self, path: list[str], other_paths: list[list[str]]
    ) -> int:
        """capacity considering shared bottlenecks with competing paths."""
        all_paths = other_paths + [path]
        shared_nodes = self._find_shared_nodes(all_paths)
        shared_edges = self._find_shared_edges(all_paths)

        min_cap = 10**9

        for node in path:
            if node not in (self.start, self.end):
                cap = self.zones[node].max_drones
                if node in shared_nodes:
                    cap = max(1, cap // shared_nodes[node])
                min_cap = min(min_cap, cap)

        for i in range(len(path) - 1):
            z1, z2 = path[i], path[i + 1]
            edge = tuple(sorted([z1, z2]))
            cap = max(
                self.graph.connections.get((z1, z2), 1),
                self.graph.connections.get((z2, z1), 1),
            )
            if edge in shared_edges:
                cap = max(1, cap // shared_edges[edge])
            min_cap = min(min_cap, cap)

        return 1 if min_cap == 10**9 else min_cap

    def _rebuild(
        self, previous: dict[str, str], start: str, end: str
    ) -> list[str]:
        path = [end]
        current = end
        while current != start:
            current = previous[current]
            path.append(current)
        return path[::-1]

    def _dijkstra(
        self,
        start: str,
        end: str,
        blocked_nodes: set[str] | None = None,
        blocked_edges: set[tuple[str, str]] | None = None,
    ) -> list[str] | None:
        adjacency = self.graph.get_adjacency_list()
        banned_nodes = blocked_nodes or set()
        banned_edges = blocked_edges or set()

        dist: dict[str, float] = {name: float("inf") for name in self.zones}
        best_priority: dict[str, int] = {name: -1 for name in self.zones}
        previous: dict[str, str] = {}

        dist[start] = 0.0
        best_priority[start] = 0
        heap = [(0.0, 0, start)]

        while heap:
            current_cost, neg_priority, current = heapq.heappop(heap)
            current_priority = -neg_priority

            if current == end:
                break
            if current_cost > dist[current]:
                continue
            if (
                current_cost == dist[current]
                and current_priority < best_priority[current]
            ):
                continue

            for neighbor in adjacency.get(current, []):
                if neighbor in banned_nodes and neighbor not in (start, end):
                    continue
                if (current, neighbor) in banned_edges or (
                    neighbor,
                    current,
                ) in banned_edges:
                    continue
                if self.zones[neighbor].zone_type == "blocked":
                    continue

                next_cost = current_cost + self.zones[neighbor].get_cost()
                next_priority = current_priority + (
                    1 if self.zones[neighbor].zone_type == "priority" else 0
                )

                if next_cost < dist[neighbor] or (
                    next_cost == dist[neighbor]
                    and next_priority > best_priority[neighbor]
                ):
                    dist[neighbor] = next_cost
                    best_priority[neighbor] = next_priority
                    previous[neighbor] = current
                    heapq.heappush(heap, (next_cost, -next_priority, neighbor))

        if start == end:
            return [start]
        if end not in previous:
            return None
        return self._rebuild(previous, start, end)

    def _yen(self, k: int) -> list[list[str]]:
        """Return up to k shortest loopless paths."""
        first_path = self._dijkstra(self.start, self.end)
        if first_path is None:
            return []

        shortest_paths: list[list[str]] = [first_path]
        candidates: list[tuple] = []

        while len(shortest_paths) < k:
            last_path = shortest_paths[-1]

            for index in range(len(last_path) - 1):
                spur_node = last_path[index]
                root_path = last_path[: index + 1]

                blocked_edges: set[tuple[str, str]] = set()
                for path in shortest_paths:
                    if len(path) > index and path[: index + 1] == root_path:
                        blocked_edges.add((path[index], path[index + 1]))

                blocked_nodes = set(root_path[:-1])

                spur_path = self._dijkstra(
                    spur_node, self.end, blocked_nodes, blocked_edges
                )
                if spur_path is None:
                    continue

                total_path = root_path[:-1] + spur_path
                if len(total_path) != len(set(total_path)):
                    continue
                if total_path in shortest_paths:
                    continue
                if any(p == total_path for _, _, _, p in candidates):
                    continue

                candidates.append(
                    (
                        self._path_cost(total_path),
                        -self._priority_count(total_path),
                        len(total_path),
                        total_path,
                    )
                )

            if not candidates:
                break

            candidates.sort(key=lambda x: (x[0], x[1], x[2]))
            shortest_paths.append(candidates.pop(0)[3])

        return shortest_paths

    def _projected_finish(
        self,
        path: list[str],
        drones_on_path: int,
        other_paths: list[list[str]],
    ) -> int:
        capacity = self._calculate_contentious_capacity(path, other_paths)
        waves = (drones_on_path + capacity - 1) // capacity
        return self._path_cost(path) + waves - 1

    def _assign(
        self, paths: list[list[str]], drone_count: int
    ) -> list[list[str]]:
        counts = [0] * len(paths)

        for _ in range(drone_count):
            best_index = 0
            best_key: tuple | None = None

            for index, path in enumerate(paths):
                candidate_count = counts[index] + 1
                competing = [
                    paths[i]
                    for i in range(len(paths))
                    if i != index and counts[i] > 0
                ]

                key = (
                    self._projected_finish(path, candidate_count, competing),
                    self._path_cost(path),
                    -self._priority_count(path),
                    len(path),
                )
                if best_key is None or key < best_key:
                    best_key = key
                    best_index = index

            counts[best_index] += 1

        assigned: list[list[str]] = []
        remaining = counts[:]
        while len(assigned) < drone_count:
            progressed = False
            for index, path in enumerate(paths):
                if remaining[index] <= 0:
                    continue
                assigned.append(path[:])
                remaining[index] -= 1
                progressed = True
            if not progressed:
                break

        return assigned

    def _score(self, assigned: list[list[str]]) -> int:
        """Run a real simulation and return exact turn count."""
        simulation = Simulation(self.graph, [path[:] for path in assigned])
        simulation.run()
        return len(simulation.turns) - 1

    def _total_cost(self, assigned: list[list[str]]) -> int:
        return sum(self._path_cost(path) for path in assigned)

    def _total_priority(self, assigned: list[list[str]]) -> int:
        return sum(self._priority_count(path) for path in assigned)

    def _local_search(
        self, assigned: list[list[str]], candidates: list[list[str]]
    ) -> tuple[list[list[str]], int]:
        """Swap individual drones to better candidate paths."""
        best_score = self._score(assigned)
        best_cost = self._total_cost(assigned)
        best_priority = self._total_priority(assigned)
        best_key = (best_score, best_cost, -best_priority)

        improved = True
        rounds = 0

        while improved and rounds < 2:
            improved = False
            rounds += 1

            for drone_idx in range(min(4, len(assigned))):
                for candidate in candidates[:2]:
                    if candidate == assigned[drone_idx]:
                        continue

                    trial = [p[:] for p in assigned]
                    trial[drone_idx] = candidate[:]

                    trial_score = self._score(trial)
                    trial_key = (
                        trial_score,
                        self._total_cost(trial),
                        -self._total_priority(trial),
                    )

                    if trial_key < best_key:
                        assigned = trial
                        best_key = trial_key
                        best_score = trial_score
                        best_cost = trial_key[1]
                        best_priority = -trial_key[2]
                        improved = True
                        break

                if improved:
                    break

        return assigned, best_score

    def _pair_swap(
        self, assigned: list[list[str]], candidates: list[list[str]]
    ) -> tuple[list[list[str]], int]:
        """
        try swapping pairs of drones across all candidate combos.
        """
        best_score = self._score(assigned)
        best_key = (
            best_score,
            self._total_cost(assigned),
            -self._total_priority(assigned),
        )

        n = len(assigned)
        drone_range = range(min(10, n))
        cand_slice = candidates[:3]

        for i in drone_range:
            for j in drone_range:
                if i >= j:
                    continue
                for pi in cand_slice:
                    for pj in cand_slice:
                        if pi == pj:
                            continue

                        trial = [p[:] for p in assigned]
                        trial[i] = pi[:]
                        trial[j] = pj[:]

                        trial_score = self._score(trial)
                        trial_key = (
                            trial_score,
                            self._total_cost(trial),
                            -self._total_priority(trial),
                        )

                        if trial_key < best_key:
                            assigned = trial
                            best_key = trial_key
                            best_score = trial_score

        return assigned, best_score

    def run(self) -> list[list[str]]:
        """Return one assigned path per drone."""
        drone_count = self.graph.nb_drones
        candidates = self._yen(min(8, max(1, drone_count)))

        if not candidates:
            raise ValueError("ERROR: No valid path from start to end.")

        candidates.sort(
            key=lambda p: (
                self._path_cost(p),
                -self._priority_count(p),
                len(p),
            )
        )

        assigned = self._assign(candidates, drone_count)
        initial_score = self._score(assigned)
        assigned, local_score = self._local_search(assigned, candidates)
        assigned, final_score = self._pair_swap(assigned, candidates)

        return assigned
