from src.core.graph import Graph
from src.core.zone import Zone


class Simulation:
    """Run the drone movement turn by turn."""

    def __init__(self, graph: Graph, paths: list[list[str]]) -> None:
        self.graph = graph
        self.paths = paths
        self.nb_drones = graph.nb_drones
        self.turns: list[dict[int, str]] = []

        if self.graph.start_zone is None or self.graph.end_zone is None:
            raise ValueError("Graph must contain start and end zones.")

    def _remaining_cost(
        self,
        drone_id: int,
        path_indices: dict[int, int],
    ) -> int:
        zones = self.graph.get_zones()
        path = self.paths[drone_id]
        current_index = path_indices[drone_id]

        return sum(
            int(zones[name].get_cost()) for name in path[current_index + 1:]
        )

    def run(self) -> list[dict[int, str]]:
        drone_count = self.nb_drones
        start_name = self.graph.start_zone.name  # type: ignore[union-attr]
        end_name = self.graph.end_zone.name  # type: ignore[union-attr]
        zones = self.graph.get_zones()

        path_indices: dict[int, int] = {
            drone_id: 0 for drone_id in range(drone_count)
        }
        drone_positions: dict[int, str] = {
            drone_id: start_name for drone_id in range(drone_count)
        }

        # drone_id -> (source_zone, destination_zone, turns_remaining)
        in_transit: dict[int, tuple[str, str, int]] = {}
        delivered: set[int] = set()

        self.turns = [dict(drone_positions)]

        for _ in range(100):
            if len(delivered) == drone_count:
                break

            arriving: dict[int, str] = {}
            new_transit: dict[int, tuple[str, str, int]] = {}

            for drone_id, (
                source,
                destination,
                turns_left,
            ) in in_transit.items():
                if turns_left <= 1:
                    arriving[drone_id] = destination
                else:
                    new_transit[drone_id] = (
                        source,
                        destination,
                        turns_left - 1,
                    )

            in_transit = new_transit

            for drone_id, destination in arriving.items():
                drone_positions[drone_id] = destination
                path_indices[drone_id] += 1
                if destination == end_name:
                    delivered.add(drone_id)

            zone_occupancy: dict[str, int] = {}
            for drone_id in range(drone_count):
                if drone_id in delivered:
                    continue
                if drone_id in in_transit:
                    continue

                zone_name = drone_positions[drone_id]
                zone_occupancy[zone_name] = (
                    zone_occupancy.get(zone_name, 0) + 1
                )

            can_move = [
                drone_id
                for drone_id in range(drone_count)
                if drone_id not in delivered
                and drone_id not in in_transit
                and drone_id not in arriving
                and path_indices[drone_id] < len(self.paths[drone_id]) - 1
            ]

            can_move.sort(
                key=lambda drone_id: (
                    -path_indices[drone_id],
                    -self._remaining_cost(drone_id, path_indices),
                    -len(self.paths[drone_id]),
                    drone_id,
                )
            )

            connection_usage: dict[tuple[str, str], int] = {}
            moved_this_turn: set[int] = set()

            unique_active: list[int] = []
            seen_drones: set[int] = set()
            for drone_id in can_move:
                if drone_id not in seen_drones:
                    seen_drones.add(drone_id)
                    unique_active.append(drone_id)

            for _ in range(5):
                moved_this_pass = False
                not_moved: list[int] = []

                for drone_id in unique_active:
                    if drone_id in moved_this_turn:
                        continue
                    if self._try_move(
                        drone_id,
                        drone_positions,
                        path_indices,
                        zones,
                        zone_occupancy,
                        connection_usage,
                        in_transit,
                        delivered,
                        moved_this_turn,
                        drone_count,
                        start_name,
                        end_name,
                    ):
                        moved_this_pass = True
                    else:
                        if drone_id not in moved_this_turn:
                            not_moved.append(drone_id)

                unique_active = not_moved

                if not moved_this_pass or not not_moved:
                    break

            snapshot: dict[int, str] = {}
            for drone_id in range(drone_count):
                if drone_id in in_transit:
                    source, destination, _ = in_transit[drone_id]
                    snapshot[drone_id] = f"{destination}"
                else:
                    snapshot[drone_id] = drone_positions[drone_id]

            self.turns.append(snapshot)

        return self.turns

    def _try_move(
        self,
        drone_id: int,
        drone_positions: dict[int, str],
        path_indices: dict[int, int],
        zones: dict[str, Zone],
        zone_occupancy: dict[str, int],
        connection_usage: dict[tuple[str, str], int],
        in_transit: dict[int, tuple[str, str, int]],
        delivered: set[int],
        moved_this_turn: set[int],
        drone_count: int,
        start_name: str,
        end_name: str,
    ) -> bool:
        if drone_id in delivered or drone_id in in_transit:
            return False

        if drone_id in moved_this_turn:
            return False

        current = drone_positions[drone_id]
        path = self.paths[drone_id]
        idx = path_indices[drone_id]

        if idx >= len(path) - 1:
            return False

        candidate = path[idx + 1]
        cand_zone = zones.get(candidate)
        current_zone = zones.get(current)

        if (
            cand_zone is None
            or current_zone is None
            or cand_zone.zone_type == "blocked"
        ):
            return False

        if candidate in (start_name, end_name):
            max_cap = drone_count + 1
        else:
            max_cap = cand_zone.max_drones

        edge_key = (min(current, candidate), max(current, candidate))
        link_cap = max(
            self.graph.connections.get((current, candidate), 1),
            self.graph.connections.get((candidate, current), 1),
        )

        occ = zone_occupancy.get(candidate, 0)

        swap_drone = None

        # CASE 1: destination is full, try a swap
        if occ >= max_cap:
            for other_id, other_pos in drone_positions.items():
                if (
                    other_id == drone_id
                    or other_pos != candidate
                    or other_id in delivered
                    or other_id in in_transit
                    or other_id in moved_this_turn
                ):
                    continue

                other_idx = path_indices.get(other_id, 0)
                other_path = self.paths[other_id]

                if (
                    other_idx >= len(other_path) - 1
                    or other_path[other_idx + 1] != current
                ):
                    continue

                # no swap involving restricted movement
                if (
                    cand_zone.zone_type == "restricted"
                    or current_zone.zone_type == "restricted"
                ):
                    continue

                # swap uses the same edge for 2 movements
                if connection_usage.get(edge_key, 0) + 2 > link_cap:
                    continue

                swap_drone = other_id
                break

            # if there is a valid swap, execute and return
            if swap_drone is not None:
                other_idx = path_indices[swap_drone]
                connection_usage[edge_key] = (
                    connection_usage.get(edge_key, 0) + 2
                )

                drone_positions[drone_id] = candidate
                drone_positions[swap_drone] = current

                path_indices[drone_id] = idx + 1
                path_indices[swap_drone] = other_idx + 1

                moved_this_turn.add(drone_id)
                moved_this_turn.add(swap_drone)

                if candidate == end_name:
                    delivered.add(drone_id)
                if current == end_name:
                    delivered.add(swap_drone)

                return True

            # no valid swap and zone is full
            return False

        # CASE 2: destination has room (Normal Move)

        # verify the capacity of the connection
        if connection_usage.get(edge_key, 0) + 1 > link_cap:
            return False

        if cand_zone.zone_type == "restricted":
            incoming = sum(
                1
                for _, dest, turns_left in in_transit.values()
                if dest == candidate and turns_left == 1
            )

            future_occupancy = zone_occupancy.get(candidate, 0) + incoming

            if future_occupancy >= max_cap:
                return False

            # apply restricted movement
            connection_usage[edge_key] = connection_usage.get(edge_key, 0) + 1
            zone_occupancy[current] = max(
                0, zone_occupancy.get(current, 0) - 1
            )

            in_transit[drone_id] = (current, candidate, 1)
            moved_this_turn.add(drone_id)
            return True

        # apply normal movement
        connection_usage[edge_key] = connection_usage.get(edge_key, 0) + 1
        zone_occupancy[current] = max(0, zone_occupancy.get(current, 0) - 1)

        drone_positions[drone_id] = candidate
        path_indices[drone_id] = idx + 1
        zone_occupancy[candidate] = zone_occupancy.get(candidate, 0) + 1
        moved_this_turn.add(drone_id)

        if candidate == end_name:
            delivered.add(drone_id)

        return True

    def print_output(self) -> None:
        """Print the path each drone took during the simulation."""
        drone_path: dict[int, list[str]] = {}
        delivered: set[int] = set()
        end_name = self.graph.end_zone.name  # type: ignore[union-attr]

        print()
        for turn_index in range(1, len(self.turns)):
            previous = self.turns[turn_index - 1]
            current = self.turns[turn_index]
            for drone_id in range(self.nb_drones):
                if drone_id in delivered:
                    continue

                prev_pos = previous.get(drone_id, "")
                curr_pos = current.get(drone_id, "")

                if drone_id not in drone_path:
                    drone_path[drone_id] = []

                if prev_pos != curr_pos:
                    drone_path[drone_id].append(curr_pos)

                if curr_pos == end_name:
                    delivered.add(drone_id)

        for d_id, path in drone_path.items():
            print(f"D{d_id + 1} : {' -> '.join(path)}")

        print()
        print(f"Turns: {len(self.turns) - 1}")
        print(f"Delivered: {len(delivered)} / {self.nb_drones}")

    def get_stats(self) -> dict[str, int]:
        """Return simulation statistics."""
        if self.graph.end_zone is None:
            return {
                "total_turns": 0,
                "delivered": 0,
                "nb_drones": self.nb_drones,
            }

        end_name = self.graph.end_zone.name
        delivered = 0

        if self.turns:
            last_turn = self.turns[-1]
            for drone_id in range(self.nb_drones):
                if last_turn.get(drone_id) == end_name:
                    delivered += 1

        return {
            "total_turns": len(self.turns) - 1,
            "delivered": delivered,
            "nb_drones": self.nb_drones,
        }
