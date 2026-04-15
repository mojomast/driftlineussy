"""Score calculation for DRIFTLINE."""

from __future__ import annotations

from driftline.archipelago import Archipelago
from driftline.phylogeny import Phylogeny
from driftline.convergence import convergence_bonus


def calculate_score(phylogeny: Phylogeny, archipelago: Archipelago) -> tuple[int, dict]:
    """Calculate the current biodiversity score.

    Scoring rules:
    +1 per living species
    +1 per species at carrying capacity (population >= 80% of K)
    +2 per island with 3+ species
    +5 per convergent evolution event

    Returns (total_score, breakdown_dict).
    """
    living = phylogeny.living_species()
    breakdown = {}

    # +1 per living species
    species_points = len(living)
    breakdown["living_species"] = species_points

    # +1 per species at capacity
    capacity_points = 0
    for sp in living:
        if sp.island_id is not None:
            island = archipelago.get(sp.island_id)
            if island:
                k = island.effective_capacity()
                if sp.population >= k * 0.8:
                    capacity_points += 1
    breakdown["at_capacity"] = capacity_points

    # +2 per island with 3+ species
    diversity_points = 0
    for island in archipelago.all_islands():
        count = len([
            sid for sid in island.species_ids
            if phylogeny.get(sid) and phylogeny.get(sid).alive
        ])
        if count >= 3:
            diversity_points += 2
    breakdown["island_diversity"] = diversity_points

    # +5 per convergent evolution event
    conv_points, _ = convergence_bonus(phylogeny)
    breakdown["convergence"] = conv_points

    total = species_points + capacity_points + diversity_points + conv_points
    breakdown["total"] = total

    return total, breakdown
