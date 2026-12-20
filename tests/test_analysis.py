import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import analysis  # noqa: E402

R = analysis.analyse()


def test_row_counts_match_the_mission():
    assert R["rows"] == {"comparisons": 1804, "geographic": 19032}


@pytest.mark.parametrize("key,headline", [("injury", 82), ("pedestrian", 93), ("rear_end", 48)])
def test_rebuilt_headline_matches_the_file(key, headline):
    claim = R["claims"][key]
    assert round(claim["rebuilt_headline_pct"]) == round(claim["versions"][0]["reduction_pct"]) == headline


def test_the_82_percent_example_from_the_brief():
    v = R["claims"]["injury"]["versions"][0]
    assert v["waymo_count"] == 183
    assert v["benchmark_ipmm"] == pytest.approx(3.774, abs=0.001)


@pytest.mark.parametrize("key", ["injury", "pedestrian", "rear_end"])
def test_unreported_crash_ratio_is_about_1_47_either_way(key):
    ratios = R["claims"][key]["underreporting_ratio"]
    assert ratios["matched"] == pytest.approx(ratios["not_matched"], abs=0.01)
    assert ratios["matched"] == pytest.approx(1 / 0.68, abs=0.03)


def test_verdicts():
    assert R["claims"]["injury"]["verdict"] == "Depends on the method"
    assert R["claims"]["pedestrian"]["verdict"] == "Solid"
    assert R["claims"]["rear_end"]["verdict"] == "Don't say it yet"
    assert R["fatal"]["verdict"] == "Don't say it yet"


def test_every_injury_version_shows_fewer_crashes():
    assert all(v["range_low_pct"] > 0 for v in R["claims"]["injury"]["versions"])


def test_area_rates_recalculate_by_hand():
    for area in R["street_matching"]["top_areas"][:2]:
        assert area["rate"] == pytest.approx(area["human_crashes"] / area["human_miles"] * 1e6)
