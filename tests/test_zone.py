from src.core.zone import Zone


class TestZone:
    """Zone entity behaves correctly."""

    def test_default_values(self):
        z = Zone("X", (1, 2))
        assert z.name == "X"
        assert z.coords == (1, 2)
        assert z.zone_type == "normal"
        assert z.max_drones == 1
        assert z.color == "none"

    def test_apply_zone_type(self):
        z = Zone("X", (0, 0))
        z.apply_metadata({"zone": "restricted"})
        assert z.zone_type == "restricted"

    def test_apply_color(self):
        z = Zone("X", (0, 0))
        z.apply_metadata({"color": "blue"})
        assert z.color == "blue"

    def test_apply_max_drones(self):
        z = Zone("X", (0, 0))
        z.apply_metadata({"max_drones": "3"})
        assert z.max_drones == 3

    def test_get_cost_normal(self):
        z = Zone("X", (0, 0))
        assert z.get_cost() == 1

    def test_get_cost_priority(self):
        z = Zone("X", (0, 0))
        z.apply_metadata({"zone": "priority"})
        assert z.get_cost() == 1

    def test_get_cost_restricted(self):
        z = Zone("X", (0, 0))
        z.apply_metadata({"zone": "restricted"})
        assert z.get_cost() == 2

    def test_get_cost_blocked(self):
        z = Zone("X", (0, 0))
        z.apply_metadata({"zone": "blocked"})
        assert z.get_cost() == float("inf")
