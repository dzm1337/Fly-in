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

    def _int_conversion(self, error_spec: str, num: any) -> int:
        try:
            return int(num)
        except (ValueError, TypeError):
            print(f"ERROR: {error_spec} must value be an integer [ {num} ]")
            exit(1)

    def _validate_metadata_block(self, metadata: list[str], type_metadata: str) -> None:
        if type_metadata not in ("hub", "connection"):
            raise ValueError(f"ERROR: Invalid Name for metadata block {type_metadata}.")

        to_delete = 3 - len(metadata) if type_metadata == "hub" else 1
        metadata = metadata[to_delete:]
        cleaned = " ".join(metadata).replace("[", "").replace("]", "").split(" ")

        valid_metadata_names: tuple[str] = (
            "zone",
            "color",
            "max_link_capacity",
            "max_drones",
        )
        valid_zone_names: tuple[str] = ("normal", "blocked", "restricted", "priority")

        for item in cleaned:
            item_splitted = item.split("=")
            if "=" not in item:
                raise ValueError(
                    "ERROR: Any metadata block "
                    "(e.g., [zone=... color=...] for zones, ",
                    "[max_link_capacity=...] for connections) must be "
                    " syntactically valid.",
                )
            if item_splitted[0] not in valid_metadata_names:
                raise ValueError(
                    "Invalid name for parameter "
                    f"in metadata block {item_splitted[0]}",
                )
            if item_splitted[0] == "color" and not item_splitted[1].isalpha():
                raise ValueError(
                    f"ERROR: {item_splitted[0]} must contain "
                    "only alphabetic characters"
                )
            elif (
                item_splitted[0] == "zone" and item_splitted[1] not in valid_zone_names
            ):
                raise ValueError(
                    f"ERROR: [{item_splitted[1]}] - Zone types must be one of"
                    ": normal, blocked, restricted, priority"
                )

            elif (
                item_splitted[0] == "max_drones"
                or item_splitted[0] == "max_link_capacity"
            ):
                self._int_conversion(f"{item_splitted[1]}", item_splitted[1])

    def _assure_params(self) -> None:
        lines = self._retrieve_content()
        zone_names: list[str] = []
        valid_connections: list[str] = []

        self._validate_bounds(lines)
        for i in range(len(lines)):
            param_name: str = lines[i].split(":")[0].strip()
            param_value: any = lines[i].split(":")[1].strip()

            if i == 0 and param_name != "nb_drones":
                raise ValueError(
                    f"ERROR: Invalid name for parameter nb_drones [ {param_name} ]"
                )

            elif i == 0 and param_name == "nb_drones":
                param_value = self._int_conversion("nb_drones", param_value)
                if param_value < 0:
                    raise ValueError(
                        "ERROR: number of drones must be a positive integer"
                    )

            if (
                param_name == "hub"
                or param_name == "start_hub"
                or param_name == "end_hub"
            ):
                zone_params = param_value.split(" ")
                if len(zone_params) < 1:
                    raise ValueError(
                        f"ERROR: unexpected amount of parameters for connection | {len(zone_params)}."
                    )
                self._validate_hubs(zone_params)
                self._validate_metadata_block(zone_params, "hub")
                zone_names.append(zone_params[0])

            if param_name == "connection":
                connections_params = param_value.split(" ")
                if not 1 <= len(connections_params) <= 2:
                    raise ValueError(
                        f"ERROR: unexpected amount of parameters for connection | {len(connections_params)}."
                    )
                if len(connections_params) == 2:
                    self._validate_metadata_block(connections_params, "connection")
                connection_names = "".join(connections_params[:1])
                valid_connections.append("".join(sorted(connection_names)))

        print(len(set(valid_connections)), print(len(valid_connections)))
        if len(set(valid_connections)) != len(valid_connections):
            raise ValueError(
                "ERROR: The same connection must not appear more than once ",
                "(e.g., a-b and b-a are considered duplicates).",
            )
        if len(set(zone_names)) != len(zone_names):
            raise KeyError(
                "Each zone must have a unique name (Duplicates not allowed)."
            )

    def _validate_bounds(self, content: list[str]):
        start_hub = sum(1 if line.count("start_hub") else 0 for line in content)
        end_hub = sum(1 if line.count("end_hub") else 0 for line in content)
        wrong_hub_msg: str = ""

        if start_hub != 1 or end_hub != 1:
            wrong_hub_msg = (
                f"StartHub ({start_hub})"
                if start_hub != 1 and end_hub == 1
                else f"EndHub ({end_hub})"
            )

        if start_hub != 1 and end_hub != 1:
            wrong_hub_msg = f"StartHub {start_hub} | EndHub {end_hub}"

        if wrong_hub_msg:
            raise ValueError(f"ERROR: Invalid Amount {wrong_hub_msg}")

    def _validate_hubs(self, zone_params: any) -> None:
        self._int_conversion("Coordinates", zone_params[1])
        self._int_conversion("Coordinates", zone_params[2])

        if zone_params[0] in [
            "\t",
            "\n",
            "\v",
            "\f",
            "\r",
            " ",
            chr(8211),
            chr(8212),
            chr(8213),
        ]:
            raise ValueError("ERROR: Zone names must not contain spaces or dashes.")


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
    except (ValueError, KeyError) as e:
        print(e)
