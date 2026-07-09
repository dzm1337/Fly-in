from src.core.zone import Zone


class Graph:
    def __init__(self) -> None:
        self.nb_drones: int = 0

        self.zones: dict[str, Zone] = {}
        self.adjacency_list: dict[str, list[str]] = {}

        self.end_zone: Zone | None = None
        self.start_zone: Zone | None = None
        self.connections: dict[tuple[str, str], int] = {}

    def add_drones(self, nb_drones: int) -> None:
        self.nb_drones = nb_drones

    def add_zone(
        self, zone: Zone, is_start: bool = False, is_end: bool = False
    ) -> None:
        self.zones[zone.name] = zone
        self.adjacency_list[zone.name] = []

        if is_start:
            self.start_zone = zone
        if is_end:
            self.end_zone = zone

    def add_adjacency(
        self, z1_name: str, z2_name: str, max_link_capacity: int = 1
    ) -> None:
        if z1_name in self.adjacency_list and z2_name in self.adjacency_list:
            self.adjacency_list[z1_name].append(z2_name)
            self.adjacency_list[z2_name].append(z1_name)
            self.connections[(z1_name, z2_name)] = max_link_capacity
            self.connections[(z2_name, z1_name)] = max_link_capacity

    def get_zones(self) -> dict[str, Zone]:
        return self.zones

    def get_adjacency_list(self) -> dict[str, list[str]]:
        return self.adjacency_list
