"""
Performance benchmarks based on eval sheet targets.
These tests check turn counts against reference targets.
"""

import os

import pytest

from src.algorithm import PathFinder
from src.parser import Parser
from src.simulation import Simulation
from tests.conftest import run_simulation


def run_map_file(path: str) -> int:
    """Run simulation on a file and return total turns."""
    parser = Parser(path)
    parser.assure_params()
    assert parser.graph is not None
    finder = PathFinder(parser.graph)
    paths = finder.run()
    sim = Simulation(parser.graph, paths)
    sim.run()
    return sim.get_stats()["total_turns"]


MAPS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "maps"
)


def map_path(difficulty: str, name: str) -> str:
    return os.path.join(MAPS_DIR, difficulty, name)


def map_exists(difficulty: str, name: str) -> bool:
    return os.path.exists(map_path(difficulty, name))


# ──────────────────────────────────────────
# Inline map benchmarks (always run)
# ──────────────────────────────────────────


class TestInlinePerformance:
    """Performance tests using inline maps (no external files needed)."""

    def test_linear_2_drones_under_6_turns(self):
        content = (
            "nb_drones: 2\nstart_hub: S 0 0\nhub: A 1 0\nhub: B 2 0\nhub: C 3 0\n"
            "end_hub: E 4 0\nconnection: S-A\nconnection: A-B\n"
            "connection: B-C\nconnection: C-E\n"
        )
        sim = run_simulation(content)
        turns = sim.get_stats()["total_turns"]
        assert turns <= 6, f"Linear 2 drones: {turns} turns (target ≤ 6)"

    def test_fork_4_drones_under_8_turns(self):
        content = (
            "nb_drones: 4\nstart_hub: S 0 0\n"
            "hub: A 2 2\nhub: B 2 -2\nhub: C 4 2\nhub: D 4 -2\n"
            "end_hub: E 6 0\n"
            "connection: S-A\nconnection: S-B\n"
            "connection: A-C\nconnection: B-D\n"
            "connection: C-E\nconnection: D-E\n"
        )
        sim = run_simulation(content)
        turns = sim.get_stats()["total_turns"]
        assert turns <= 8, f"Fork 4 drones: {turns} turns (target ≤ 8)"

    def test_capacity_4_drones_under_6_turns(self):
        content = (
            "nb_drones: 4\nstart_hub: S 0 0\n"
            "hub: M 5 0 [max_drones=4]\n"
            "end_hub: E 10 0\n"
            "connection: S-M [max_link_capacity=4]\n"
            "connection: M-E [max_link_capacity=4]\n"
        )
        sim = run_simulation(content)
        turns = sim.get_stats()["total_turns"]
        assert turns <= 6, f"Capacity 4 drones: {turns} turns (target ≤ 6)"

    def test_single_drone_minimal_turns(self):
        content = (
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n"
        )
        sim = run_simulation(content)
        turns = sim.get_stats()["total_turns"]
        assert turns == 2, f"Single drone 2 hops: {turns} turns (expected 2)"


# ──────────────────────────────────────────
# File-based benchmarks (skip if no maps)
# ──────────────────────────────────────────


class TestEasyMaps:
    """Easy maps should be solved in less than 10 turns."""

    @pytest.mark.skipif(
        not os.path.exists(os.path.join(MAPS_DIR, "easy")),
        reason="maps/easy directory not found",
    )
    def test_easy_maps_under_10_turns(self):
        easy_dir = os.path.join(MAPS_DIR, "easy")
        failed = []
        for fname in os.listdir(easy_dir):
            if not fname.endswith(".txt"):
                continue
            turns = run_map_file(os.path.join(easy_dir, fname))
            if turns >= 10:
                failed.append((fname, turns))
        assert not failed, "Easy maps exceeding 10 turns: " + ", ".join(
            f"{f}={t}" for f, t in failed
        )


class TestMediumMaps:
    """Medium maps should be solved in 10–30 turns."""

    @pytest.mark.skipif(
        not os.path.exists(os.path.join(MAPS_DIR, "medium")),
        reason="maps/medium directory not found",
    )
    def test_medium_maps_under_30_turns(self):
        medium_dir = os.path.join(MAPS_DIR, "medium")
        failed = []
        for fname in os.listdir(medium_dir):
            if not fname.endswith(".txt"):
                continue
            turns = run_map_file(os.path.join(medium_dir, fname))
            if turns > 30:
                failed.append((fname, turns))
        assert not failed, "Medium maps exceeding 30 turns: " + ", ".join(
            f"{f}={t}" for f, t in failed
        )


class TestHardMaps:
    """Hard maps should be solved in less than 60 turns."""

    @pytest.mark.skipif(
        not os.path.exists(os.path.join(MAPS_DIR, "hard")),
        reason="maps/hard directory not found",
    )
    def test_hard_maps_under_60_turns(self):
        hard_dir = os.path.join(MAPS_DIR, "hard")
        failed = []
        for fname in os.listdir(hard_dir):
            if not fname.endswith(".txt"):
                continue
            turns = run_map_file(os.path.join(hard_dir, fname))
            if turns >= 60:
                failed.append((fname, turns))
        assert not failed, "Hard maps exceeding 60 turns: " + ", ".join(
            f"{f}={t}" for f, t in failed
        )
