"""Tests for the scoring module."""

import pytest
from driftline.scoring import calculate_score
from driftline.archipelago import Archipelago, Island, Niche
from driftline.phylogeny import Phylogeny
from driftline.species import Species, Traits


class TestScoring:
    def _make_test_world(self, num_species=3):
        arch = Archipelago()
        phy = Phylogeny()

        for i in range(num_species):
            island = Island(
                id=i, name=f"Isle {i}", area=5.0,
                niche=Niche(temperature=5, humidity=5, food=5, predation=5),
                x=float(i), y=0.0,
            )
            arch.add_island(island)

            sp = Species(
                id=i, name=f"Species{i}", island_id=i,
                population=50, traits=Traits(locomotion=5, diet=5, defense=5, sensory=5, metabolism=5, social=5),
            )
            phy.add_species(sp)
            island.species_ids.append(sp.id)

        return arch, phy

    def test_basic_score(self):
        arch, phy = self._make_test_world(3)
        score, breakdown = calculate_score(phy, arch)
        assert score > 0
        assert breakdown["living_species"] == 3

    def test_more_species_higher_score(self):
        arch3, phy3 = self._make_test_world(3)
        arch5, phy5 = self._make_test_world(5)
        score3, _ = calculate_score(phy3, arch3)
        score5, _ = calculate_score(phy5, arch5)
        assert score5 > score3

    def test_at_capacity_bonus(self):
        arch = Archipelago()
        phy = Phylogeny()
        island = Island(id=0, name="Big Isle", area=10.0, niche=Niche())
        arch.add_island(island)

        k = island.effective_capacity()
        sp = Species(id=0, name="Full", island_id=0, population=int(k * 0.9),
                      traits=Traits(locomotion=5, diet=5, defense=5, sensory=5, metabolism=5, social=5))
        phy.add_species(sp)
        island.species_ids.append(sp.id)

        score, breakdown = calculate_score(phy, arch)
        assert breakdown["at_capacity"] == 1  # Should get bonus for being at capacity

    def test_island_diversity_bonus(self):
        """Island with 3+ species should get bonus."""
        arch = Archipelago()
        phy = Phylogeny()
        island = Island(id=0, name="Diverse Isle", area=10.0, niche=Niche())
        arch.add_island(island)

        for i in range(3):
            sp = Species(id=i, name=f"Sp{i}", island_id=0, population=30,
                          traits=Traits(locomotion=5, diet=5, defense=5, sensory=5, metabolism=5, social=5))
            phy.add_species(sp)
            island.species_ids.append(sp.id)

        score, breakdown = calculate_score(phy, arch)
        assert breakdown["island_diversity"] == 2  # +2 for 3+ species on one island

    def test_dead_species_no_score(self):
        arch = Archipelago()
        phy = Phylogeny()
        island = Island(id=0, name="Isle", area=5.0, niche=Niche())
        arch.add_island(island)

        sp = Species(id=0, name="Dead", island_id=0, population=0, alive=False,
                      traits=Traits())
        phy.add_species(sp)
        island.species_ids.append(sp.id)

        score, breakdown = calculate_score(phy, arch)
        assert breakdown["living_species"] == 0

    def test_score_breakdown_keys(self):
        arch, phy = self._make_test_world(2)
        score, breakdown = calculate_score(phy, arch)
        assert "living_species" in breakdown
        assert "at_capacity" in breakdown
        assert "island_diversity" in breakdown
        assert "convergence" in breakdown
        assert "total" in breakdown
