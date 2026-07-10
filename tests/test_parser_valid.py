from tests.conftest import COMMENT_MAP, METADATA_ORDER_MAP, parse_map

# ──────────────────────────────────────────
# Valid parsing
# ──────────────────────────────────────────


class TestParserValid:
    """Parser correctly handles valid input files."""

    def test_nb_drones_parsed(self):
        p = parse_map(
            "nb_drones: 3\nstart_hub: A 0 0\nend_hub: B 1 1\nconnection: A-B\n"
        )
        assert p.graph is not None
        assert p.graph.nb_drones == 3

    def test_start_hub_registered(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 10 10\nconnection: S-E\n"
        )
        assert p.graph is not None
        assert p.graph.start_zone is not None
        assert p.graph.start_zone.name == "S"

    def test_end_hub_registered(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 10 10\nconnection: S-E\n"
        )
        assert p.graph is not None
        assert p.graph.end_zone is not None
        assert p.graph.end_zone.name == "E"

    def test_regular_hub_added(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 5\n"
            "end_hub: E 10 10\nconnection: S-M\nconnection: M-E\n"
        )
        assert p.graph is not None
        assert "M" in p.graph.get_zones()

    def test_connection_added(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: A 0 0\nend_hub: B 10 0\nconnection: A-B\n"
        )
        assert p.graph is not None
        adj = p.graph.get_adjacency_list()
        assert "B" in adj["A"]
        assert "A" in adj["B"]

    def test_comments_ignored(self):
        p = parse_map(COMMENT_MAP)
        assert p.graph is not None
        assert p.graph.nb_drones == 1

    def test_metadata_any_order(self):
        p = parse_map(METADATA_ORDER_MAP)
        assert p.graph is not None
        zones = p.graph.get_zones()
        assert zones["M"].zone_type == "priority"
        assert zones["M"].max_drones == 2

    def test_default_zone_type_normal(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0\nend_hub: E 10 0\nconnection: S-M\nconnection: M-E\n"
        )
        assert p.graph is not None
        assert p.graph.get_zones()["M"].zone_type == "normal"

    def test_default_max_drones_one(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0\nend_hub: E 10 0\nconnection: S-M\nconnection: M-E\n"
        )
        assert p.graph is not None
        assert p.graph.get_zones()["M"].max_drones == 1

    def test_default_link_capacity_one(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 10 0\nconnection: S-E\n"
        )
        assert p.graph is not None
        assert p.graph.connections[("S", "E")] == 1

    def test_custom_link_capacity(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 10 0\nconnection: S-E [max_link_capacity=3]\n"
        )
        assert p.graph is not None
        assert p.graph.connections[("S", "E")] == 3

    def test_zone_coordinates(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 3 7\nend_hub: E 10 0\nconnection: S-E\n"
        )
        assert p.graph is not None
        assert p.graph.get_zones()["S"].coords == (3, 7)

    def test_negative_coordinates_accepted(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S -5 -3\nend_hub: E 0 0\nconnection: S-E\n"
        )
        assert p.graph is not None
        assert p.graph.get_zones()["S"].coords == (-5, -3)

    def test_all_zone_types_valid(self):
        content = (
            "nb_drones: 1\n"
            "start_hub: S 0 0\n"
            "hub: A 1 0 [zone=normal]\n"
            "hub: B 2 0 [zone=restricted]\n"
            "hub: C 3 0 [zone=priority]\n"
            "hub: D 4 0 [zone=blocked]\n"
            "end_hub: E 5 0\n"
            "connection: S-A\nconnection: A-E\n"
        )
        p = parse_map(content)
        assert p.graph is not None
        zones = p.graph.get_zones()
        assert zones["A"].zone_type == "normal"
        assert zones["B"].zone_type == "restricted"
        assert zones["C"].zone_type == "priority"
        assert zones["D"].zone_type == "blocked"

    def test_color_metadata(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: S 0 0 [color=red]\nend_hub: E 10 0\nconnection: S-E\n"
        )
        assert p.graph is not None
        assert p.graph.get_zones()["S"].color == "red"

    def test_bidirectional_connection(self):
        p = parse_map(
            "nb_drones: 1\nstart_hub: A 0 0\nend_hub: B 10 0\nconnection: A-B\n"
        )
        assert p.graph is not None
        adj = p.graph.get_adjacency_list()
        assert "B" in adj["A"]
        assert "A" in adj["B"]
