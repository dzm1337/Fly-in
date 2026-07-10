"""
Edge cases: disconnected graphs, extreme capacities,
single drone, bottlenecks, etc.
"""

import os

import pytest

from src.algorithm import PathFinder
from src.parser import Parser
from tests.conftest import make_map, run_simulation


class TestEdgeCases:
    """Edge cases are handled gracefully."""

    def test_single_drone(self):
        content = (
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n"
        )
        sim = run_simulation(content)
        assert sim.get_stats()["delivered"] == 1

    def test_many_drones_high_capacity(self):
        content = (
            "nb_drones: 10\nstart_hub: S 0 0\n"
            "hub: M 5 0 [max_drones=10]\n"
            "end_hub: E 10 0\n"
            "connection: S-M [max_link_capacity=10]\n"
            "connection: M-E [max_link_capacity=10]\n"
        )
        sim = run_simulation(content)
        assert sim.get_stats()["delivered"] == 10

    def test_disconnected_graph_raises(self):
        content = (
            "nb_drones: 1\nstart_hub: S 0 0\nhub: ISLAND 5 0\n"
            "end_hub: E 10 0\nconnection: S-ISLAND\n"
        )
        path = make_map(content)
        parser = Parser(path)
        parser.assure_params()
        os.unlink(path)
        assert parser.graph is not None
        finder = PathFinder(parser.graph)
        with pytest.raises(ValueError, match="No valid path"):
            finder.run()

    def test_bottleneck_single_capacity(self):
        """One bottleneck zone with max_drones=1."""
        content = (
            "nb_drones: 3\nstart_hub: S 0 0\n"
            "hub: NECK 5 0 [max_drones=1]\n"
            "end_hub: E 10 0\n"
            "connection: S-NECK\nconnection: NECK-E\n"
        )
        sim = run_simulation(content)
        assert sim.get_stats()["delivered"] == 3

    def test_all_blocked_except_one_path(self):
        content = (
            "nb_drones: 1\nstart_hub: S 0 0\n"
            "hub: BLOCKED1 3 0 [zone=blocked]\n"
            "hub: BLOCKED2 3 2 [zone=blocked]\n"
            "hub: OK 3 4\n"
            "end_hub: E 6 4\n"
            "connection: S-BLOCKED1\n"
            "connection: S-BLOCKED2\n"
            "connection: S-OK\n"
            "connection: OK-E\n"
        )
        sim = run_simulation(content)
        assert sim.get_stats()["delivered"] == 1

    def test_very_large_drone_count(self):
        content = (
            "nb_drones: 20\nstart_hub: S 0 0\n"
            "hub: A 1 0 [max_drones=20]\nhub: B 2 0 [max_drones=20]\n"
            "end_hub: E 3 0\n"
            "connection: S-A [max_link_capacity=20]\n"
            "connection: A-B [max_link_capacity=20]\n"
            "connection: B-E [max_link_capacity=20]\n"
        )
        sim = run_simulation(content)
        assert sim.get_stats()["delivered"] == 20

    def test_direct_start_to_end(self):
        """Direct connection start→end."""
        content = (
            "nb_drones: 2\nstart_hub: S 0 0\nend_hub: E 1 0\n"
            "connection: S-E [max_link_capacity=2]\n"
        )
        sim = run_simulation(content)
        stats = sim.get_stats()
        assert stats["delivered"] == 2
        assert stats["total_turns"] == 1

    def test_priority_zone_chosen_over_normal(self):
        """When cost is equal, priority zone should be preferred."""
        content = (
            "nb_drones: 1\nstart_hub: S 0 0\n"
            "hub: P 5 5 [zone=priority]\n"
            "hub: N 5 -5 [zone=normal]\n"
            "end_hub: E 10 0\n"
            "connection: S-P\nconnection: S-N\n"
            "connection: P-E\nconnection: N-E\n"
        )
        path = make_map(content)
        parser = Parser(path)
        parser.assure_params()
        os.unlink(path)
        assert parser.graph is not None
        finder = PathFinder(parser.graph)
        paths = finder.run()
        assert any("P" in p for p in paths), "Priority zone should be used"

    def test_restricted_zone_transit_two_turns(self):
        """Drone going through restricted zone takes 2 turns for that hop."""
        content = (
            "nb_drones: 1\nstart_hub: S 0 0\n"
            "hub: R 5 0 [zone=restricted]\n"
            "end_hub: E 10 0\n"
            "connection: S-R\nconnection: R-E\n"
        )
        sim = run_simulation(content)
        # Path S->R (2 turns) -> E (1 turn) = 3 turns total
        assert sim.get_stats()["total_turns"] >= 3
