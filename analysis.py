"""Check three Waymo safety claims against Waymo's own data, with a sensitivity analysis.

Writes output/results.json. Run download_data.py first.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
WAYMO_MILLION_MILES = 271.329  # driverless miles through June 2026, from Waymo's hub
ALL = "All Locations (mileage blended)"

CLAIMS = {
    "injury": ("82% fewer injury crashes than human drivers", "All Crashes"),
    "pedestrian": ("93% fewer pedestrian injury crashes", "Pedestrian"),
    "rear_end": ("Driverless taxis cut rear-end injury crashes in half", "V2V F2R"),
}
# Benchmark label -> (unreported crashes added, matched to Waymo's streets)
VERSIONS = {
    "Any-injury-reported": (True, True),
    "Any-injury-reported (non-Dynamic)": (True, False),
    "Any-injury-reported (Observed, Dynamic)": (False, True),
    "Any-injury-reported (observed, non-Dynamic)": (False, False),
}
FATAL_VERSIONS = {"Any Fatal (Dynamic)": True, "Any Fatal": False}  # label -> matched to Waymo's streets


def load():
    return (pd.read_csv(ROOT / "data" / "comparisons.csv"), pd.read_csv(ROOT / "data" / "geographic.csv"))


def as_positive(row):
    """The file stores reductions as negatives (-0.82 = 82% fewer). Return percentages as positives."""
    return {
        "reduction_pct": -100 * row["Waymo Percent Reduction"],
        # The lower bound of a reduction is the upper bound of the negative number, and vice versa.
        "range_low_pct": -100 * row["Waymo Percent Reduction CI Upper"],
        "range_high_pct": -100 * row["Waymo Percent Reduction CI Lower"],
    }


def one_row(df, **filters):
    rows = df
    for col, value in filters.items():
        rows = rows[rows[col] == value]
    if len(rows) != 1:
        raise ValueError(f"expected one row for {filters}, found {len(rows)}")
    return rows.iloc[0]


def claim_versions(c3, group):
    out = []
    for label, (unreported, matched) in VERSIONS.items():
        row = one_row(c3, **{"Outcome": "Any Injury", "County Name": ALL,
                             "Conflict Partner Type Group": group, "Benchmark Comparison": label})
        out.append({"benchmark": label, "unreported_added": unreported, "matched_to_streets": matched,
                    "waymo_count": int(row["Waymo Count"]), "waymo_ipmm": row["Waymo IPMM"],
                    "benchmark_ipmm": row["Benchmark IPMM"], **as_positive(row)})
    return out


def rebuild(version):
    """Recompute the headline by hand: Waymo's rate, divided by the human rate, taken from 1."""
    waymo_rate = version["waymo_count"] / WAYMO_MILLION_MILES
    return 100 * (1 - waymo_rate / version["benchmark_ipmm"])


def classify(versions):
    """The mission's three groups, checked in order."""
    if any(v["range_low_pct"] <= 0 for v in versions):
        return "Don't say it yet"
    spread = max(v["reduction_pct"] for v in versions) - min(v["reduction_pct"] for v in versions)
    return "Depends on the method" if spread > 10 else "Solid"


def underreporting_ratios(versions):
    by = {(v["unreported_added"], v["matched_to_streets"]): v["benchmark_ipmm"] for v in versions}
    return {"matched": by[(True, True)] / by[(False, True)], "not_matched": by[(True, False)] / by[(False, False)]}


def street_matching(c4, county="San Francisco"):
    sf = c4[(c4["Outcome"] == "observed_any_injury") & (c4["county_name"] == county)].copy()
    sf["rate"] = sf["Benchmark Crash Count"] / sf["HPMS Yearly Vehicle Miles Traveled"] * 1e6
    all_areas = sf["Benchmark Crash Count"].sum() / sf["HPMS Yearly Vehicle Miles Traveled"].sum() * 1e6
    used = sf[sf["Waymo RO Miles"] > 0]
    weighted = (used["rate"] * used["Waymo RO Miles"]).sum() / used["Waymo RO Miles"].sum()
    top = sf.nlargest(5, "Waymo RO Miles")
    return {
        "county": county,
        "areas": int(len(sf)),
        "rate_all_areas": all_areas,
        "rate_weighted_by_waymo_miles": weighted,
        "weighted_vs_all_areas": weighted / all_areas,
        "top_areas": [{"s2_cell": str(r["S2 Cell"]), "waymo_miles": r["Waymo RO Miles"],
                       "human_crashes": r["Benchmark Crash Count"],
                       "human_miles": r["HPMS Yearly Vehicle Miles Traveled"], "rate": r["rate"]}
                      for _, r in top.iterrows()],
    }


def fatal(c3):
    out = []
    for label, matched in FATAL_VERSIONS.items():
        row = one_row(c3, **{"Outcome": "Any Fatal", "County Name": ALL,
                             "Conflict Partner Type Group": "All Crashes", "Benchmark Comparison": label})
        out.append({"benchmark": label, "matched_to_streets": matched,
                    "waymo_count": int(row["Waymo Count"]), **as_positive(row)})
    return out


def analyse():
    c3, c4 = load()
    claims = {}
    for key, (text, group) in CLAIMS.items():
        versions = claim_versions(c3, group)
        claims[key] = {"claim": text, "group": group, "versions": versions,
                       "rebuilt_headline_pct": rebuild(versions[0]),
                       "underreporting_ratio": underreporting_ratios(versions),
                       "verdict": classify(versions)}
    fatal_rows = fatal(c3)
    return {"rows": {"comparisons": len(c3), "geographic": len(c4)},
            "waymo_million_miles": WAYMO_MILLION_MILES,
            "claims": claims,
            "fatal": {"versions": fatal_rows, "verdict": classify(fatal_rows)},
            "street_matching": street_matching(c4)}


def main():
    results = analyse()
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=2))
    print(f"Rows: {results['rows']}")
    for c in results["claims"].values():
        cells = ", ".join(f"{v['reduction_pct']:.1f}% [{v['range_low_pct']:.1f} to {v['range_high_pct']:.1f}]"
                          for v in c["versions"])
        print(f"\n{c['claim']}\n  rebuilt {c['rebuilt_headline_pct']:.2f}% | versions: {cells}"
              f"\n  unreported-crash ratio {c['underreporting_ratio']['matched']:.3f} / "
              f"{c['underreporting_ratio']['not_matched']:.3f} | verdict: {c['verdict']}")
    f = results["fatal"]
    print("\nFewer fatal crashes: " + ", ".join(
        f"{v['benchmark']}: {v['reduction_pct']:.1f}% [{v['range_low_pct']:.1f} to {v['range_high_pct']:.1f}] "
        f"from {v['waymo_count']} crashes" for v in f["versions"]) + f" | verdict: {f['verdict']}")
    s = results["street_matching"]
    print(f"\n{s['county']}: {s['rate_all_areas']:.3f} injury crashes per million miles across all {s['areas']} areas, "
          f"{s['rate_weighted_by_waymo_miles']:.3f} weighted by Waymo miles ({s['weighted_vs_all_areas']:.2f}x)")


if __name__ == "__main__":
    main()
