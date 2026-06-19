from src.visualizer import run_visualizer
from pathlib import Path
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
        run_visualizer(parser.graph)
        print("SUCCESS!")
    except (ValueError, KeyError) as e:
        print(e)
        exit(1)

if __name__ == "__main__":
    main()
