from pathlib import Path


class Parser:
    def __init__(self, path_to_file: str) -> None:
        self.path_to_file = path_to_file

    def _retrieve_content(self) -> list[str]:
        cleaned: list[str] = []
        with open(self.path_to_file, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                cleaned.append(line)
        return cleaned

    def _assure_params(self) -> None:
        lines = self._retrieve_content()
        start_hub = sum(1 if line.count("start_hub") else 0 for line in lines)
        end_hub = sum(1 if line.count("end_hub") else 0 for line in lines)

        if start_hub != 1 or end_hub != 1:
            wrong_hub_msg = (
                f"StartHub ({start_hub})"
                if start_hub != 1 and end_hub == 1
                else f"EndHub ({end_hub})"
            )
            if start_hub != 1 and end_hub != 1:
                wrong_hub_msg = f"StartHub {start_hub} | EndHub {end_hub}"
            raise ValueError(f"ERROR: Invalid Amount {wrong_hub_msg}")

        for i in range(len(lines)):
            param_name: str = lines[i].split(":")[0].strip()
            param_value: any = lines[i].split(":")[1].strip()

            if i == 0 and param_name != "nb_drones":
                raise ValueError(
                    f"ERROR: Invalid name for parameter nb_drones [ {param_name} ]"
                )

            if i == 0 and param_name == "nb_drones":
                if not param_value.isdigit():
                    raise ValueError(
                        f"ERROR: invalid value for number of drones [ {param_value} ]."
                    )
                param_value = int(param_value)
                if param_value < 0:
                    raise ValueError(
                        "ERROR: number of drones must be a positive integer"
                    )


if __name__ == "__main__":
    path_to_file = (
        Path(__file__).parent.parent
        / "maps"
        / "challenger"
        / "01_the_impossible_dream.txt"
    )
    try:
        parser = Parser(path_to_file)
        parser._assure_params()
    except ValueError as e:
        print(e)
