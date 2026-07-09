import sys
from argparse import ArgumentParser, Namespace
from pathlib import Path

from src.algorithm import PathFinder
from src.parser import Parser
from src.simulation import Simulation
from src.visualizer import run_visualizer

MAPS_DIR = Path(__file__).parent.parent / "maps"


def discover_maps() -> list[Path]:
    """Find all map files."""
    order = ["easy", "medium", "hard", "challenger"]
    maps: list[Path] = []

    for difficulty in order:
        folder = MAPS_DIR / difficulty
        if folder.exists():
            maps.extend(sorted(folder.glob("*.txt")))

    return maps


def pick_map() -> Path:
    """Ask the user to choose a map."""
    maps = discover_maps()

    if not maps:
        print("ERROR: No maps found.")
        sys.exit(1)

    print("=" * 50)
    print("FLY-IN — Drone Routing Simulator")
    print("=" * 50)
    print()

    current_folder = ""
    for index, map_file in enumerate(maps):
        folder = map_file.parent.name.upper()
        if folder != current_folder:
            current_folder = folder
            print(f"[{current_folder}]")
        print(f"{index + 1:>2}. {map_file.stem}")

    print()

    while True:
        try:
            choice = input(f"Select a map (1-{len(maps)}): ").strip()
            selected = int(choice) - 1
            if 0 <= selected < len(maps):
                print()
                return maps[selected]
            print("Invalid choice.")
        except ValueError:
            print("Please enter a valid number.")
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            sys.exit(0)


def parse_args() -> Namespace:
    parser = ArgumentParser(description="FLY-IN - Drone Routing Simulator")
    parser.add_argument(
        "--no-visualizer",
        action="store_true",
        help="Run simulation without launching the visualizer",
    )
    parser.add_argument(
        "--no-output",
        action="store_true",
        help="Do not display the file path output",
    )
    return parser.parse_args()


def main() -> None:
    """Program entry point."""
    args = parse_args()
    try:
        path_to_file = pick_map()
        parser = Parser(str(path_to_file))
        parser.assure_params()

        if parser.graph is None:
            raise ValueError("ERROR: Graph was not initialized.")

        graph = parser.graph

        finder = PathFinder(graph)
        drone_paths = finder.run()

        simulation = Simulation(graph, drone_paths)
        simulation.run()

        if not args.no_output:
            print("-=" * 45)
            simulation.print_output()
            print("-=" * 45)

        if not args.no_visualizer:
            print("Starting visualizer...")
            run_visualizer(graph, simulation.turns)

    except (ValueError, KeyError) as error:
        print(error)
        sys.exit(1)
    except Exception as error:
        print(f"Unexpected error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
