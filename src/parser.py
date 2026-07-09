import re

from src.core.graph import Graph
from src.core.map_config import MapConfig
from src.core.zone import Zone


class Parser:
    def __init__(self, path: str) -> None:
        self.config = MapConfig(path)
        self.graph: Graph | None = None
        self.start_coords = None
        self.end_coords = None
        self.valid_zone_types = ("normal", "blocked", "restricted", "priority")
        self.valid_metadata_names = (
            "zone",
            "color",
            "max_link_capacity",
            "max_drones",
        )

    def assure_params(self) -> None:
        lines = self.config.load()
        zone_names: list[str] = []
        valid_connections: list[tuple[str, str]] = []

        if not lines:
            raise ValueError("ERROR: The map file is empty.")

        self._validate_bounds(lines)

        for line_num, content in lines:
            param_name, param_value = MapConfig.split_line(line_num, content)

            if line_num == lines[0][0]:
                self._handle_nb_drones(param_name, param_value, line_num)
                continue

            if param_name in ("hub", "start_hub", "end_hub"):
                self._handle_hub(param_name, param_value, line_num, zone_names)
            elif param_name == "connection":
                self._handle_connection(
                    param_value, line_num, zone_names, valid_connections
                )
            else:
                raise KeyError(
                    f"ERROR: line {line_num} — "
                    f"Unknown parameter '{param_name}'"
                )

    def _handle_nb_drones(
        self, param_name: str, param_value: str, line_num: int
    ) -> None:
        if param_name != "nb_drones":
            raise ValueError(
                f"ERROR: line {line_num} — Invalid name "
                f"for parameter nb_drones [ {param_name} ]"
            )
        nb_drones = self._int_conversion("nb_drones", param_value, line_num)
        self.graph = Graph()
        self.graph.add_drones(nb_drones)

    def _handle_hub(
        self,
        param_name: str,
        param_value: str,
        line_num: int,
        zone_names: list[str],
    ) -> None:
        parts = self._clean_parts(param_value)
        if len(parts) < 3:
            raise ValueError(
                f"ERROR: line {line_num} — Missing required "
                "fields for hub. Expected: <name> <x> <y>"
            )
        name, x_raw, y_raw = parts[0], parts[1], parts[2]
        metadata_items = parts[3:]

        self._validate_zone_name(name, line_num)

        if name in zone_names:
            raise KeyError(
                f"ERROR: line {line_num} — Duplicate zone name: '{name}'"
            )

        x = self._int_conversion("coordinates", x_raw, line_num)
        y = self._int_conversion("coordinates", y_raw, line_num)
        coords = (x, y)

        if param_name == "start_hub":
            self.start_coords = coords  # type: ignore[assignment]
        elif param_name == "end_hub":
            self.end_coords = coords  # type: ignore[assignment]

        if (
            self.start_coords
            and self.end_coords
            and self.start_coords == self.end_coords
        ):
            raise ValueError(
                f"ERROR: line {line_num} — start_hub and end_hub "
                "can not have the same coordinates"
            )

        if metadata_items:
            self._validate_metadata_block(metadata_items, "hub", line_num)

        zone = Zone(name, coords)
        if metadata_items:
            meta_dict = {}
            for item in metadata_items:
                k, v = item.split("=", 1)
                meta_dict[k] = v
            zone.apply_metadata(meta_dict)

        zone_names.append(name)

        if self.graph is None:
            raise ValueError("ERROR: Graph not initialized")

        self.graph.add_zone(
            zone,
            is_start=(param_name == "start_hub"),
            is_end=(param_name == "end_hub"),
        )

    def _handle_connection(
        self,
        param_value: str,
        line_num: int,
        zone_names: list[str],
        valid_connections: list[tuple[str, str]],
    ) -> None:
        parts = self._clean_parts(param_value)
        if not parts:
            raise ValueError(
                f"ERROR: line {line_num} — Missing connection definition."
            )

        connection_str = parts[0]
        metadata_items = parts[1:]

        if "-" not in connection_str:
            raise KeyError(
                f"ERROR: line {line_num} — Connection must use '-': "
                "<zone1>-<zone2>"
            )

        z1, z2 = connection_str.split("-", maxsplit=1)

        if z1 not in zone_names or z2 not in zone_names:
            raise KeyError(
                f"ERROR: line {line_num} — Connection "
                f"references undefined zone: '{connection_str}'"
            )

        conn_tuple = tuple(sorted([z1, z2]))
        if conn_tuple in valid_connections:
            raise KeyError(
                f"ERROR: line {line_num} — The same connection must "
                f"not appear more than once [ {connection_str} ]"
            )

        max_cap = 1

        if metadata_items:
            self._validate_metadata_block(
                metadata_items, "connection", line_num
            )
            meta_dict = {}
            for items in metadata_items:
                k, v = items.split("=", 1)
                meta_dict[k] = v
            if "max_link_capacity" in meta_dict:
                max_cap = self._int_conversion(
                    "max_link_capacity",
                    meta_dict["max_link_capacity"],
                    line_num,
                )

        if self.graph is None:
            raise ValueError("ERROR: Graph not initialized.")

        self.graph.add_adjacency(z1, z2, max_cap)
        valid_connections.append(conn_tuple)  # type: ignore[arg-type]

    def _int_conversion(self, label: str, value: str, line_num: int) -> int:
        try:
            val = int(value)
            if label != "coordinates" and val <= 0:
                raise ValueError
            return val
        except (ValueError, TypeError):
            raise ValueError(
                f"ERROR: line {line_num} — {label} "
                f"must be a positive integer [ {value} ]"
            )

    def _validate_zone_name(self, name: str, line_num: int) -> None:
        if re.search(r"[ \-]", name):
            raise ValueError(
                f"ERROR: line {line_num} — zone name '{name}' "
                "contains invalid character ' ' or '-'"
            )

    def _validate_metadata_block(
        self, items: list[str], type_metadata: str, line_num: int
    ) -> None:
        if type_metadata not in ("hub", "connection"):
            raise ValueError(
                f"ERROR: line {line_num} — Invalid name for "
                f"metadata block type '{type_metadata}'."
            )

        for item in items:
            if "=" not in item:
                raise ValueError(
                    f"ERROR: line {line_num} — Metadata block "
                    f"must be syntactically valid (key=value) [ {item} ]."
                )

            item_splitted = item.split("=", 1)
            key, value = item_splitted[0], item_splitted[1]

            if key not in self.valid_metadata_names:
                raise ValueError(
                    f"ERROR: line {line_num} — Invalid parameter name "
                    f"'{key}' in metadata block."
                )

            if key == "color" and not value.isalpha():
                raise ValueError(
                    f"ERROR: line {line_num} — {key} must contain "
                    f"only alphabetic characters [ {value} ]"
                )

            elif key == "zone" and value not in self.valid_zone_types:
                raise ValueError(
                    f"ERROR: line {line_num} — [ {value} ] - Zone type "
                    f"must be one of: normal, blocked, restricted, priority"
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
                f"ERROR: Invalid amount for parameter(s) StartHub [{start_hub}"
                f"] | EndHub [{end_hub}]. Exactly 1 of each required."
            )

    def _clean_parts(self, parts: str) -> list[str]:
        return parts.replace("[", "").replace("]", "").split()
