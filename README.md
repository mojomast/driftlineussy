# DRIFTLINE — Archipelago Adaptive Radiation Roguelike

A terminal-based roguelike where you manage an entire phylogenetic tree of species diverging across a volcanic archipelago. Based on real island biogeography theory.

## Overview

You are a founding species washed ashore on a volcanic archipelago. Each island has unique niche pressures. When you colonize a new island, your population **branches** into a subspecies that independently evolves. You manage the entire phylogenetic tree — allocating mutation points across branches, colonizing new islands, and responding to ecological events. Your score is total biodiversity when a mass extinction event hits.

### Core Concepts

- **Procedural Archipelago**: 5-8 islands with unique niches (temperature, humidity, food, predation)
- **Phylogenetic Tree**: Species branch when colonizing new islands; each branch evolves independently
- **Trait System**: Six traits (Locomotion, Diet, Defense, Sensory, Metabolism, Social) on 0-10 scales
- **MacArthur-Wilson Equilibrium**: Immigration rate ∝ 1/distance, extinction rate ∝ 1/area
- **Lotka-Volterra Dynamics**: Simplified population growth/decline per island
- **Convergence Detection**: Bonus points when unrelated branches evolve similar trait profiles
- **Ecological Events**: Volcanic eruptions, invasive species, climate shifts, plagues, resource blooms
- **Mass Extinction**: The game ends when a mass extinction event strikes — maximize biodiversity before then!

## Installation

```bash
# Clone or download the project
cd driftline

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install in development mode
pip install -e .

# Or install with test dependencies
pip install -e ".[dev]"
```

## Usage

### Starting a New Game

```bash
# Start a new game with random seed
driftline

# Start with a specific seed (reproducible world)
driftline --seed 42

# Specify number of islands (5-8)
driftline --islands 7

# Load a saved game
driftline --load driftline_gen5.sav
```

### Running as a Module

```bash
python -m driftline
python -m driftline --seed 42
```

### In-Game Controls

| Key | Action |
|-----|--------|
| `1-9` | Select species by number |
| `A` | Allocate mutation points to selected species |
| `C` | Attempt colonization with selected species |
| `V` | View island details |
| `T` | View full phylogenetic tree |
| `S` | Save game |
| `N` | Advance to next generation |
| `Q` | Quit game |

### Gameplay Strategy

1. **Allocate wisely**: Each generation, all living species earn mutation points. Distribute them strategically — don't neglect defense!
2. **Colonize aggressively**: More islands = more branches = more biodiversity. But colonization can fail and costs population.
3. **Match niches**: Species whose traits match an island's niche pressures grow faster. Read the niche profile before colonizing!
4. **Watch for events**: Volcanic eruptions and plagues can wipe out vulnerable populations. Defense and small social groups help.
5. **Convergence bonus**: When unrelated branches independently evolve similar traits, you get bonus points!

## Architecture

```
src/driftline/
├── __init__.py          # Package init
├── __main__.py          # python -m support
├── cli.py               # CLI entry point (argparse + curses)
├── game.py              # Core game loop and state
├── archipelago.py       # Island generation & biogeography
├── phylogeny.py         # Phylogenetic tree management
├── species.py           # Species & trait system
├── population.py        # Lotka-Volterra dynamics & colonization
├── events.py            # Random ecological events
├── convergence.py       # Convergent evolution detection
├── display.py           # Curses rendering
├── scoring.py           # Score calculation
└── save_load.py         # JSON persistence

tests/
├── test_species.py
├── test_archipelago.py
├── test_phylogeny.py
├── test_population.py
├── test_events.py
├── test_convergence.py
├── test_scoring.py
└── test_game.py
```

### Key Design Decisions

- **No external dependencies**: Uses only Python stdlib (curses, json, random, math, dataclasses)
- **Simplified Lotka-Volterra**: Basic logistic growth with immigration/extinction, no complex predator-prey coupling
- **MacArthur-Wilson**: Immigration ∝ 1/(1+distance), Extinction ∝ 1/(1+area) — classic island biogeography
- **Convergence detection**: Euclidean distance in 6D trait space; triggers when unrelated species have distance < 3.0
- **Procedural generation**: Seeded RNG for reproducible worlds

## Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_species.py
```

## License

MIT
