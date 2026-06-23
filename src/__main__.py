from pathlib import Path
from src.algorithm import Dijkstra
from src.parser import Parser


def main():
    path_to_file = (
        Path(__file__).parent.parent
        / "maps"
        / "challenger"
        / "01_the_impossible_dream.txt"
    )
    try:
        parser = Parser(path_to_file)
        parser.assure_params()
        graph = parser.graph
        zones = graph.get_zones()
        adjacency = graph.get_adjacency_list()
        print("-=-=-= Zones -=-=-=")
        print()

        print(zones)

        print()
        print("-=-=-= Adjacency List -=-=-=")
        print()

        for connection, possible_adjacency in adjacency.items():
            print(f"{connection} | {possible_adjacency}")

        print()

        dijkstra = Dijkstra(graph)
        print("SUCCESS!")
        print()
        dijkstra.run()
    except (ValueError, KeyError) as e:
        print(e)
        exit(1)


if __name__ == "__main__":
    main()
