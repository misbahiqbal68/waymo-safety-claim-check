# Checking a Waymo safety claim against Waymo's own data

A city council member wants to repeat Waymo's claim of **"82% fewer injury crashes than human drivers"** in a debate. This project rebuilds that number and two related claims from Waymo's published crash data, tests how much each depends on Waymo's assumptions, and turns the result into a one-page briefing memo on what's safe to say.

![One-page briefing memo](output/memo.png)

## Results

Each claim compares Waymo's crash rate with a human benchmark. Waymo adjusts that benchmark in two ways: it adds an estimate of minor crashes never reported to police, and it weights the human rate toward the streets Waymo drives most. Turning each adjustment on and off gives four versions of every claim.

| Claim | Both adjustments | No unreported crashes | No street matching | Neither | Verdict |
|---|---|---|---|---|---|
| 82% fewer injury crashes | 82% | 74% | 78% | 69% | Depends on the method |
| 93% fewer pedestrian injury crashes | 93% | 89% | 91% | 87% | Solid |
| Rear-end injury crashes cut in half | 48% | 24% | 38% | 10% (range includes 0) | Don't say it yet |
| Fewer fatal crashes (2 crashes) | 79% | n/a | 73% (range includes 0) | n/a | Don't say it yet |

The verdicts follow the mission's rules: **Don't say it yet** if any version's 95% range includes no difference; **Depends on the method** if every version shows fewer crashes but they sit more than 10 points apart; **Solid** otherwise.

### What moves the number
- **Unreported crashes** moves it most, by 8 to 9 points. Adding them raises the human rate by about 1.46 times, matching the 32% under-reporting correction Waymo cites (1 / 0.68 = 1.47).
- **Street matching** moves it by 4 to 5 points. In San Francisco, the human injury-crash rate weighted by Waymo's miles is 3.56 per million miles, against 2.77 across all 134 map areas (1.29 times). Waymo drives most where humans crash more often.

## How it was checked
- The 82% headline was rebuilt by hand: 183 crashes ÷ 271.329 million miles = 0.674 per million miles; ÷ 3.774 for humans = 0.179; 1 − 0.179 = 82%.
- 11 tests check row counts (1,804 and 19,032, as the mission states), the rebuilt headlines, the unreported-crash ratio, every verdict, and two area rates recalculated by hand.
- Every number in the memo is generated from `output/results.json`; none are typed in.

## Limits
- This tests Waymo's numbers against Waymo's own benchmark. It doesn't build an independent human benchmark.
- The fatal-crash comparison rests on two crashes, and the pedestrian one on seven, so their ranges are wide.
- The street-matching test uses San Francisco only.
- The recommended wording in the memo is a draft for the analyst to replace with their own.

## Run it
Needs Python 3.11 or later.
```
pip install pandas pytest
python download_data.py    # about 2.4 MB, checked against known checksums
python analysis.py
python make_memo.py        # writes output/memo.html; print it to PDF
pytest
```

## Credits
Built for the Handshake mission *Verify a Waymo Safety Claim*. Data: [Waymo Safety Impact Data Hub](https://waymo.com/safety/impact), through June 2026. The data files aren't included here; `download_data.py` fetches them from Waymo. Built with help from Claude Code.
