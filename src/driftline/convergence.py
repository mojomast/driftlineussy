"""Convergent evolution detection for DRIFTLINE."""

from __future__ import annotations

from driftline.species import Species, Traits
from driftline.phylogeny import Phylogeny


# Threshold for considering two species "convergent" —
# Euclidean distance in trait space below this value
CONVERGENCE_THRESHOLD = 3.0


def detect_convergence(phylogeny: Phylogeny) -> list[tuple[int, int, float]]:
    """Detect convergent evolution between unrelated species.

    Returns list of (species_a_id, species_b_id, similarity_score) tuples
    for pairs that are:
    1. Both alive
    2. Not closely related (no common ancestor within 2 generations)
    3. Have trait profiles within CONVERGENCE_THRESHOLD
    """
    living = phylogeny.living_species()
    pairs = []

    for i, sp_a in enumerate(living):
        for sp_b in living[i + 1:]:
            # Skip if closely related
            if phylogeny.are_related(sp_a.id, sp_b.id):
                continue

            # Compute trait distance
            distance = sp_a.traits.distance(sp_b.traits)
            if distance < CONVERGENCE_THRESHOLD:
                similarity = 1.0 - (distance / CONVERGENCE_THRESHOLD)
                pairs.append((sp_a.id, sp_b.id, similarity))

    return pairs


def convergence_bonus(phylogeny: Phylogeny) -> tuple[int, list[str]]:
    """Calculate convergence bonus points and return messages.

    Returns (bonus_points, messages).
    """
    pairs = detect_convergence(phylogeny)
    bonus = 0
    messages = []

    for sp_a_id, sp_b_id, similarity in pairs:
        sp_a = phylogeny.get(sp_a_id)
        sp_b = phylogeny.get(sp_b_id)
        if sp_a is None or sp_b is None:
            continue

        points = max(1, int(5 * similarity))
        bonus += points
        messages.append(
            f"🔄 CONVERGENCE! {sp_a.name} and {sp_b.name} evolved similar traits! +{points} pts"
        )

    return bonus, messages
