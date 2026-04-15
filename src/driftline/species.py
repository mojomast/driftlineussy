"""Species and trait system for DRIFTLINE."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Optional

# The six trait categories — each on a 0-10 scale
TRAIT_NAMES = (
    "locomotion",
    "diet",
    "defense",
    "sensory",
    "metabolism",
    "social",
)

# Display names for traits
TRAIT_DISPLAY = {
    "locomotion": "Locomotion",
    "diet": "Diet",
    "defense": "Defense",
    "sensory": "Sensory",
    "metabolism": "Metabolism",
    "social": "Social",
}

# Short codes for display
TRAIT_SHORT = {
    "locomotion": "Loc",
    "diet": "Diet",
    "defense": "Def",
    "sensory": "Sen",
    "metabolism": "Met",
    "social": "Soc",
}

# Species name generators — prefix + suffix
_PREFIXES = [
    "Lumi", "Swift", "Thorn", "Deep", "Spike", "Fern", "Ash", "Moss",
    "Cinder", "Tide", "Storm", "Iron", "Gold", "Silver", "Crimson",
    "Pale", "Dusk", "Dawn", "Frost", "Ember", "Shade", "Gale", "Stone",
    "Drift", "Coral", "Shell", "Fang", "Claw", "Wing", "Fin",
]

_SUFFIXES = [
    "nara", "claw", "shell", "fin", "back", "wing", "fang", "paw",
    "beak", "eye", "hide", "tail", "crest", "bane", "born", "stalk",
    "lurk", "snap", "stride", "swim", "root", "bloom", "spine", "maw",
]


def _make_species_name(index: int, rng) -> str:
    """Generate a species name deterministically from an index."""
    prefix = _PREFIXES[index % len(_PREFIXES)]
    suffix = _SUFFIXES[(index * 7 + 3) % len(_SUFFIXES)]
    return prefix + suffix


@dataclass
class Traits:
    """Six-dimensional trait profile for a species."""

    locomotion: float = 0.0
    diet: float = 0.0
    defense: float = 0.0
    sensory: float = 0.0
    metabolism: float = 0.0
    social: float = 0.0

    def get(self, name: str) -> float:
        return getattr(self, name)

    def set(self, name: str, value: float) -> None:
        setattr(self, name, max(0.0, min(10.0, value)))

    def add(self, name: str, delta: float) -> float:
        """Add delta to a trait, clamping to [0, 10]. Returns new value."""
        new_val = max(0.0, min(10.0, self.get(name) + delta))
        self.set(name, new_val)
        return new_val

    def as_tuple(self) -> tuple[float, ...]:
        return tuple(self.get(t) for t in TRAIT_NAMES)

    def distance(self, other: Traits) -> float:
        """Euclidean distance between two trait profiles."""
        return sum((a - b) ** 2 for a, b in zip(self.as_tuple(), other.as_tuple())) ** 0.5

    def copy(self) -> Traits:
        return copy.deepcopy(self)

    def to_dict(self) -> dict:
        return {t: self.get(t) for t in TRAIT_NAMES}

    @classmethod
    def from_dict(cls, d: dict) -> Traits:
        return cls(**{t: d.get(t, 0.0) for t in TRAIT_NAMES})


@dataclass
class Species:
    """A species (or subspecies) in the phylogenetic tree."""

    id: int
    name: str
    traits: Traits = field(default_factory=Traits)
    parent_id: Optional[int] = None  # None for the founder
    island_id: Optional[int] = None  # Which island this species lives on
    population: int = 50
    mutation_points: float = 0.0
    generation_born: int = 0
    alive: bool = True
    total_mp_earned: float = 0.0  # Lifetime MP earned

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "traits": self.traits.to_dict(),
            "parent_id": self.parent_id,
            "island_id": self.island_id,
            "population": self.population,
            "mutation_points": self.mutation_points,
            "generation_born": self.generation_born,
            "alive": self.alive,
            "total_mp_earned": self.total_mp_earned,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Species:
        sp = cls(
            id=d["id"],
            name=d["name"],
            traits=Traits.from_dict(d["traits"]),
            parent_id=d.get("parent_id"),
            island_id=d.get("island_id"),
            population=d.get("population", 50),
            mutation_points=d.get("mutation_points", 0.0),
            generation_born=d.get("generation_born", 0),
            alive=d.get("alive", True),
            total_mp_earned=d.get("total_mp_earned", 0.0),
        )
        return sp
