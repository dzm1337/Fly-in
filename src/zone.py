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
        elif "color" in metadata:
            self.zone_type = metadata["color"]
        elif "max_drones" in metadata:
            self.zone_type = int(metadata["max_drones"])
