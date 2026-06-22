class Zone:
    def __init__(self, name: str, coords: tuple[int, int]) -> None:
        self.name = name
        self.coords = coords

        self.zone_type = "normal"
        self.color = "none"
        self.max_drones = 1

    def apply_metadata(self, metadata: dict) -> None:
        if "zone" in metadata:
            self.zone_type = metadata["zone"]
        if "color" in metadata:
            self.color = metadata["color"]
        if "max_drones" in metadata:
            self.max_drones = int(metadata["max_drones"])

    def get_cost(self) -> int:
        if self.zone_type == "blocked":
            return float("inf")
        if self.zone_type == "restricted":
            return 2
        return 1  # normal, priority

    def __repr__(self) -> str:
        return (
            f"{self.name}, {self.coords}, {self.zone_type} | {self.get_cost()}"
        )
