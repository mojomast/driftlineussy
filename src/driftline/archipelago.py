"""Archipelago generation and biogeography for DRIFTLINE."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Optional

# Island name pools
_ISLAND_NAMES = [
    "Ash Isle", "Moss Key", "Fern Atoll", "Tide Bar", "Cinder Rock",
    "Storm Isle", "Coral Cay", "Iron Isle", "Dusk Atoll", "Ember Key",
    "Frost Isle", "Shade Cay", "Gale Rock", "Drift Isle", "Stone Key",
    "Silver Atoll", "Crimson Isle", "Pale Cay", "Dawn Rock", "Gold Isle",
]

# Niche profile names for display
_NICHE_LABELS = {
    "temperature": "Temp",
    "humidity": "Humid",
    "food": "Food",
    "predation": "Pred",
}


@dataclass
class Niche:
    """Environmental pressures on an island — each 0-10 scale."""
    temperature: float = 5.0   # 0=frigid, 10=volcanic
    humidity: float = 5.0      # 0=arid, 10=monsoon
    food: float = 5.0          # 0=barren, 10=abundant
    predation: float = 5.0     # 0=safe, 10=deadly

    def get(self, name: str) -> float:
        return getattr(self, name)

    def as_tuple(self) -> tuple[float, ...]:
        return (self.temperature, self.humidity, self.food, self.predation)

    def fitness(self, traits) -> float:
        """How well a species' traits match this niche. Returns 0.0-1.0.

        Matching logic:
        - locomotion ↔ predation (need speed to escape)
        - diet ↔ food (need to exploit available food)
        - defense ↔ predation (armor vs predators)
        - sensory ↔ humidity (senses matter in fog/dense growth)
        - metabolism ↔ temperature (adapt to climate)
        - social ↔ food (cooperation helps when food is scarce)
        """
        from driftline.species import TRAIT_NAMES

        trait_vals = {t: traits.get(t) for t in TRAIT_NAMES}

        # Compute match score for each niche axis
        # predation match: locomotion + defense should track predation
        pred_match = 1.0 - abs(trait_vals["locomotion"] + trait_vals["defense"] - 2 * self.predation) / 20.0
        # food match: diet + social should track food availability
        food_match = 1.0 - abs(trait_vals["diet"] + trait_vals["social"] - 2 * self.food) / 20.0
        # temperature match: metabolism should track temperature
        temp_match = 1.0 - abs(trait_vals["metabolism"] - self.temperature) / 10.0
        # humidity match: sensory should track humidity
        humid_match = 1.0 - abs(trait_vals["sensory"] - self.humidity) / 10.0

        return max(0.0, (pred_match + food_match + temp_match + humid_match) / 4.0)

    def to_dict(self) -> dict:
        return {
            "temperature": self.temperature,
            "humidity": self.humidity,
            "food": self.food,
            "predation": self.predation,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Niche:
        return cls(**{k: d.get(k, 5.0) for k in ("temperature", "humidity", "food", "predation")})


@dataclass
class Island:
    """A single island in the archipelago."""
    id: int
    name: str
    area: float = 5.0           # 1-10, affects carrying capacity & extinction
    distance: float = 5.0       # 1-10, distance from mainland, affects immigration
    niche: Niche = field(default_factory=Niche)
    x: float = 0.0             # Map position for display
    y: float = 0.0
    carrying_capacity: int = 100
    connections: list[int] = field(default_factory=list)  # IDs of connected islands
    species_ids: list[int] = field(default_factory=list)  # Species present

    def immigration_rate(self) -> float:
        """MacArthur-Wilson immigration rate ∝ 1/distance."""
        return 1.0 / (1.0 + self.distance)

    def extinction_rate(self) -> float:
        """MacArthur-Wilson extinction rate ∝ 1/area."""
        return 1.0 / (1.0 + self.area)

    def effective_capacity(self) -> int:
        """Carrying capacity influenced by area."""
        return max(10, int(self.area * 20))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "area": self.area,
            "distance": self.distance,
            "niche": self.niche.to_dict(),
            "x": self.x,
            "y": self.y,
            "carrying_capacity": self.carrying_capacity,
            "connections": list(self.connections),
            "species_ids": list(self.species_ids),
        }

    @classmethod
    def from_dict(cls, d: dict) -> Island:
        return cls(
            id=d["id"],
            name=d["name"],
            area=d.get("area", 5.0),
            distance=d.get("distance", 5.0),
            niche=Niche.from_dict(d.get("niche", {})),
            x=d.get("x", 0.0),
            y=d.get("y", 0.0),
            carrying_capacity=d.get("carrying_capacity", 100),
            connections=d.get("connections", []),
            species_ids=d.get("species_ids", []),
        )


class Archipelago:
    """The full archipelago of islands."""

    def __init__(self, islands: Optional[list[Island]] = None):
        self.islands: dict[int, Island] = {}
        if islands:
            for island in islands:
                self.islands[island.id] = island

    def add_island(self, island: Island) -> None:
        self.islands[island.id] = island

    def get(self, island_id: int) -> Optional[Island]:
        return self.islands.get(island_id)

    def all_islands(self) -> list[Island]:
        return sorted(self.islands.values(), key=lambda i: i.id)

    def are_connected(self, id_a: int, id_b: int) -> bool:
        a = self.islands.get(id_a)
        if a is None:
            return False
        return id_b in a.connections

    def connection_distance(self, id_a: int, id_b: int) -> float:
        """Approximate distance between two connected islands."""
        a = self.islands.get(id_a)
        b = self.islands.get(id_b)
        if a is None or b is None:
            return float("inf")
        return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)

    def to_dict(self) -> dict:
        return {
            "islands": {str(k): v.to_dict() for k, v in self.islands.items()}
        }

    @classmethod
    def from_dict(cls, d: dict) -> Archipelago:
        islands = []
        for v in d.get("islands", {}).values():
            islands.append(Island.from_dict(v))
        return cls(islands)


def generate_archipelago(
    num_islands: int = 6,
    seed: Optional[int] = None,
) -> Archipelago:
    """Generate a random archipelago with 5-8 islands.

    Creates islands with unique niches, positions them on a map,
    and connects them into a graph.
    """
    rng = random.Random(seed)
    num_islands = max(5, min(8, num_islands))

    arch = Archipelago()

    # Generate island positions in a roughly circular/spread layout
    positions = []
    for i in range(num_islands):
        angle = 2 * math.pi * i / num_islands + rng.uniform(-0.3, 0.3)
        radius = 3.0 + rng.uniform(-1.0, 1.0)
        x = radius * math.cos(angle) + rng.uniform(-0.5, 0.5)
        y = radius * math.sin(angle) + rng.uniform(-0.5, 0.5)
        positions.append((x, y))

    # Generate islands
    used_names = set()
    for i in range(num_islands):
        # Pick unique name
        name_idx = (seed if seed else 0) + i
        name = _ISLAND_NAMES[name_idx % len(_ISLAND_NAMES)]
        while name in used_names:
            name_idx += 1
            name = _ISLAND_NAMES[name_idx % len(_ISLAND_NAMES)]
        used_names.add(name)

        area = rng.uniform(2.0, 10.0)
        distance = rng.uniform(1.0, 10.0)
        niche = Niche(
            temperature=rng.uniform(1.0, 10.0),
            humidity=rng.uniform(1.0, 10.0),
            food=rng.uniform(1.0, 10.0),
            predation=rng.uniform(1.0, 10.0),
        )
        island = Island(
            id=i,
            name=name,
            area=area,
            distance=distance,
            niche=niche,
            x=positions[i][0],
            y=positions[i][1],
            carrying_capacity=max(10, int(area * 20)),
        )
        arch.add_island(island)

    # Connect islands — minimum spanning tree first, then some extra edges
    # Simple approach: connect each island to its 1-2 nearest neighbors
    all_ids = list(range(num_islands))
    for i in range(num_islands):
        # Sort other islands by distance
        dists = []
        for j in range(num_islands):
            if i == j:
                continue
            d = math.sqrt(
                (positions[i][0] - positions[j][0]) ** 2
                + (positions[i][1] - positions[j][1]) ** 2
            )
            dists.append((d, j))
        dists.sort()

        # Connect to 1-2 nearest
        num_conn = 1 if rng.random() < 0.4 else 2
        for k in range(min(num_conn, len(dists))):
            neighbor_id = dists[k][1]
            if neighbor_id not in arch.islands[i].connections:
                arch.islands[i].connections.append(neighbor_id)
            if i not in arch.islands[neighbor_id].connections:
                arch.islands[neighbor_id].connections.append(i)

    # Ensure the graph is connected (BFS and connect components)
    visited = set()
    queue = [0]
    visited.add(0)
    while queue:
        current = queue.pop(0)
        for neighbor in arch.islands[current].connections:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    # Connect any unvisited islands to the nearest visited one
    unvisited = set(range(num_islands)) - visited
    while unvisited:
        best_d = float("inf")
        best_pair = None
        for u in unvisited:
            for v in visited:
                d = math.sqrt(
                    (positions[u][0] - positions[v][0]) ** 2
                    + (positions[u][1] - positions[v][1]) ** 2
                )
                if d < best_d:
                    best_d = d
                    best_pair = (u, v)
        if best_pair:
            u, v = best_pair
            if v not in arch.islands[u].connections:
                arch.islands[u].connections.append(v)
            if u not in arch.islands[v].connections:
                arch.islands[v].connections.append(u)
            visited.add(u)
            unvisited.discard(u)
            # BFS from new node
            queue = [u]
            while queue:
                current = queue.pop(0)
                for neighbor in arch.islands[current].connections:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        unvisited.discard(neighbor)
                        queue.append(neighbor)

    return arch
