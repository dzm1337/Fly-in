from src.core.graph import Graph
from src.core.zone import Zone


class TestGraph:
    """Graph implementation is custom-built and correct."""

    def setup_method(self) -> None:
        self.graph = Graph()

    def test_initial_state(self):
        assert self.graph.nb_drones == 0
        assert self.graph.zones == {}
        assert self.graph.start_zone is None
        assert self.graph.end_zone is None

    def test_add_drones(self):
        self.graph.add_drones(5)
        assert self.graph.nb_drones == 5

    def test_add_zone(self):
        z = Zone("A", (0, 0))
        self.graph.add_zone(z)
        assert "A" in self.graph.get_zones()

    def test_add_start_zone(self):
        z = Zone("S", (0, 0))
        self.graph.add_zone(z, is_start=True)
        assert self.graph.start_zone is z

    def test_add_end_zone(self):
        z = Zone("E", (10, 10))
        self.graph.add_zone(z, is_end=True)
        assert self.graph.end_zone is z

    def test_add_adjacency_bidirectional(self):
        za = Zone("A", (0, 0))
        zb = Zone("B", (1, 0))
        self.graph.add_zone(za)
        self.graph.add_zone(zb)
        self.graph.add_adjacency("A", "B")
        adj = self.graph.get_adjacency_list()
        assert "B" in adj["A"]
        assert "A" in adj["B"]

    def test_add_adjacency_capacity(self):
        za = Zone("A", (0, 0))
        zb = Zone("B", (1, 0))
        self.graph.add_zone(za)
        self.graph.add_zone(zb)
        self.graph.add_adjacency("A", "B", max_link_capacity=3)
        assert self.graph.connections[("A", "B")] == 3
        assert self.graph.connections[("B", "A")] == 3

    def test_add_adjacency_unknown_zone_ignored(self):
        za = Zone("A", (0, 0))
        self.graph.add_zone(za)
        self.graph.add_adjacency("A", "GHOST")
        adj = self.graph.get_adjacency_list()
        assert "GHOST" not in adj["A"]

    def test_get_zones_returns_all(self):
        for name in ["A", "B", "C"]:
            self.graph.add_zone(Zone(name, (0, 0)))
        assert set(self.graph.get_zones().keys()) == {"A", "B", "C"}
