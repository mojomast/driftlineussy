"""Tests for the archipelago module."""

import pytest
import random
from driftline.archipelago import (
    Archipelago, Island, Niche, generate_archipelago,
)


class TestNiche:
    def test_default_niche(self):
        n = Niche()
        assert n.temperature == 5.0
        assert n.humidity == 5.0
        assert n.food == 5.0
        assert n.predation == 5.0

    def test_niche_as_tuple(self):
        n = Niche(temperature=1, humidity=2, food=3, predation=4)
        assert n.as_tuple() == (1, 2, 3, 4)

    def test_niche_fitness_basic(self):
        from driftline.species import Traits
        n = Niche(temperature=5, humidity=5, food=5, predation=5)
        t = Traits(locomotion=5, diet=5, defense=5, sensory=5, metabolism=5, social=5)
        fitness = n.fitness(t)
        assert 0.0 <= fitness <= 1.0

    def test_niche_fitness_perfect_match(self):
        from driftline.species import Traits
        # Perfect match: locomotion + defense = 2 * predation, etc.
        n = Niche(temperature=5, humidity=5, food=5, predation=5)
        t = Traits(locomotion=5, diet=5, defense=5, sensory=5, metabolism=5, social=5)
        fitness = n.fitness(t)
        assert fitness > 0.5  # Should be reasonable match

    def test_niche_to_dict_from_dict(self):
        n1 = Niche(temperature=3, humidity=7, food=2, predation=9)
        d = n1.to_dict()
        n2 = Niche.from_dict(d)
        assert n2.temperature == 3.0
        assert n2.humidity == 7.0


class TestIsland:
    def test_create_island(self):
        island = Island(id=0, name="Test Isle", area=7.0, distance=3.0)
        assert island.id == 0
        assert island.name == "Test Isle"
        assert island.area == 7.0

    def test_immigration_rate(self):
        island = Island(id=0, name="Test", distance=1.0)
        rate = island.immigration_rate()
        assert rate > 0.0
        # Closer islands have higher immigration
        close = Island(id=1, name="Close", distance=1.0)
        far = Island(id=2, name="Far", distance=10.0)
        assert close.immigration_rate() > far.immigration_rate()

    def test_extinction_rate(self):
        island = Island(id=0, name="Test", area=1.0)
        rate = island.extinction_rate()
        assert rate > 0.0
        # Smaller islands have higher extinction
        small = Island(id=1, name="Small", area=1.0)
        big = Island(id=2, name="Big", area=10.0)
        assert small.extinction_rate() > big.extinction_rate()

    def test_effective_capacity(self):
        small = Island(id=0, name="Small", area=2.0)
        big = Island(id=1, name="Big", area=8.0)
        assert big.effective_capacity() > small.effective_capacity()

    def test_island_to_dict_from_dict(self):
        i1 = Island(id=1, name="Fern Atoll", area=6.5, distance=4.2,
                     niche=Niche(temperature=8, humidity=3, food=7, predation=2),
                     x=1.5, y=2.3, connections=[0, 2], species_ids=[5])
        d = i1.to_dict()
        i2 = Island.from_dict(d)
        assert i2.id == 1
        assert i2.name == "Fern Atoll"
        assert i2.area == 6.5
        assert i2.niche.temperature == 8.0
        assert 0 in i2.connections
        assert 5 in i2.species_ids


class TestArchipelago:
    def test_generate_basic(self):
        arch = generate_archipelago(seed=42)
        islands = arch.all_islands()
        assert 5 <= len(islands) <= 8

    def test_generate_unique_names(self):
        arch = generate_archipelago(seed=42)
        names = [i.name for i in arch.all_islands()]
        assert len(names) == len(set(names))

    def test_generate_has_connections(self):
        arch = generate_archipelago(seed=42)
        for island in arch.all_islands():
            assert len(island.connections) >= 1

    def test_generate_connected_graph(self):
        """The archipelago graph should be fully connected."""
        arch = generate_archipelago(seed=42)
        visited = set()
        queue = [0]
        visited.add(0)
        while queue:
            current = queue.pop(0)
            island = arch.get(current)
            assert island is not None
            for neighbor in island.connections:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        # All islands should be reachable
        assert len(visited) == len(arch.all_islands())

    def test_generate_deterministic(self):
        """Same seed should produce same archipelago."""
        a1 = generate_archipelago(seed=123)
        a2 = generate_archipelago(seed=123)
        for i1, i2 in zip(a1.all_islands(), a2.all_islands()):
            assert i1.name == i2.name
            assert i1.area == i2.area

    def test_are_connected(self):
        arch = generate_archipelago(seed=42)
        island0 = arch.get(0)
        if island0 and island0.connections:
            assert arch.are_connected(0, island0.connections[0])
        assert not arch.are_connected(0, 999)

    def test_archipelago_to_dict_from_dict(self):
        arch1 = generate_archipelago(seed=42)
        d = arch1.to_dict()
        arch2 = Archipelago.from_dict(d)
        assert len(arch1.all_islands()) == len(arch2.all_islands())
        for i1, i2 in zip(arch1.all_islands(), arch2.all_islands()):
            assert i1.name == i2.name
