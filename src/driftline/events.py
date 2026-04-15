"""Random ecological events for DRIFTLINE."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional

from driftline.archipelago import Archipelago
from driftline.phylogeny import Phylogeny


@dataclass
class Event:
    """An ecological event."""
    name: str
    description: str
    effect: str  # Type of effect: "eruption", "invasive", "climate", "plague", "bloom"
    severity: float  # 0.0-1.0
    target_island_id: Optional[int] = None  # None = affects all

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "effect": self.effect,
            "severity": self.severity,
            "target_island_id": self.target_island_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Event:
        return cls(**d)


# Event templates
EVENT_TEMPLATES = [
    {
        "name": "Volcanic Eruption",
        "description": "Lava flows devastate the island!",
        "effect": "eruption",
        "severity_range": (0.3, 0.7),
    },
    {
        "name": "Invasive Species",
        "description": "A foreign predator arrives!",
        "effect": "invasive",
        "severity_range": (0.2, 0.5),
    },
    {
        "name": "Climate Shift",
        "description": "Temperatures shift dramatically!",
        "effect": "climate",
        "severity_range": (0.1, 0.4),
    },
    {
        "name": "Plague",
        "description": "A disease sweeps through populations!",
        "effect": "plague",
        "severity_range": (0.2, 0.6),
    },
    {
        "name": "Resource Bloom",
        "description": "Food sources flourish!",
        "effect": "bloom",
        "severity_range": (0.1, 0.3),
    },
    {
        "name": "Tsunami",
        "description": "A massive wave strikes the coast!",
        "effect": "eruption",
        "severity_range": (0.3, 0.5),
    },
    {
        "name": "Drought",
        "description": "Water sources dry up!",
        "effect": "climate",
        "severity_range": (0.2, 0.5),
    },
    {
        "name": "New Food Source",
        "description": "A new food source appears!",
        "effect": "bloom",
        "severity_range": (0.1, 0.2),
    },
]


def roll_event(rng: random.Random, generation: int) -> Optional[Event]:
    """Roll for a random event. Probability increases with generation.

    Base chance: 20%, increasing by 2% per generation.
    """
    chance = min(0.6, 0.2 + generation * 0.02)
    if rng.random() > chance:
        return None

    template = rng.choice(EVENT_TEMPLATES)
    severity_low, severity_high = template["severity_range"]
    severity = rng.uniform(severity_low, severity_high)

    return Event(
        name=template["name"],
        description=template["description"],
        effect=template["effect"],
        severity=severity,
    )


def apply_event(
    event: Event,
    phylogeny: Phylogeny,
    archipelago: Archipelago,
    rng: random.Random,
) -> list[str]:
    """Apply an event's effects. Returns list of messages."""
    messages = []
    messages.append(f"⚡ EVENT: {event.name} — {event.description}")

    # Determine affected islands
    if event.target_island_id is not None:
        affected = [archipelago.get(event.target_island_id)]
    else:
        # Affect 1-3 random islands
        all_islands = archipelago.all_islands()
        num_affected = min(len(all_islands), rng.randint(1, 3))
        affected = rng.sample(all_islands, num_affected)

    affected = [i for i in affected if i is not None]

    for island in affected:
        species_on_island = [
            phylogeny.get(sid) for sid in island.species_ids
        ]
        species_on_island = [s for s in species_on_island if s and s.alive]

        if not species_on_island:
            continue

        if event.effect == "eruption":
            # Reduce population by severity percentage
            for sp in species_on_island:
                loss = int(sp.population * event.severity)
                sp.population = max(0, sp.population - loss)
                messages.append(f"  🌋 {sp.name} on {island.name}: -{loss} population")
                if sp.population <= 0:
                    sp.alive = False
                    sp.population = 0
                    messages.append(f"  ☠ {sp.name} went EXTINCT on {island.name}!")

        elif event.effect == "invasive":
            # Defense helps mitigate
            for sp in species_on_island:
                mitigation = sp.traits.defense / 20.0  # 0-0.5
                effective_severity = event.severity * (1.0 - mitigation)
                loss = int(sp.population * effective_severity)
                sp.population = max(0, sp.population - loss)
                messages.append(f"  🐛 {sp.name} on {island.name}: -{loss} population")
                if sp.population <= 0:
                    sp.alive = False
                    sp.population = 0
                    messages.append(f"  ☠ {sp.name} went EXTINCT on {island.name}!")

        elif event.effect == "climate":
            # Shift niche values
            shift = event.severity * rng.choice([-1, 1]) * 2
            if rng.random() < 0.5:
                island.niche.temperature = max(0, min(10, island.niche.temperature + shift))
            else:
                island.niche.humidity = max(0, min(10, island.niche.humidity + shift))
            messages.append(f"  🌡 {island.name} climate shifted!")

        elif event.effect == "plague":
            # Social species hit harder (more contact)
            for sp in species_on_island:
                social_factor = sp.traits.social / 20.0  # 0-0.5
                effective_severity = event.severity * (0.5 + social_factor)
                loss = int(sp.population * effective_severity)
                sp.population = max(0, sp.population - loss)
                messages.append(f"  🦠 {sp.name} on {island.name}: -{loss} population")
                if sp.population <= 0:
                    sp.alive = False
                    sp.population = 0
                    messages.append(f"  ☠ {sp.name} went EXTINCT on {island.name}!")

        elif event.effect == "bloom":
            # Positive event — increase population
            for sp in species_on_island:
                gain = int(sp.population * event.severity)
                k = island.effective_capacity()
                sp.population = min(k, sp.population + gain)
                messages.append(f"  🌸 {sp.name} on {island.name}: +{gain} population")

    # Clean up extinct species from islands
    for island in archipelago.all_islands():
        island.species_ids = [
            sid for sid in island.species_ids
            if phylogeny.get(sid) and phylogeny.get(sid).alive
        ]

    return messages


def mass_extinction_check(rng: random.Random, generation: int) -> bool:
    """Check if a mass extinction event occurs.

    Probability increases with generation:
    - Gen 1-15: 0%
    - Gen 16-25: 2% per gen
    - Gen 26-35: 5% per gen
    - Gen 36+: 10% per gen
    """
    if generation < 16:
        return False
    elif generation < 26:
        return rng.random() < 0.02
    elif generation < 36:
        return rng.random() < 0.05
    else:
        return rng.random() < 0.10
