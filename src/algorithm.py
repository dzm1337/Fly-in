import heapq

from src.graph import Graph


class PathFinder:
    def __init__(self, graph: Graph):
        self.graph = graph
        self.start = graph.start_zone.name
        self.end = graph.end_zone.name
        self.adj = graph.get_adjacency_list()
        self.zones = graph.get_zones()
        self.cache = {}

    def _zone_cost(self, zone: str) -> int:
        return int(self.zones[zone].get_cost())

    def is_blocked(self, zone: str) -> bool:
        return self.zones[zone].zone_type == "blocked"

    def is_priority(self, zone: str) -> bool:
        return self.zones[zone].zone_type == "priority"

    def get_path_cost(self, path: list[str]) -> int:
        return sum(self.zones[zone].get_cost() for zone in path[1:])

    def get_path_priority(self, path: list[str]) -> int:
        return sum(1 if self.is_priority(zone) else 0 for zone in path[1:])

    def internal_nodes(self, path: list[str]) -> set[str]:
        return set(path[1:-1])

    def path_bottleneck(self, path) -> int:
        return min(self.zone_bottleneck(path), self.link_bottleneck(path))

    def path_edges(self, path: list[str]) -> set[tuple[str, str]]:
        edges: set[tuple[str, str]] = set()
        for e, v in zip(path, path[1:]):
            edges.add(tuple(sorted((e, v))))
        return edges

    def zone_bottleneck(self, path: list[str]) -> int:
        path = path[1:-1]
        if not path:
            return float("inf")
        bottleneck = {zone: self.zones[zone].max_drones for zone in path}
        min_bottleneck = min(bottleneck, key=lambda x: bottleneck[x])
        return bottleneck.get(min_bottleneck)

    def link_bottleneck(self, path: list[str]) -> int:
        "Calculate the amount of drones that a certain path can handle"
        min_capacity = float("inf")
        for u, v in zip(path, path[1:]):
            capacity = self.graph.connections[(u, v)]
            if min_capacity > capacity:
                min_capacity = capacity
        return min_capacity

    def reconstruct_path(
        self, current: str, prev: dict[str, str | None]
    ) -> list[str]:
        path = []
        while current is not None:
            path.append(current)
            current = prev[current]
        return path[::-1]

    def overlap_penalty(self, path: str, active_paths: list[list[str]]) -> int:
        """
        Count how many zones and edges this path shares with paths that
        already have drones in it (active_paths).
        shared zones and edges indicate potential congestion points where drones
        from different paths may compete for the same limited capacity.
        """
        nodes = self.internal_nodes(path)
        edges = self.path_edges(path)
        penalty = 0

        for other_path in active_paths:
            new_nodes = self.internal_nodes(other_path)
            new_edges = self.path_edges(other_path)
            penalty += len(nodes & new_nodes)
            penalty += len(edges & new_edges)

        return penalty

    def dijkstra(self) -> list[str] | None:
        return self._dijkstra(self.start, self.end)

    def _dijkstra(
        self,
        start: str,
        end: str,
        banned_nodes: set[str] | None = None,
        banned_edges: set[tuple[str, str]] | None = None,
    ) -> list[str] | None:

        dist: dict[str, float] = {zone: float("inf") for zone in self.zones}
        prev: dict[str, str | None] = {zone: None for zone in self.zones}
        heap: list[tuple[int, str]] = [(0, start)]
        priority_score: dict[str, int] = {zone: 0 for zone in self.zones}

        # normalization to avoid nonetype error
        banned_nodes = banned_nodes or set()
        banned_edges = banned_edges or set()

        dist[start] = 0

        while heap:
            current_cost, current_zone = heapq.heappop(heap)

            if current_cost > dist[current_zone]:
                continue

            for neighbor in self.adj[current_zone]:
                if self.is_blocked(neighbor):
                    continue

                if neighbor in banned_nodes and neighbor not in (start, end):
                    continue

                if (current_zone, neighbor) in banned_edges or (
                    neighbor,
                    current_zone,
                ) in banned_edges:
                    continue

                next_priority = 1 if self.is_priority(neighbor) else 0

                new_priority_score = (
                    priority_score[current_zone] + next_priority
                )

                new_cost = current_cost + self._zone_cost(neighbor)

                if new_cost < dist[neighbor] or (
                    new_cost == dist[neighbor]
                    and new_priority_score > priority_score[neighbor]
                ):
                    dist[neighbor] = new_cost
                    prev[neighbor] = current_zone
                    priority_score[neighbor] = new_priority_score
                    heapq.heappush(heap, (new_cost, neighbor))

        if dist[end] == float("inf"):
            return None

        return self.reconstruct_path(end, prev)

    def _projected_finish(self, path: list[str], drones_on_path: int) -> int:
        """
        Estimate in which wave the last drone assigned to this path will arrive.
        The -1 means the first wave already being included in the path cost
        """
        capacity = self.path_bottleneck(path)
        path_cost = self.get_path_cost(path)
        waves = (drones_on_path + capacity - 1) // capacity
        return path_cost + (waves - 1)

    def _assign(
        self, candidates: list[list[str]], drone_count: int
    ) -> list[list[str]]:
        counts = [0] * len(candidates)

        for _ in range(drone_count):
            best_idx = 0
            best_key = None

            for i, path in enumerate(candidates):
                candidate_count = counts[i] + 1

                # paths already assigned to drones, excluding the current candidate
                active_paths = [
                    candidates[j]
                    for j in range(len(candidates))
                    if j != i and counts[j] > 0
                ]

                key = (
                    self._projected_finish(path, candidate_count),
                    self.get_path_cost(path),
                    self.overlap_penalty(path, active_paths),
                    -self.get_path_priority(path),
                    len(path),
                )

                if best_key is None or key < best_key:
                    best_key = key
                    best_idx = i

            counts[best_idx] += 1

        assigned: list[list[str]] = []
        remaining = counts[:]

        while len(assigned) < drone_count:
            progressed = False

            for i, path in enumerate(candidates):
                if remaining[i] <= 0:
                    continue

                assigned.append(path[:])
                remaining[i] -= 1
                progressed = True

            if not progressed:
                break

        return assigned

    def _yen(self, k) -> list[list[str]] | None:
        path_1 = self._dijkstra(self.start, self.end)

        if path_1 is None:
            return None

        shortest_paths: list[list[str]] = [path_1]
        candidates = []

        while len(shortest_paths) < k:
            last = shortest_paths[-1]

            for i in range(len(last[:-1])):
                spur_node = last[i]
                root_path = last[: i + 1]

                # edges that have been found and are already in use
                banned_edges = set()
                for path in shortest_paths:
                    if len(path) > i + 1 and path[: i + 1] == root_path:
                        banned_edges.add((path[i], path[i + 1]))

                # all the nodes in exception of spur_node
                banned_nodes = set(root_path[:-1])

                spur_path = self._dijkstra(
                    spur_node, self.end, banned_nodes, banned_edges
                )

                if spur_path:
                    total_path = root_path[:-1] + spur_path
                    if (
                        len(total_path) == len(set(total_path))
                        and total_path not in shortest_paths
                        and not any(c[3] == total_path for c in candidates)
                    ):
                        candidates.append(
                            (
                                self.get_path_cost(total_path),
                                -self.get_path_priority(total_path),
                                len(total_path),
                                total_path,
                            )
                        )

            if not candidates:
                break

            candidates.sort(key=lambda x: (x[0], x[1], x[2]))
            shortest_paths.append(candidates.pop(0)[3])

        return shortest_paths

    def run(self) -> list[list[str]]:
        drone_count = self.graph.nb_drones
        candidates = self._yen(min(2, max(1, drone_count)))

        if not candidates:
            raise ValueError("ERROR: No valid path from start to end.")

        candidates.sort(
            key=lambda path: (
                self.get_path_cost(path),
                -self.get_path_priority(path),
                len(path),
            )
        )

        assigned = self._assign(candidates, drone_count)

        return assigned
