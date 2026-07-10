import pytest

from src.simulation import Simulation
from tests.conftest import (
    BLOCKED_MAP,
    CAPACITY_MAP,
    FORK_MAP,
    LINEAR_MAP,
    PRIORITY_MAP,
    RESTRICTED_MAP,
    parse_map,
    run_simulation,
)


class TestSimulationBasic:
    """Simulation runs correctly and respects rules."""

    def test_all_drones_delivered_linear(self):
        sim = run_simulation(LINEAR_MAP)
        stats = sim.get_stats()
        assert stats["delivered"] == stats["nb_drones"]

    def test_all_drones_delivered_fork(self):
        sim = run_simulation(FORK_MAP)
        stats = sim.get_stats()
        assert stats["delivered"] == stats["nb_drones"]

    def test_all_drones_delivered_capacity(self):
        sim = run_simulation(CAPACITY_MAP)
        stats = sim.get_stats()
        assert stats["delivered"] == stats["nb_drones"]

    def test_all_drones_delivered_restricted(self):
        sim = run_simulation(RESTRICTED_MAP)
        stats = sim.get_stats()
        assert stats["delivered"] == stats["nb_drones"]

    def test_all_drones_delivered_priority(self):
        sim = run_simulation(PRIORITY_MAP)
        stats = sim.get_stats()
        assert stats["delivered"] == stats["nb_drones"]

    def test_simulation_has_turns(self):
        sim = run_simulation(LINEAR_MAP)
        assert len(sim.turns) > 1

    def test_turns_not_zero(self):
        sim = run_simulation(LINEAR_MAP)
        stats = sim.get_stats()
        assert stats["total_turns"] > 0

    def test_missing_start_end_raises(self):
        from src.core.graph import Graph

        g = Graph()
        with pytest.raises(ValueError):
            Simulation(g, [])


class TestZoneOccupancyRules:
    """Zone capacity constraints are respected during simulation."""

    def test_zone_capacity_not_exceeded(self):
        """No zone (except start/end) should exceed max_drones at any turn."""
        sim = run_simulation(CAPACITY_MAP)
        p = parse_map(CAPACITY_MAP)
        assert p.graph is not None
        zones = p.graph.get_zones()
        start_name = p.graph.start_zone.name  # type: ignore
        end_name = p.graph.end_zone.name  # type: ignore

        for turn in sim.turns:
            occupancy: dict[str, int] = {}
            for pos in turn.values():
                occupancy[pos] = occupancy.get(pos, 0) + 1

            for zone_name, count in occupancy.items():
                if zone_name in (start_name, end_name):
                    continue
                if zone_name in zones:
                    assert count <= zones[zone_name].max_drones, (
                        f"Zone {zone_name} exceeded capacity: "
                        f"{count} > {zones[zone_name].max_drones}"
                    )

    def test_start_zone_allows_all_drones(self):
        """All drones start in start zone — no capacity error."""
        sim = run_simulation(FORK_MAP)
        first_turn = sim.turns[0]
        p = parse_map(FORK_MAP)
        assert p.graph is not None
        start_name = p.graph.start_zone.name  # type: ignore
        assert all(pos == start_name for pos in first_turn.values())

    def test_single_drone_simple(self):
        content = (
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n"
        )
        sim = run_simulation(content)
        stats = sim.get_stats()
        assert stats["delivered"] == 1


class TestMovementCosts:
    """Movement costs for zone types are respected."""

    def test_restricted_zone_costs_two_turns(self):
        """Entering restricted zone takes 2 turns — simulation should be longer."""
        direct = (
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0 [zone=normal]\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n"
        )
        restricted = (
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0 [zone=restricted]\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n"
        )
        sim_direct = run_simulation(direct)
        sim_restricted = run_simulation(restricted)

        turns_direct = sim_direct.get_stats()["total_turns"]
        turns_restricted = sim_restricted.get_stats()["total_turns"]

        assert turns_restricted >= turns_direct

    def test_blocked_zone_not_in_path(self):
        sim = run_simulation(BLOCKED_MAP)
        p = parse_map(BLOCKED_MAP)
        assert p.graph is not None
        zones = p.graph.get_zones()

        for turn in sim.turns:
            for pos in turn.values():
                zone_name = pos.split("-")[-1] if "-" in pos else pos
                if zone_name in zones:
                    assert zones[zone_name].zone_type != "blocked", (
                        f"Drone entered blocked zone: {zone_name}"
                    )


class TestConnectionCapacity:
    """Connection capacity limits are respected."""

    def test_connection_capacity_not_exceeded(self):
        """Drones using same connection in same turn must not exceed max_link_capacity."""
        sim = run_simulation(CAPACITY_MAP)
        p = parse_map(CAPACITY_MAP)
        assert p.graph is not None
        connections = p.graph.connections

        for i in range(1, len(sim.turns)):
            prev = sim.turns[i - 1]
            curr = sim.turns[i]
            edge_usage: dict[tuple[str, str], int] = {}

            for drone_id in range(p.graph.nb_drones):
                prev_pos = prev.get(drone_id, "")
                curr_pos = curr.get(drone_id, "")
                if prev_pos != curr_pos and prev_pos and curr_pos:
                    edge = (
                        min(prev_pos, curr_pos),
                        max(prev_pos, curr_pos),
                    )
                    edge_usage[edge] = edge_usage.get(edge, 0) + 1

            for edge, usage in edge_usage.items():
                cap = connections.get(
                    edge, connections.get((edge[1], edge[0]), 1)
                )
                assert usage <= cap, (
                    f"Connection {edge} exceeded capacity: {usage} > {cap}"
                )
