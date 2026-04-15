"""Tests for the species module."""

import pytest
from driftline.species import Traits, Species, TRAIT_NAMES, _make_species_name


class TestTraits:
    def test_default_traits(self):
        t = Traits()
        for name in TRAIT_NAMES:
            assert t.get(name) == 0.0

    def test_set_trait(self):
        t = Traits()
        t.set("locomotion", 5.5)
        assert t.get("locomotion") == 5.5

    def test_set_trait_clamps_low(self):
        t = Traits()
        t.set("locomotion", -1.0)
        assert t.get("locomotion") == 0.0

    def test_set_trait_clamps_high(self):
        t = Traits()
        t.set("locomotion", 15.0)
        assert t.get("locomotion") == 10.0

    def test_add_trait(self):
        t = Traits(locomotion=3.0)
        result = t.add("locomotion", 2.0)
        assert result == 5.0
        assert t.get("locomotion") == 5.0

    def test_add_trait_clamps_high(self):
        t = Traits(locomotion=9.0)
        result = t.add("locomotion", 3.0)
        assert result == 10.0
        assert t.get("locomotion") == 10.0

    def test_add_trait_clamps_low(self):
        t = Traits(locomotion=1.0)
        result = t.add("locomotion", -5.0)
        assert result == 0.0

    def test_as_tuple(self):
        t = Traits(locomotion=1, diet=2, defense=3, sensory=4, metabolism=5, social=6)
        assert t.as_tuple() == (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)

    def test_distance_same(self):
        t1 = Traits(locomotion=5, diet=5, defense=5, sensory=5, metabolism=5, social=5)
        assert t1.distance(t1) == 0.0

    def test_distance_different(self):
        t1 = Traits(locomotion=0)
        t2 = Traits(locomotion=10)
        d = t1.distance(t2)
        assert d == pytest.approx(10.0)

    def test_copy(self):
        t1 = Traits(locomotion=5)
        t2 = t1.copy()
        t2.set("locomotion", 8)
        assert t1.get("locomotion") == 5
        assert t2.get("locomotion") == 8

    def test_to_dict_from_dict(self):
        t1 = Traits(locomotion=3, diet=4, defense=5, sensory=6, metabolism=7, social=8)
        d = t1.to_dict()
        t2 = Traits.from_dict(d)
        for name in TRAIT_NAMES:
            assert t1.get(name) == t2.get(name)


class TestSpecies:
    def test_create_species(self):
        sp = Species(id=0, name="Testos")
        assert sp.id == 0
        assert sp.name == "Testos"
        assert sp.alive is True
        assert sp.population == 50

    def test_species_name_generation(self):
        import random
        rng = random.Random(42)
        name = _make_species_name(0, rng)
        assert isinstance(name, str)
        assert len(name) > 0

    def test_species_different_names(self):
        import random
        rng = random.Random(42)
        names = set()
        for i in range(20):
            names.add(_make_species_name(i, rng))
        # Should get many unique names
        assert len(names) >= 15

    def test_species_to_dict_from_dict(self):
        sp1 = Species(
            id=1, name="Testos", traits=Traits(locomotion=5, diet=3),
            parent_id=0, island_id=2, population=100, mutation_points=5.0,
            generation_born=3,
        )
        d = sp1.to_dict()
        sp2 = Species.from_dict(d)
        assert sp2.id == sp1.id
        assert sp2.name == sp1.name
        assert sp2.traits.get("locomotion") == 5.0
        assert sp2.parent_id == 0
        assert sp2.island_id == 2
        assert sp2.population == 100
