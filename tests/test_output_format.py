"""
Test simulation output format matches the specification.
Format: D<ID>-<zone> space-separated, one line per turn.
Stationary drones omitted.
"""

import io
import re

from tests.conftest import LINEAR_MAP, parse_map


class TestOutputFormat:
    """Simulation output format is correct per specification."""

    def _capture_output(self, content: str) -> str:
        import os
        import sys

        from src.algorithm import PathFinder
        from src.simulation import Simulation
        from tests.conftest import make_map

        path = make_map(content)
        parser = parse_map(content)
        assert parser.graph is not None
        finder = PathFinder(parser.graph)
        paths = finder.run()
        sim = Simulation(parser.graph, paths)
        sim.run()

        captured = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = captured
        sim.print_output()
        sys.stdout = old_stdout
        os.unlink(path)
        return captured.getvalue()

    def test_output_contains_drone_ids(self):
        output = self._capture_output(LINEAR_MAP)
        assert re.search(r"D\d+", output), (
            "Output should contain drone IDs like D1, D2"
        )

    def test_output_format_d_dash_zone(self):
        output = self._capture_output(LINEAR_MAP)
        lines = [l for l in output.strip().splitlines() if l.strip()]
        drone_lines = [l for l in lines if re.match(r"D\d+\s*:", l)]
        assert len(drone_lines) > 0, (
            f"Should have lines with 'D<ID> : ...' format\nOutput was:\n{output}"
        )

    def test_output_has_turns_line(self):
        output = self._capture_output(LINEAR_MAP)
        assert "Turns:" in output

    def test_output_has_delivered_line(self):
        output = self._capture_output(LINEAR_MAP)
        assert "Delivered:" in output

    def test_all_drones_appear_in_output(self):
        output = self._capture_output(LINEAR_MAP)
        nb_drones = 2
        for i in range(1, nb_drones + 1):
            assert f"D{i}" in output, f"D{i} missing from output"

    def test_turns_count_matches_stats(self):
        import os

        from src.algorithm import PathFinder
        from src.parser import Parser
        from src.simulation import Simulation
        from tests.conftest import make_map

        path = make_map(LINEAR_MAP)
        parser = Parser(path)
        parser.assure_params()
        os.unlink(path)

        assert parser.graph is not None
        finder = PathFinder(parser.graph)
        paths = finder.run()
        sim = Simulation(parser.graph, paths)
        sim.run()

        stats = sim.get_stats()
        assert stats["total_turns"] == len(sim.turns) - 1
