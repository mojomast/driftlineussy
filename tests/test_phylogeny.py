"""Tests for the phylogeny module."""

import pytest
import random
from driftline.phylogeny import Phylogeny
from driftline.species import Species, Traits


class TestPhylogeny:
    def setup_method(self):
        self.rng = random.Random(42)
        self.phy = Phylogeny()

    def test_create_founder(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        assert founder.id == 0
        assert founder.parent_id is None
        assert founder.island_id == 0
        assert founder.alive is True

    def test_branch_species(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        assert child is not None
        assert child.parent_id == founder.id
        assert child.island_id == 1
        assert child.alive is True

    def test_branch_reduces_parent_pop(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        original_pop = founder.population
        child = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        assert founder.population < original_pop
        assert child.population > 0

    def test_get_children(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child1 = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        child2 = self.phy.branch_species(founder.id, target_island_id=2, rng=self.rng, generation=1)
        children = self.phy.get_children(founder.id)
        assert len(children) == 2
        child_ids = {c.id for c in children}
        assert child1.id in child_ids
        assert child2.id in child_ids

    def test_get_descendants(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        grandchild = self.phy.branch_species(child.id, target_island_id=2, rng=self.rng, generation=2)
        desc = self.phy.get_descendants(founder.id)
        desc_ids = {d.id for d in desc}
        assert child.id in desc_ids
        assert grandchild.id in desc_ids

    def test_get_ancestors(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        grandchild = self.phy.branch_species(child.id, target_island_id=2, rng=self.rng, generation=2)
        ancestors = self.phy.get_ancestors(grandchild.id)
        anc_ids = {a.id for a in ancestors}
        assert founder.id in anc_ids
        assert child.id in anc_ids

    def test_living_species(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        assert len(self.phy.living_species()) == 2
        self.phy.kill_species(child.id)
        living = self.phy.living_species()
        assert len(living) == 1
        assert living[0].id == founder.id

    def test_allocate_mp(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        founder.mutation_points = 5.0
        used = self.phy.allocate_mp(founder.id, "locomotion", 2.0)
        assert used == 2.0
        assert founder.mutation_points == 3.0
        assert founder.traits.get("locomotion") > 0

    def test_allocate_mp_insufficient(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        founder.mutation_points = 1.0
        used = self.phy.allocate_mp(founder.id, "locomotion", 5.0)
        assert used == 1.0
        assert founder.mutation_points == 0.0

    def test_allocate_mp_trait_max(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        founder.traits.set("locomotion", 9.5)
        founder.mutation_points = 10.0
        used = self.phy.allocate_mp(founder.id, "locomotion", 5.0)
        # Should only use enough MP to reach 10.0
        assert founder.traits.get("locomotion") == 10.0
        assert used < 5.0

    def test_earn_mp(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        initial_mp = founder.mutation_points
        self.phy.earn_mp(generation=1)
        assert founder.mutation_points > initial_mp

    def test_kill_species(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        self.phy.kill_species(founder.id)
        assert founder.alive is False
        assert founder.population == 0

    def test_tree_string(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        tree = self.phy.tree_string()
        assert founder.name in tree
        assert child.name in tree

    def test_are_related(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        # Founder and direct child should be related
        assert self.phy.are_related(founder.id, child.id)

    def test_not_related_distant(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child1 = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        child2 = self.phy.branch_species(founder.id, target_island_id=2, rng=self.rng, generation=1)
        grandchild1 = self.phy.branch_species(child1.id, target_island_id=3, rng=self.rng, generation=2)
        grandchild2 = self.phy.branch_species(child2.id, target_island_id=4, rng=self.rng, generation=2)
        # Cousins should NOT be closely related (within 2 gen)
        # Actually, they share founder as common ancestor at distance 2 each — so they ARE related by our definition
        # Let's create truly distant ones
        gc1 = self.phy.branch_species(grandchild1.id, target_island_id=3, rng=self.rng, generation=3)
        gc2 = self.phy.branch_species(grandchild2.id, target_island_id=4, rng=self.rng, generation=3)
        # These are more distant
        assert not self.phy.are_related(gc1.id, gc2.id)

    def test_to_dict_from_dict(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        child = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng, generation=1)
        d = self.phy.to_dict()
        phy2 = Phylogeny.from_dict(d)
        assert len(phy2.species) == 2
        assert phy2.get(founder.id) is not None
        assert phy2.get(child.id) is not None

    def test_branch_dead_species_fails(self):
        founder = self.phy.create_founder(island_id=0, rng=self.rng)
        self.phy.kill_species(founder.id)
        result = self.phy.branch_species(founder.id, target_island_id=1, rng=self.rng)
        assert result is None
