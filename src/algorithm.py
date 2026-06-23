import heapq as hq

from src.graph import Graph


class Dijkstra:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def run(self) -> list[str]:
        start = self.graph.start_zone
        end = self.graph.end_zone
        zones = self.graph.get_zones()
        adjacency = self.graph.get_adjacency_list()
        cost: dict[str, float] = {name: float("inf") for name in zones}
        cost[start.name] = 0

        previous: dict[str, str] = {}

        heap: list[tuple[float, str]] = []
        hq.heappush(heap, (0, start.name))

        while heap:
            current_cost, current_name = hq.heappop(heap)

            if current_name == end.name:
                break

            # if the cost of the current vertice is better we just ignore.
            if cost[current_name] < current_cost:
                continue

            for neighbor_name in adjacency[current_name]:
                neighbor = zones[neighbor_name]
                new_cost = current_cost + neighbor.get_cost()

            if new_cost < cost[neighbor_name]:
                cost[neighbor_name] = new_cost
                previous[neighbor_name] = current_name
                hq.heappush(heap, (new_cost, neighbor_name))

    def _reconstruct_path(
        self, previous: dict[str, str], start: str, end: str
    ) -> list[str]:
        path: list[str] = []
        current = end

        while current != start:
            path.append(current)
            current = previous[current]
        
