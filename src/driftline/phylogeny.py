"""Phylogenetic tree management for DRIFTLINE."""

from __future__ import annotations

from typing import Optional

from driftline.species import Species, Traits, _make_species_name


class Phylogeny:
    """Manages the phylogenetic tree of species."""

    def __init__(self):
        self.species: dict[int, Species] = {}
        self._next_id: int = 0

    def add_species(self, species: Species) -> None:
        self.species[species.id] = species
        if species.id >= self._next_id:
            self._next_id = species.id + 1

    def get(self, species_id: int) -> Optional[Species]:
        return self.species.get(species_id)

    def all_species(self) -> list[Species]:
        return sorted(self.species.values(), key=lambda s: s.id)

    def living_species(self) -> list[Species]:
        return [s for s in self.species.values() if s.alive]

    def get_children(self, species_id: int) -> list[Species]:
        """Get direct children of a species."""
        return [
            s for s in self.species.values()
            if s.parent_id == species_id and s.alive
        ]

    def get_descendants(self, species_id: int) -> list[Species]:
        """Get all descendants (recursive)."""
        result = []
        for child in self.get_children(species_id):
            result.append(child)
            result.extend(self.get_descendants(child.id))
        return result

    def get_ancestors(self, species_id: int) -> list[Species]:
        """Get all ancestors back to founder."""
        result = []
        current = self.get(species_id)
        while current and current.parent_id is not None:
            parent = self.get(current.parent_id)
            if parent:
                result.append(parent)
                current = parent
            else:
                break
        return result

    def are_related(self, id_a: int, id_b: int) -> bool:
        """Check if two species share a recent common ancestor (within 2 generations)."""
        ancestors_a = {s.id for s in self.get_ancestors(id_a)}
        ancestors_a.add(id_a)
        ancestors_b = {s.id for s in self.get_ancestors(id_b)}
        ancestors_b.add(id_b)
        # They are related if they share an ancestor within 2 generations
        common = ancestors_a & ancestors_b
        for sid in common:
            # Check if the common ancestor is within 2 gen of both
            gen_a = self._generations_between(sid, id_a)
            gen_b = self._generations_between(sid, id_b)
            if gen_a <= 2 and gen_b <= 2:
                return True
        return False

    def _generations_between(self, ancestor_id: int, descendant_id: int) -> int:
        """Count generations between ancestor and descendant."""
        count = 0
        current = self.get(descendant_id)
        while current and current.id != ancestor_id:
            if current.parent_id is None:
                return 999
            current = self.get(current.parent_id)
            count += 1
            if count > 100:
                return 999
        return count

    def create_founder(self, island_id: int, rng) -> Species:
        """Create the founding species."""
        species = Species(
            id=self._next_id,
            name=_make_species_name(self._next_id, rng),
            traits=Traits(
                locomotion=3.0,
                diet=3.0,
                defense=2.0,
                sensory=2.0,
                metabolism=3.0,
                social=2.0,
            ),
            parent_id=None,
            island_id=island_id,
            population=50,
            mutation_points=5.0,
            generation_born=0,
        )
        self._next_id += 1
        self.add_species(species)
        return species

    def branch_species(
        self,
        parent_id: int,
        target_island_id: int,
        rng,
        generation: int = 0,
    ) -> Optional[Species]:
        """Branch a new subspecies from parent to colonize a new island.

        The child inherits the parent's traits (with some phylogenetic inertia)
        and gets reduced population (colonization bottleneck).
        """
        parent = self.get(parent_id)
        if parent is None or not parent.alive:
            return None

        # Child inherits traits from parent with slight variation
        child_traits = parent.traits.copy()
        # Phylogenetic inertia: slight random drift
        from driftline.species import TRAIT_NAMES
        for trait_name in TRAIT_NAMES:
            drift = rng.uniform(-0.5, 0.5)
            child_traits.add(trait_name, drift)

        # Colonization bottleneck: start with fraction of parent population
        start_pop = max(5, parent.population // 4)

        # Reduce parent population (some left to colonize)
        parent.population = max(5, parent.population - start_pop)

        child = Species(
            id=self._next_id,
            name=_make_species_name(self._next_id, rng),
            traits=child_traits,
            parent_id=parent_id,
            island_id=target_island_id,
            population=start_pop,
            mutation_points=2.0,
            generation_born=generation,
        )
        self._next_id += 1
        self.add_species(child)
        return child

    def allocate_mp(self, species_id: int, trait_name: str, amount: float) -> float:
        """Allocate mutation points to a trait on a species.

        Returns the amount actually allocated (may be less than requested
        if MP is insufficient or trait is at max).
        """
        species = self.get(species_id)
        if species is None or not species.alive:
            return 0.0

        # Can't allocate more than available MP
        alloc = min(amount, species.mutation_points)
        if alloc <= 0:
            return 0.0

        # Each MP gives 0.5 trait points
        trait_gain = alloc * 0.5

        # Check if trait would exceed max
        current = species.traits.get(trait_name)
        room = 10.0 - current
        trait_gain = min(trait_gain, room)

        if trait_gain <= 0:
            return 0.0

        # Convert back to MP used
        mp_used = trait_gain / 0.5
        species.traits.add(trait_name, trait_gain)
        species.mutation_points -= mp_used

        return mp_used

    def earn_mp(self, generation: int) -> None:
        """Each living species earns mutation points per generation.

        MP earned = base_rate + fitness_bonus
        """
        for species in self.living_species():
            base = 3.0
            # Older lineages accumulate slightly more MP
            age = generation - species.generation_born
            bonus = min(2.0, age * 0.2)
            earned = base + bonus
            species.mutation_points += earned
            species.total_mp_earned += earned

    def kill_species(self, species_id: int) -> None:
        """Mark a species as extinct."""
        species = self.get(species_id)
        if species:
            species.alive = False
            species.population = 0

    def tree_string(self, root_id: Optional[int] = None, indent: int = 0) -> str:
        """Generate a string representation of the phylogenetic tree."""
        lines = []
        if root_id is None:
            # Find the founder (no parent)
            founders = [s for s in self.species.values() if s.parent_id is None]
            for f in founders:
                lines.append(self._tree_line(f, indent))
                lines.extend(self._tree_recursive(f.id, indent + 2))
        else:
            root = self.get(root_id)
            if root:
                lines.append(self._tree_line(root, indent))
                lines.extend(self._tree_recursive(root_id, indent + 2))
        return "\n".join(lines)

    def _tree_line(self, species: Species, indent: int) -> str:
        prefix = " " * indent
        status = "★" if species.alive else "✗"
        return f"{prefix}{species.name} (pop:{species.population}) {status}"

    def _tree_recursive(self, parent_id: int, indent: int) -> list[str]:
        lines = []
        children = self.get_children(parent_id)
        # Also include dead children for tree display
        dead_children = [
            s for s in self.species.values()
            if s.parent_id == parent_id and not s.alive
        ]
        all_children = children + dead_children
        all_children.sort(key=lambda s: s.id)

        for i, child in enumerate(all_children):
            connector = "├─" if i < len(all_children) - 1 else "└─"
            prefix = " " * (indent - 2) + connector + " "
            status = "★" if child.alive else "✗"
            lines.append(f"{prefix}{child.name} (pop:{child.population}) {status}")
            lines.extend(self._tree_recursive(child.id, indent + 2))
        return lines

    def to_dict(self) -> dict:
        return {
            "species": {str(k): v.to_dict() for k, v in self.species.items()},
            "_next_id": self._next_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Phylogeny:
        phy = cls()
        for v in d.get("species", {}).values():
            sp = Species.from_dict(v)
            phy.add_species(sp)
        phy._next_id = d.get("_next_id", len(phy.species))
        return phy
