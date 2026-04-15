"""Core game loop for DRIFTLINE."""

from __future__ import annotations

import random
from typing import Optional

from driftline.archipelago import Archipelago, generate_archipelago
from driftline.phylogeny import Phylogeny
from driftline.population import simulate_population, attempt_colonization
from driftline.events import roll_event, apply_event, mass_extinction_check
from driftline.scoring import calculate_score
from driftline.species import TRAIT_NAMES, TRAIT_DISPLAY, Species


class Game:
    """Core game state and logic."""

    def __init__(self, seed: Optional[int] = None):
        self.rng = random.Random(seed)
        self.seed = seed if seed is not None else self.rng.randint(0, 999999)
        self.rng = random.Random(self.seed)  # Re-seed with consistent value
        self.generation = 0
        self.archipelago = Archipelago()
        self.phylogeny = Phylogeny()
        self.score = 0
        self.game_over = False
        self.messages: list[str] = []
        self.selected_species_id: Optional[int] = None

    def new_game(self, num_islands: int = 6) -> None:
        """Start a new game."""
        self.archipelago = generate_archipelago(num_islands, self.seed)

        # Place founder on the first island
        first_island = self.archipelago.get(0)
        if first_island is None:
            return

        founder = self.phylogeny.create_founder(0, self.rng)
        first_island.species_ids.append(founder.id)
        self.selected_species_id = founder.id

        self.messages.append(f"🧬 {founder.name} arrives on {first_island.name}!")
        self.messages.append(f"   Traits: " + " ".join(
            f"{TRAIT_DISPLAY[t]}:{founder.traits.get(t):.1f}" for t in TRAIT_NAMES
        ))
        self.messages.append("Allocate mutation points and colonize new islands!")

    def next_generation(self) -> list[str]:
        """Advance one generation."""
        self.generation += 1
        messages = [f"═══ Generation {self.generation} ═══"]

        # 1. Earn mutation points
        self.phylogeny.earn_mp(self.generation)
        mp_msg = "MP earned: "
        for sp in self.phylogeny.living_species():
            mp_msg += f"{sp.name}={sp.mutation_points:.0f} "
        messages.append(mp_msg)

        # 2. Population dynamics
        pop_messages = simulate_population(self.phylogeny, self.archipelago, self.generation)
        messages.extend(pop_messages)

        # 3. Random events
        event = roll_event(self.rng, self.generation)
        if event:
            # Target a random island
            islands = self.archipelago.all_islands()
            if islands:
                event.target_island_id = self.rng.choice(islands).id
            event_messages = apply_event(event, self.phylogeny, self.archipelago, self.rng)
            messages.extend(event_messages)

        # 4. Check for mass extinction
        if mass_extinction_check(self.rng, self.generation):
            self.game_over = True
            self.score, _ = calculate_score(self.phylogeny, self.archipelago)
            messages.append(f"☄️  MASS EXTINCTION EVENT! Final Score: {self.score}")

        # 5. Update score
        self.score, _ = calculate_score(self.phylogeny, self.archipelago)

        # 6. Check if all species are dead
        if not self.phylogeny.living_species():
            self.game_over = True
            self.score, _ = calculate_score(self.phylogeny, self.archipelago)
            messages.append("💀 All species extinct! Final Score: {self.score}")

        # 7. Ensure selected species is still alive
        if self.selected_species_id is not None:
            sp = self.phylogeny.get(self.selected_species_id)
            if sp is None or not sp.alive:
                living = self.phylogeny.living_species()
                self.selected_species_id = living[0].id if living else None

        self.messages.extend(messages)
        return messages

    def allocate_mutation_points(
        self, species_id: int, trait_name: str, amount: float = 1.0
    ) -> tuple[bool, str]:
        """Allocate mutation points to a species' trait."""
        species = self.phylogeny.get(species_id)
        if species is None or not species.alive:
            return False, "Species not found or extinct."

        used = self.phylogeny.allocate_mp(species_id, trait_name, amount)
        if used <= 0:
            return False, f"No MP allocated (insufficient MP or trait at max)."

        trait_gain = used * 0.5
        return True, f"{species.name}: {TRAIT_DISPLAY[trait_name]} +{trait_gain:.1f} (used {used:.0f} MP)"

    def colonize(self, species_id: int, target_island_id: int) -> tuple[bool, str]:
        """Attempt colonization."""
        species = self.phylogeny.get(species_id)
        if species is None:
            return False, "Species not found."

        success, new_sp, msg = attempt_colonization(
            species, target_island_id, self.phylogeny, self.archipelago, self.rng, self.generation
        )
        self.messages.append(msg)
        return success, msg

    def get_status(self) -> str:
        """Get a text status summary."""
        lines = []
        lines.append(f"Generation: {self.generation}  Score: {self.score}")
        living = self.phylogeny.living_species()
        lines.append(f"Living species: {len(living)}")

        for sp in living:
            island = self.archipelago.get(sp.island_id) if sp.island_id is not None else None
            island_name = island.name if island else "???"
            lines.append(
                f"  {sp.name} on {island_name} — pop:{sp.population} MP:{sp.mutation_points:.0f}"
            )

        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "seed": self.seed,
            "generation": self.generation,
            "score": self.score,
            "game_over": self.game_over,
            "phylogeny": self.phylogeny.to_dict(),
            "archipelago": self.archipelago.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: dict) -> Game:
        game = cls(seed=d.get("seed", 0))
        game.generation = d.get("generation", 0)
        game.score = d.get("score", 0)
        game.game_over = d.get("game_over", False)
        game.phylogeny = Phylogeny.from_dict(d.get("phylogeny", {}))
        game.archipelago = Archipelago.from_dict(d.get("archipelago", {}))
        # Set selected species to first living
        living = game.phylogeny.living_species()
        game.selected_species_id = living[0].id if living else None
        return game
