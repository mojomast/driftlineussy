"""Population dynamics for DRIFTLINE — simplified Lotka-Volterra."""

from __future__ import annotations

import math
from typing import Optional

from driftline.archipelago import Archipelago, Island
from driftline.species import Species
from driftline.phylogeny import Phylogeny


def carrying_capacity(island: Island) -> int:
    """Compute effective carrying capacity for an island."""
    return island.effective_capacity()


def growth_rate(species: Species, island: Island) -> float:
    """Compute population growth rate based on niche fitness.

    Uses simplified logistic growth: r = base_r * fitness
    where fitness measures how well the species' traits match the niche.
    """
    fitness = island.niche.fitness(species.traits)
    # Base growth rate 0.1-0.3 depending on fitness
    return 0.05 + 0.25 * fitness


def simulate_population(
    phylogeny: Phylogeny,
    archipelago: Archipelago,
    generation: int,
) -> list[str]:
    """Run one generation of population dynamics for all species.

    Returns list of event messages (extinctions, etc.).
    """
    messages = []

    for species in phylogeny.living_species():
        if species.island_id is None:
            continue

        island = archipelago.get(species.island_id)
        if island is None:
            continue

        # Logistic growth
        k = carrying_capacity(island)
        r = growth_rate(species, island)

        # Immigration boost (MacArthur-Wilson)
        imm_rate = island.immigration_rate()
        immigration = int(imm_rate * 5 * species.traits.social / 10.0)

        # Extinction pressure (MacArthur-Wilson)
        ext_rate = island.extinction_rate()

        # Population change: logistic + immigration - extinction pressure
        current = species.population
        if current <= 0:
            continue

        # dN/dt = r * N * (1 - N/K) + immigration - extinction_loss
        dn = r * current * (1 - current / k)
        dn += immigration

        # Extinction loss: small chance each gen, worse for small populations
        extinction_loss = int(ext_rate * current * 0.1)
        # Small populations extra vulnerable
        if current < 20:
            extinction_loss += max(1, int(ext_rate * 5))

        new_pop = current + int(dn) - extinction_loss
        species.population = max(0, new_pop)

        # Competition: if multiple species on same island, they compete
        # (simplified — reduce population proportionally)
        island_species = [
            s for s in phylogeny.living_species()
            if s.island_id == island.id and s.id != species.id
        ]
        if island_species:
            total_pop = species.population + sum(s.population for s in island_species)
            if total_pop > k:
                # Proportional reduction
                ratio = k / total_pop
                species.population = max(1, int(species.population * ratio))
                for other in island_species:
                    other.population = max(1, int(other.population * ratio))

        # Check for extinction
        if species.population <= 0:
            species.population = 0
            species.alive = False
            messages.append(f"  ☠ {species.name} has gone EXTINCT on {island.name}!")

    # Remove extinct species from islands
    for island in archipelago.all_islands():
        island.species_ids = [
            sid for sid in island.species_ids
            if phylogeny.get(sid) and phylogeny.get(sid).alive
        ]

    return messages


def colonization_success_chance(
    species: Species,
    source_island: Island,
    target_island: Island,
) -> float:
    """Calculate probability of successful colonization.

    Based on: dispersal ability (locomotion), distance between islands,
    and niche fitness of target island.
    """
    # Dispersal ability: higher locomotion = better colonization
    dispersal = species.traits.locomotion / 10.0

    # Distance penalty
    dist = math.sqrt(
        (source_island.x - target_island.x) ** 2
        + (source_island.y - target_island.y) ** 2
    )
    distance_factor = 1.0 / (1.0 + dist * 0.5)

    # Niche pre-adaptation
    fitness = target_island.niche.fitness(species.traits)

    # Combined probability
    prob = 0.2 + 0.3 * dispersal + 0.3 * distance_factor + 0.2 * fitness
    return min(0.95, max(0.05, prob))


def attempt_colonization(
    species: Species,
    target_island_id: int,
    phylogeny: Phylogeny,
    archipelago: Archipelago,
    rng,
    generation: int = 0,
) -> tuple[bool, Optional[Species], str]:
    """Attempt to colonize a new island.

    Returns (success, new_species_or_None, message).
    """
    if not species.alive or species.island_id is None:
        return False, None, f"{species.name} cannot colonize (dead or no home island)."

    source_island = archipelago.get(species.island_id)
    target_island = archipelago.get(target_island_id)

    if source_island is None or target_island is None:
        return False, None, "Invalid island."

    # Must be connected
    if not archipelago.are_connected(species.island_id, target_island_id):
        return False, None, f"{source_island.name} is not connected to {target_island.name}."

    # Check if species already on target
    if species.id in target_island.species_ids:
        return False, None, f"{species.name} already inhabits {target_island.name}."

    # Check if any species from same lineage is on target
    for sid in target_island.species_ids:
        existing = phylogeny.get(sid)
        if existing and existing.parent_id == species.id:
            return False, None, f"A child of {species.name} already lives on {target_island.name}."

    # Roll for success
    chance = colonization_success_chance(species, source_island, target_island)
    if rng.random() > chance:
        return False, None, f"Colonization of {target_island.name} by {species.name} FAILED."

    # Success! Branch a new species
    new_species = phylogeny.branch_species(species.id, target_island_id, rng, generation)
    if new_species is None:
        return False, None, "Branching failed."

    # Register on island
    target_island.species_ids.append(new_species.id)

    msg = f"🌊 {new_species.name} branched from {species.name} and colonized {target_island.name}! (pop: {new_species.population})"
    return True, new_species, msg
