"""JSON save/load for DRIFTLINE."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from driftline.archipelago import Archipelago
from driftline.phylogeny import Phylogeny


def save_game(
    filepath: str,
    phylogeny: Phylogeny,
    archipelago: Archipelago,
    generation: int,
    seed: int,
) -> None:
    """Save game state to JSON file."""
    data = {
        "version": "1.0.0",
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "generation": generation,
        "phylogeny": phylogeny.to_dict(),
        "archipelago": archipelago.to_dict(),
    }
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def load_game(filepath: str) -> Optional[tuple[Phylogeny, Archipelago, int, int]]:
    """Load game state from JSON file.

    Returns (phylogeny, archipelago, generation, seed) or None on error.
    """
    try:
        path = Path(filepath)
        with open(path, "r") as f:
            data = json.load(f)

        phylogeny = Phylogeny.from_dict(data["phylogeny"])
        archipelago = Archipelago.from_dict(data["archipelago"])
        generation = data.get("generation", 0)
        seed = data.get("seed", 0)

        return phylogeny, archipelago, generation, seed
    except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
        return None
