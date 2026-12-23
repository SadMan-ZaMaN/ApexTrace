"""The small pieces of experiments/35_full_season_2026.py that are new (the rest is experiment 23's code).

The reproduction check must catch a changed answer, a missing driver and a moved distance; the words
and directions must be exactly the ones fixed in docs/decisions.md (2026-12-24, E4) before the data
were downloaded. No data is downloaded here.
"""

import importlib.util
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_script():
    spec = importlib.util.spec_from_file_location("full_season", REPO_ROOT / "experiments" / "35_full_season_2026.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def table(rows):
    return pd.DataFrame(rows, columns=["driver", "included", "own_closer", "distance_own", "distance_teammate"])


FROZEN = table([["ALB", True, False, 2.4631, 2.2861], ["ALO", True, False, 2.6630, 2.1350],
                ["COL", False, None, None, None]])


def test_reproduction_check_accepts_the_same_table_with_rounding():
    script = load_script()
    same = table([["ALB", True, False, 2.46312, 2.28608], ["ALO", True, False, 2.66297, 2.13504],
                  ["COL", False, None, None, None]])
    assert script.table_differences(same, FROZEN) == []


def test_reproduction_check_catches_changes():
    script = load_script()
    flipped = table([["ALB", True, True, 2.4631, 2.2861], ["ALO", True, False, 2.6630, 2.1350],
                     ["COL", False, None, None, None]])
    assert script.table_differences(flipped, FROZEN) == ["ALB: own_closer True vs False"]
    moved = table([["ALB", True, False, 2.4640, 2.2861], ["ALO", True, False, 2.6630, 2.1350],
                   ["COL", False, None, None, None]])
    assert script.table_differences(moved, FROZEN) == ["ALB: distance_own 2.464 vs 2.4631"]
    missing = FROZEN[FROZEN["driver"] != "ALO"]
    assert script.table_differences(missing, FROZEN) == ["drivers differ: ['ALO']"]


def test_words_and_directions_are_the_ones_fixed_in_e4():
    script = load_script()
    decisions = (REPO_ROOT / "docs" / "decisions.md").read_text(encoding="utf-8")
    flat = " ".join(decisions.split())
    for p in (0.03, 0.2):
        assert " ".join(script.fixed_words(p).split()) in flat
    assert script.fixed_words(0.0499) != script.fixed_words(0.05)
    assert script.direction(0.74, 13 / 19) == "higher"
    assert script.direction(0.70, 13 / 19) == "about the same"
    assert script.direction(0.60, 13 / 19) == "lower"


def test_answer_changes():
    script = load_script()
    full = table([["ALB", True, True, 1, 2], ["ALO", True, False, 2, 1], ["COL", True, True, 1, 2]])
    assert script.answer_changes(full, FROZEN) == {"changed": ["ALB"], "only_full_season": ["COL"], "only_frozen": []}
