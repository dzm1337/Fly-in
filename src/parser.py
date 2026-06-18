import re
from pathlib import Path
from zone import Zone
from graph import Graph


class Parser:
    def __init__(self, path_to_file: str) -> None:
        self.path_to_file = path_to_file
        self.valid_zone_names = ("normal", "blocked", "restricted", "priority")
        self.valid_metadata_names = (
            "zone",
            "color",
            "max_link_capacity",
            "max_drones",
        )
        self.start_coords = None
        self.end_coords = None
        self.graph = None
        self.zone = None

    def _retrieve_content(self) -> list[tuple[int, str]]:
        cleaned: list[tuple[int, str]] = []
        with open(self.path_to_file, "r", encoding="utf-8") as file:
            for i, line in enumerate(file, 1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                cleaned.append((i, line))
        return cleaned

    def _int_conversion(self, label: str, value: str, line_num: int) -> int:
        try:
            val = int(value)
            if label != "coordinates" and val <= 0:
                raise ValueError
            return val
        except (ValueError, TypeError):
            raise ValueError(
                f"ERROR: line {line_num} — {label} must be a positive integer [ {value} ]"
            )

    def _validate_zone_name(self, name: str, line_num: int) -> None:
        if re.search(r"[ \-]", name):
            raise ValueError(
                f"ERROR: line {line_num} — zone name '{name}' contains invalid character ' ' or '-'"
            )

    def _validate_metadata_block(
        self, metadata_items: list[str], type_metadata: str, line_num: int
    ) -> None:
        if type_metadata not in ("hub", "connection"):
            raise ValueError(
                f"ERROR: line {line_num} — Invalid name for metadata block type '{type_metadata}'."
            )

        for item in metadata_items:
            if "=" not in item:
                raise ValueError(
                    f"ERROR: line {line_num} — Metadata block must be syntactically valid (key=value) [ {item} ]."
                )

            item_splitted = item.split("=", 1)
            key, value = item_splitted[0], item_splitted[1]

            if key not in self.valid_metadata_names:
                raise ValueError(
                    f"ERROR: line {line_num} — Invalid parameter name '{key}' in metadata block."
                )

            if key == "color" and not value.isalpha():
                raise ValueError(
                    f"ERROR: line {line_num} — {key} must contain only alphabetic characters [ {value} ]"
                )

            elif key == "zone" and value not in self.valid_zone_names:
                raise ValueError(
                    f"ERROR: line {line_num} — [ {value} ] - Zone type must be one of: normal, blocked, restricted, priority"
                )

            elif key in ("max_drones", "max_link_capacity"):
                self._int_conversion(key, value, line_num)

    def _validate_bounds(self, content: list[tuple[int, str]]) -> None:
        start_hub = sum(
            1 if "start_hub:" in line else 0 for _, line in content
        )
        end_hub = sum(1 if "end_hub:" in line else 0 for _, line in content)

        if start_hub != 1 or end_hub != 1:
            raise ValueError(
                f"ERROR: Invalid amount for parameter(s) StartHub [{start_hub}] | EndHub [{end_hub}]. Exactly 1 of each required."
            )

    def _assure_params(self) -> None:
        lines = self._retrieve_content()
        zone_names: list[str] = []
        valid_connections: list[tuple[str, str]] = []

        if not lines:
            raise ValueError("ERROR: The map file is empty.")

        self._validate_bounds(lines)

        for line_num, content in lines:
            if ":" not in content:
                raise KeyError(
                    f"ERROR: line {line_num} — Every parameter must contain ':'"
                )

            param_name, param_value = [
                x.strip() for x in content.split(":", 1)
            ]

            if line_num == lines[0][0]:
                if param_name != "nb_drones":
                    raise ValueError(
                        f"ERROR: line {line_num} — Invalid name for parameter nb_drones [ {param_name} ]"
                    )
                nb_drones = self._int_conversion("nb_drones", param_value, line_num)
                self.graph = Graph(nb_drones)
                continue

            clean_value = param_value.replace("[", "").replace("]", "")
            all_parts = clean_value.split()

            if param_name in ("hub", "start_hub", "end_hub"):
                if len(all_parts) < 3:
                    raise ValueError(
                        f"ERROR: line {line_num} — Missing required fields for hub. Expected: <name> <x> <y>"
                    )

                zone_params = all_parts[:3]
                metadata_items = all_parts[3:]

                name = zone_params[0]
                self._validate_zone_name(name, line_num)

                if name in zone_names:
                    raise KeyError(
                        f"ERROR: line {line_num} — Each zone must have a unique name. Duplicate detected: [ {name} ]"
                    )

                x = self._int_conversion(
                    "coordinates", zone_params[1], line_num
                )
                y = self._int_conversion(
                    "coordinates", zone_params[2], line_num
                )
                zone_names.append(name)

                coords = (x, y)
                if param_name == "start_hub":
                    self.start_coords = coords
                elif param_name == "end_hub":
                    self.end_coords = coords

                if (
                    self.start_coords
                    and self.end_coords
                    and self.start_coords == self.end_coords
                ):
                    raise ValueError(
                        f"ERROR: line {line_num} — start_hub and end_hub can not have the same coordinates"
                    )

                if metadata_items:
                    self._validate_metadata_block(
                        metadata_items, "hub", line_num
                    )

                zone = Zone(zone_params[0], coords)
                if metadata_items:
                    meta_dict = {}
                    for item in metadata_items:
                        k, v = item.split("=", 1)
                        meta_dict[k] = v
                    zone.apply_metadata(meta_dict)

                is_start = (param_name == "start_hub")
                is_end = (param_name == "end_hub")

                self.graph.add_zone(zone, is_start, is_end)
                

            elif param_name == "connection":
                if not all_parts:
                    raise ValueError(
                        f"ERROR: line {line_num} — Missing target links for connection parameter."
                    )

                connection_names = all_parts[0]
                metadata_items = all_parts[1:]

                if "-" not in connection_names:
                    raise KeyError(
                        f"ERROR: line {line_num} — Connections must linked with '-': <zone1>-<zone2>"
                    )

                z1, z2 = connection_names.split("-", 1)
                if z1 not in zone_names or z2 not in zone_names:
                    raise KeyError(
                        f"ERROR: line {line_num} — Connection references undefined zone: {connection_names}"
                    )

                conn_tuple = tuple(sorted([z1, z2]))
                if conn_tuple in valid_connections:
                    raise KeyError(
                        f"ERROR: line {line_num} — The same connection must not appear more than once [ {connection_names} ]"
                    )
                valid_connections.append(conn_tuple)

                if metadata_items:
                    self._validate_metadata_block(
                        metadata_items, "connection", line_num
                    )
                self.graph.add_adjacency(z1, z2)
        
    def print_zones(self):
        return self.graph.get_zones, self.graph.get_adjacency_list


if __name__ == "__main__":
    path_to_file = (
        Path(__file__).parent.parent
        / "maps"
        / "challenger"
        / "01_the_impossible_dream.txt"
    )
    try:
        parser = Parser(path_to_file)
        parser.print_zones()
    except (ValueError, KeyError) as e:
        print(e)
        exit(1)
