import os
import sys
import tempfile

from src.algorithm import PathFinder
from src.parser import Parser
from src.simulation import Simulation

sys.path.insert(0, os.path.dirname(__file__))

# ──────────────────────────────────────────
# helpers
# ──────────────────────────────────────────


def make_map(content: str) -> str:
    """Write content to a temp file and return its path."""
    f = tempfile.NamedTemporaryFile(
        mode="w", suffix=".txt", delete=False, encoding="utf-8"
    )
    f.write(content)
    f.flush()
    f.close()
    return f.name


def parse_map(content: str) -> Parser:
    """Parse a map string and return the Parser object."""
    path = make_map(content)
    parser = Parser(path)
    parser.assure_params()
    os.unlink(path)
    return parser


def run_simulation(content: str) -> Simulation:
    """Full pipeline: parse → find paths → simulate."""
    path = make_map(content)
    parser = Parser(path)
    parser.assure_params()
    os.unlink(path)

    assert parser.graph is not None
    finder = PathFinder(parser.graph)
    paths = finder.run()
    sim = Simulation(parser.graph, paths)
    sim.run()
    return sim


# ──────────────────────────────────────────
# shared map strings
# ──────────────────────────────────────────

LINEAR_MAP = """\
nb_drones: 2
start_hub: A 0 0
hub: B 5 0
end_hub: C 10 0
connection: A-B
connection: B-C
"""

FORK_MAP = """\
nb_drones: 4
start_hub: start 0 0
hub: mid1 3 3
hub: mid2 3 -3
end_hub: goal 6 0
connection: start-mid1
connection: start-mid2
connection: mid1-goal
connection: mid2-goal
"""

CAPACITY_MAP = """\
nb_drones: 4
start_hub: S 0 0
hub: M 5 0 [max_drones=2]
end_hub: E 10 0
connection: S-M [max_link_capacity=2]
connection: M-E [max_link_capacity=2]
"""

RESTRICTED_MAP = """\
nb_drones: 2
start_hub: S 0 0
hub: R 5 0 [zone=restricted]
end_hub: E 10 0
connection: S-R
connection: R-E
"""

PRIORITY_MAP = """\
nb_drones: 2
start_hub: S 0 0
hub: P 5 0 [zone=priority]
hub: N 5 5 [zone=normal]
end_hub: E 10 0
connection: S-P
connection: S-N
connection: P-E
connection: N-E
"""

BLOCKED_MAP = """\
nb_drones: 1
start_hub: S 0 0
hub: BL 5 0 [zone=blocked]
hub: OK 5 5
end_hub: E 10 0
connection: S-BL
connection: S-OK
connection: OK-E
"""

COMMENT_MAP = """\
# This is a comment
nb_drones: 1
# another comment
start_hub: A 0 0
end_hub: B 10 0
connection: A-B
"""

METADATA_ORDER_MAP = """\
nb_drones: 1
start_hub: S 0 0 [color=blue zone=normal]
hub: M 5 0 [max_drones=2 color=red zone=priority]
end_hub: E 10 0 [color=green]
connection: S-M
connection: M-E
"""
