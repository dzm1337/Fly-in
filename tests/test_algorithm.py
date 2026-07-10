import pytest

from src.algorithm import PathFinder
from tests.conftest import (
    BLOCKED_MAP,
    FORK_MAP,
    LINEAR_MAP,
    PRIORITY_MAP,
    RESTRICTED_MAP,
    parse_map,
)


def get_finder(content: str) -> PathFinder:
    p = parse_map(content)
    assert p.graph is not None
    return PathFinder(p.graph)


class TestPathFinderBasic:
    """PathFinder finds valid paths."""

    def test_linear_path_found(self):
        finder = get_finder(LINEAR_MAP)
        paths = finder.run()
        assert paths is not None
        assert len(paths) > 0

    def test_path_starts_at_start(self):
        finder = get_finder(LINEAR_MAP)
        paths = finder.run()
        for path in paths:
            assert path[0] == finder.start

    def test_path_ends_at_end(self):
        finder = get_finder(LINEAR_MAP)
        paths = finder.run()
        for path in paths:
            assert path[-1] == finder.end

    def test_path_no_blocked_zones(self):
        finder = get_finder(BLOCKED_MAP)
        paths = finder.run()
        zones = finder.zones
        for path in paths:
            for zone in path:
                assert zones[zone].zone_type != "blocked"

    def test_fork_multiple_paths_possible(self):
        finder = get_finder(FORK_MAP)
        paths = finder.run()
        assert len(paths) == 4  # 4 drones

    def test_path_count_equals_drone_count(self):
        finder = get_finder(LINEAR_MAP)
        paths = finder.run()
        assert len(paths) == finder.graph.nb_drones

    def test_no_path_raises(self):
        content = (
            "nb_drones: 1\n"
            "start_hub: S 0 0\n"
            "hub: ISLAND 5 0\n"
            "end_hub: E 10 0\n"
            "connection: S-ISLAND\n"
            # no connection to E → no path
        )
        finder = get_finder(content)
        with pytest.raises(ValueError, match="No valid path"):
            finder.run()

    def test_no_start_end_raises(self):
        from src.core.graph import Graph

        g = Graph()
        with pytest.raises(ValueError):
            PathFinder(g)

    def test_restricted_zone_in_path_has_cost_two(self):
        finder = get_finder(RESTRICTED_MAP)
        paths = finder.run()
        for path in paths:
            for zone in path[1:]:
                if finder.zones[zone].zone_type == "restricted":
                    assert finder.zones[zone].get_cost() == 2

    def test_priority_zone_preferred(self):
        """Priority path should be chosen over normal when cost is equal."""
        finder = get_finder(PRIORITY_MAP)
        paths = finder.run()
        zone_names = [z for path in paths for z in path]
        # At least one drone should go through priority zone
        assert any(finder.zones[z].zone_type == "priority" for z in zone_names)

    def test_path_is_connected(self):
        """Each step in path must be adjacent."""
        finder = get_finder(FORK_MAP)
        paths = finder.run()
        adj = finder.adj
        for path in paths:
            for a, b in zip(path, path[1:]):
                assert b in adj[a], f"{b} not adjacent to {a}"

    def test_get_path_cost(self):
        finder = get_finder(LINEAR_MAP)
        path = [finder.start, "B", finder.end]
        cost = finder.get_path_cost(path)
        assert cost >= 2  # at least 2 zones traversed

    def test_path_bottleneck_inf_for_two_nodes(self):
        finder = get_finder(LINEAR_MAP)
        paths = finder.run()
        result = finder.path_bottleneck(paths[0])
        assert result == float("inf") or result >= 1

    def test_overlap_penalty_no_shared(self):
        finder = get_finder(FORK_MAP)
        paths = finder.run()
        if len(paths) >= 2:
            penalty = finder.overlap_penalty(paths[0], [paths[1]])
            assert isinstance(penalty, int)
            assert penalty >= 0
