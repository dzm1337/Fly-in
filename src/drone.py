from src.zone import Zone
from src.graph import Graph

class Drone:
    def __init__(self, id: int, current_zone: Zone, status: str):
        self.id = id 
        self.current_zone = current_zone
        self.status = status

        self.route = []
