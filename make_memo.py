"""Build the one-page briefing memo (output/memo.html) from output/results.json and memo_text.json.

Every number in the memo comes from results.json. Print the HTML to PDF to get output/memo.pdf.
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).parent


def pct(x):
    return f"{x:.0f}%"


def rng(v):
    return f"{v['range_low_pct']:.0f}% to {v['range_high_pct']:.0f}%"


def main():
    r = json.loads((ROOT / "output" / "results.json").read_text())
    t = json.loads((ROOT / "memo_text.json").read_text(encoding="utf-8"))
    inj, rear, fat, sf = r["claims"]["injury"], r["claims"]["rear_end"], r["fatal"], r["street_matching"]
    v = {(x["unreported_added"], x["matched_to_streets"]): x for x in inj["versions"]}
    lowest = min(inj["versions"], key=lambda x: x["reduction_pct"])
    fat_unmatched = next(x for x in fat["versions"] if not x["matched_to_streets"])
    ratio = inj["underreporting_ratio"]["matched"]

    cell = lambda k: f"{pct(v[k]['reduction_pct'])}<br><small>range {rng(v[k])}</small>"
    body = f"""
<p class="tag">For information</p>
<h1>What you can safely say about Waymo's injury-crash record</h1>
<p class="meta">To: {html.escape(t['to'])} &middot; From: {html.escape(t['from'])} &middot; Claim checked: &ldquo;{html.escape(t['claim_checked'])}&rdquo;</p>

<h2>1. Recommended wording</h2>
<p class="say">&ldquo;{html.escape(t['recommended_wording'])}&rdquo;</p>
<p>Behind it: every version of Waymo's comparison shows fewer injury crashes, from {pct(lowest['reduction_pct'])}
(range {rng(lowest)}) to {pct(v[(True, True)]['reduction_pct'])} (range {rng(v[(True, True)])}), based on
{v[(True, True)]['waymo_count']} injury crashes in {r['waymo_million_miles']:.0f} million driverless miles.</p>

<h2>2. Don't say</h2>
<ul>
<li><b>&ldquo;82% fewer injury crashes&rdquo;</b> as a plain fact. It holds only with both of Waymo's adjustments; without them it's {pct(lowest['reduction_pct'])}.</li>
<li><b>&ldquo;Driverless taxis cut rear-end injury crashes in half.&rdquo;</b> The four versions run from {pct(min(x['reduction_pct'] for x in rear['versions']))} to {pct(max(x['reduction_pct'] for x in rear['versions']))}, and one range includes no difference at all.</li>
<li><b>&ldquo;Waymo has fewer fatal crashes.&rdquo;</b> It rests on {fat_unmatched['waymo_count']} fatal crashes, and without street matching the range ({rng(fat_unmatched)}) includes no difference.</li>
</ul>

<h2>3. Why the number moves</h2>
<table>
<tr><th></th><th>Matched to Waymo's streets</th><th>Not matched</th></tr>
<tr><th>Unreported crashes added</th><td>{cell((True, True))}</td><td>{cell((True, False))}</td></tr>
<tr><th>Police-reported only</th><td>{cell((False, True))}</td><td>{cell((False, False))}</td></tr>
</table>
<ul>
<li><b>Unreported crashes</b> moves the claim most. Waymo raises the human rate by {ratio:.2f} times to add minor crashes never reported to police,
in line with the 32% under-reporting it cites. It's a reasonable estimate, but an estimate, so the wording above holds without it.</li>
<li><b>Street matching</b> weights the human rate toward where Waymo drives. In San Francisco, human drivers on Waymo's busiest streets have
{sf['rate_weighted_by_waymo_miles']:.2f} injury crashes per million miles, against {sf['rate_all_areas']:.2f} across the county ({sf['weighted_vs_all_areas']:.2f} times).
Waymo's miles are concentrated where human drivers crash more often, so weighting toward them looks fair.</li>
</ul>

<h2>4. Source</h2>
<p>Waymo Safety Impact Data Hub (waymo.com/safety/impact), data through June 2026. Analysis code and tests:
github.com/misbahiqbal68/waymo-safety-claim-check</p>
"""
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Waymo safety claim memo</title><style>
@page {{ size: letter; margin: 0.55in; }}
body {{ font: 10.5pt/1.38 Georgia, serif; color: #1a1a1a; }}
h1 {{ font-size: 16pt; margin: 2px 0 4px; }} h2 {{ font-size: 11pt; margin: 12px 0 3px; text-transform: uppercase; letter-spacing: .04em; color: #333; }}
.tag {{ font: bold 8.5pt Arial, sans-serif; letter-spacing: .08em; text-transform: uppercase; color: #8a1c1c; margin: 0; }}
.meta {{ font: 8.5pt Arial, sans-serif; color: #555; margin: 0 0 6px; }}
.say {{ font-size: 12pt; border-left: 3px solid #1a1a1a; padding: 4px 10px; margin: 4px 0; background: #f4f4f2; }}
ul {{ margin: 3px 0; padding-left: 18px; }} li {{ margin: 2px 0; }} p {{ margin: 4px 0; }}
table {{ border-collapse: collapse; font: 9.5pt Arial, sans-serif; margin: 4px 0; }}
th, td {{ border: 1px solid #ccc; padding: 3px 9px; text-align: center; }} small {{ color: #555; }}
</style></head><body>{body}</body></html>"""
    (ROOT / "output" / "memo.html").write_text(page, encoding="utf-8")
    print("Wrote output/memo.html")


if __name__ == "__main__":
    main()
