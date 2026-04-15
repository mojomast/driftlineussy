"""Tests for the convergence module."""

import pytest
from driftline.convergence import detect_convergence, convergence_bonus, CONVERGENCE_THRESHOLD
from driftline.phylogeny import Phylogeny
from driftline.species import Species, Traits


class TestConvergence:
    def _make_phylogeny_with_convergent_pair(self):
        """Create a phylogeny with two unrelated species that have similar traits."""
        phy = Phylogeny()
        # Founder
        founder = Species(id=0, name="Founder", island_id=0, population=50,
                          traits=Traits(locomotion=2, diet=2, defense=2, sensory=2, metabolism=2, social=2))
        phy.add_species(founder)

        # Child 1 — diverges then converges to profile A
        child1 = Species(id=1, name="Converger1", parent_id=0, island_id=1, population=50,
                         traits=Traits(locomotion=7, diet=7, defense=7, sensory=7, metabolism=7, social=7))
        phy.add_species(child1)

        # Child 2 — diverges then converges to same profile A
        child2 = Species(id=2, name="Converger2", parent_id=0, island_id=2, population=50,
                         traits=Traits(locomotion=7, diet=7, defense=7, sensory=7, metabolism=7, social=7))
        phy.add_species(child2)

        # Make them "unrelated" by making the common ancestor far away
        # Actually, since they share parent_id=0, they are related (within 2 gen)
        # Let's create a deeper tree
        gc1 = Species(id=3, name="Deep1", parent_id=1, island_id=3, population=50,
                      traits=Traits(locomotion=7, diet=7, defense=7, sensory=7, metabolism=7, social=7))
        phy.add_species(gc1)

        gc2 = Species(id=4, name="Deep2", parent_id=2, island_id=4, population=50,
                      traits=Traits(locomotion=7, diet=7, defense=7, sensory=7, metabolism=7, social=7))
        phy.add_species(gc2)

        # Great-grandchildren — definitely not closely related
        ggc1 = Species(id=5, name="Deeper1", parent_id=3, island_id=3, population=50,
                       traits=Traits(locomotion=8, diet=8, defense=8, sensory=8, metabolism=8, social=8))
        phy.add_species(ggc1)

        ggc2 = Species(id=6, name="Deeper2", parent_id=4, island_id=4, population=50,
                       traits=Traits(locomotion=8, diet=8, defense=8, sensory=8, metabolism=8, social=8))
        phy.add_species(ggc2)

        return phy, ggc1, ggc2

    def test_no_convergence_for_identical_related(self):
        """Closely related species should not trigger convergence."""
        phy = Phylogeny()
        founder = Species(id=0, name="Founder", island_id=0, population=50,
                          traits=Traits(locomotion=5, diet=5, defense=5, sensory=5, metabolism=5, social=5))
        phy.add_species(founder)
        child = Species(id=1, name="Child", parent_id=0, island_id=1, population=50,
                        traits=Traits(locomotion=5, diet=5, defense=5, sensory=5, metabolism=5, social=5))
        phy.add_species(child)
        # They are closely related — should not trigger convergence
        pairs = detect_convergence(phy)
        assert len(pairs) == 0

    def test_convergence_for_unrelated_similar(self):
        """Distant species with similar traits should trigger convergence."""
        phy, sp1, sp2 = self._make_phylogeny_with_convergent_pair()
        pairs = detect_convergence(phy)
        # Should detect convergence between ggc1 and ggc2
        pair_ids = {(a, b) for a, b, _ in pairs}
        assert (sp1.id, sp2.id) in pair_ids or (sp2.id, sp1.id) in pair_ids

    def test_no_convergence_for_dissimilar(self):
        """Distant species with very different traits should not trigger convergence."""
        phy = Phylogeny()
        founder = Species(id=0, name="Founder", island_id=0, population=50,
                          traits=Traits(locomotion=2, diet=2, defense=2, sensory=2, metabolism=2, social=2))
        phy.add_species(founder)

        # Create deep branches with very different traits
        c1 = Species(id=1, name="C1", parent_id=0, island_id=1, population=50,
                     traits=Traits(locomotion=1, diet=1, defense=1, sensory=1, metabolism=1, social=1))
        phy.add_species(c1)
        gc1 = Species(id=2, name="GC1", parent_id=1, island_id=1, population=50,
                      traits=Traits(locomotion=1, diet=1, defense=1, sensory=1, metabolism=1, social=1))
        phy.add_species(gc1)

        c2 = Species(id=3, name="C2", parent_id=0, island_id=2, population=50,
                     traits=Traits(locomotion=10, diet=10, defense=10, sensory=10, metabolism=10, social=10))
        phy.add_species(c2)
        gc2 = Species(id=4, name="GC2", parent_id=3, island_id=2, population=50,
                      traits=Traits(locomotion=10, diet=10, defense=10, sensory=10, metabolism=10, social=10))
        phy.add_species(gc2)

        ggc1 = Species(id=5, name="GGC1", parent_id=2, island_id=1, population=50,
                       traits=Traits(locomotion=1, diet=1, defense=1, sensory=1, metabolism=1, social=1))
        phy.add_species(ggc1)
        ggc2 = Species(id=6, name="GGC2", parent_id=4, island_id=2, population=50,
                       traits=Traits(locomotion=10, diet=10, defense=10, sensory=10, metabolism=10, social=10))
        phy.add_species(ggc2)

        pairs = detect_convergence(phy)
        # ggc1 and ggc2 are very different — should NOT converge
        pair_ids = {(a, b) for a, b, _ in pairs}
        assert (ggc1.id, ggc2.id) not in pair_ids

    def test_convergence_bonus(self):
        phy, sp1, sp2 = self._make_phylogeny_with_convergent_pair()
        bonus, messages = convergence_bonus(phy)
        assert bonus > 0
        assert len(messages) > 0

    def test_convergence_threshold(self):
        """Verify threshold is reasonable."""
        assert CONVERGENCE_THRESHOLD > 0
        assert CONVERGENCE_THRESHOLD <= 10.0
