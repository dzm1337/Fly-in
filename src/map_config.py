class MapConfig:
    def __init__(self, path: str):
        self.path = path
        self.lines = list[tuple[int, str]]

    def load(self) -> list[tuple[int, str]]:
        result = []
        try:
            with open(self.path, "r", encoding="utf-8") as file:
                for i, line in enumerate(file):
                    line = line.split("#", maxsplit=1)[0].strip()
                    if line:
                        result.append((i, line))
            return result
        except (FileNotFoundError, PermissionError) as e:
            print(e)
            exit(1)

    @staticmethod
    def split_line(line_num: int, content: str) -> tuple[int, str]:
        if ":" not in content:
            raise KeyError(
                f"ERROR: line {line_num} — Every parameter must contain ':'"
            )
        param, value = content.split(":", maxsplit=1)
        return param.strip(), value.strip()
