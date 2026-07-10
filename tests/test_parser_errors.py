import os

import pytest

from src.parser import Parser
from tests.conftest import make_map


def assert_parse_error(content: str, expected_fragment: str = "") -> None:
    """Assert that parsing raises ValueError or KeyError."""
    path = make_map(content)
    parser = Parser(path)
    with pytest.raises((ValueError, KeyError)) as exc_info:
        parser.assure_params()
    os.unlink(path)
    if expected_fragment:
        assert expected_fragment.lower() in str(exc_info.value).lower()


class TestParserErrors:
    """Parser correctly rejects invalid input with clear error messages."""

    def test_empty_file(self):
        assert_parse_error("", "empty")

    def test_missing_nb_drones(self):
        assert_parse_error(
            "start_hub: S 0 0\nend_hub: E 10 0\nconnection: S-E\n"
        )

    def test_nb_drones_not_integer(self):
        assert_parse_error(
            "nb_drones: abc\nstart_hub: S 0 0\nend_hub: E 10 0\nconnection: S-E\n",
            "nb_drones",
        )

    def test_nb_drones_zero(self):
        assert_parse_error(
            "nb_drones: 0\nstart_hub: S 0 0\nend_hub: E 10 0\nconnection: S-E\n",
            "nb_drones",
        )

    def test_nb_drones_negative(self):
        assert_parse_error(
            "nb_drones: -1\nstart_hub: S 0 0\nend_hub: E 10 0\nconnection: S-E\n",
            "nb_drones",
        )

    def test_missing_start_hub(self):
        assert_parse_error(
            "nb_drones: 1\nend_hub: E 10 0\nhub: S 0 0\nconnection: S-E\n",
            "start",
        )

    def test_missing_end_hub(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: E 10 0\nconnection: S-E\n",
            "end",
        )

    def test_two_start_hubs(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S1 0 0\nstart_hub: S2 1 0\nend_hub: E 10 0\n"
            "connection: S1-E\nconnection: S2-E\n"
        )

    def test_two_end_hubs(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E1 10 0\nend_hub: E2 11 0\n"
            "connection: S-E1\nconnection: S-E2\n"
        )

    def test_invalid_zone_type(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0 [zone=flying]\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n",
            "zone",
        )

    def test_duplicate_zone_name(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0\nhub: M 6 0\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n",
            "duplicate",
        )

    def test_duplicate_connection(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: A 0 0\nend_hub: B 10 0\n"
            "connection: A-B\nconnection: A-B\n",
            "connection",
        )

    def test_duplicate_connection_reversed(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: A 0 0\nend_hub: B 10 0\n"
            "connection: A-B\nconnection: B-A\n",
            "connection",
        )

    def test_connection_undefined_zone(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: A 0 0\nend_hub: B 10 0\n"
            "connection: A-GHOST\n",
            "undefined",
        )

    def test_connection_no_dash(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: A 0 0\nend_hub: B 10 0\nconnection: AB\n",
            "-",
        )

    def test_invalid_max_drones_zero(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0 [max_drones=0]\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n",
            "max_drones",
        )

    def test_invalid_max_link_capacity_zero(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 10 0\n"
            "connection: S-E [max_link_capacity=0]\n",
            "max_link_capacity",
        )

    def test_invalid_metadata_key(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: M 5 0 [unknown=value]\n"
            "end_hub: E 10 0\nconnection: S-M\nconnection: M-E\n"
        )

    def test_zone_name_with_dash(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: bad-name 5 0\n"
            "end_hub: E 10 0\nconnection: S-E\n",
            "invalid",
        )

    def test_zone_name_with_space(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nhub: bad name 5 0\n"
            "end_hub: E 10 0\nconnection: S-E\n"
        )

    def test_missing_colon(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nend_hub E 10 0\nconnection: S-E\n",
            ":",
        )

    def test_unknown_parameter(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nunknown_param: X 5 0\n"
            "end_hub: E 10 0\nconnection: S-E\n"
        )

    def test_start_end_same_coords(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0\nend_hub: E 0 0\nconnection: S-E\n",
            "coordinates",
        )

    def test_color_non_alpha(self):
        assert_parse_error(
            "nb_drones: 1\nstart_hub: S 0 0 [color=red123]\nend_hub: E 10 0\nconnection: S-E\n",
            "color",
        )
