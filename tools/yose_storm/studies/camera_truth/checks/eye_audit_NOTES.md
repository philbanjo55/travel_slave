# Audit of the majority webcam labels (chk_cam_a), 24 Dec 2026

Auditor looked at the full-size valley pictures (08, 09, 10, 12 h) of 100 sampled days, blind to the labels.
Nothing under camtruth/ was changed.

## Files here
- draw_sample.py: seed 7 draw. sample_key.csv = date + stratum (kept sealed until my calls were done). blind_list.csv = shuffled dates + file names only.
- my_calls.csv / my_calls_FROZEN_before_join.csv (sha256 fd820a36...): my own calls, written day by day before any join.
  One call (2019-12-02) was revised near -> no while still blind, after the next day's pictures showed the same old snow; noted in its row.
- sample_table.csv: the 100 days, stratum, majority labels and votes, my calls, agree yes / NO, my one-line reason.
- join_report.py + out_join_report.txt, checks.py + out_checks.txt, storm_effect.py + out_storm_effect.txt.

## Sample (usable = no excluded)
yes unanimous 20 of 87, yes 2 votes 20 of 42, near 25 of 191, no with ground cover 25 of 77, no with ground none / patchy 10 of 249.

## Prize agreement by stratum (my call by the brief's definition)
| stratum | n | agree | my yes | my near | my no | photographer happy yes / marginal / no |
|---|---|---|---|---|---|---|
| yes, 3 votes | 20 | 17 | 17 | 3 | 0 | 19 / 1 / 0 |
| yes, 2 votes | 20 | 16 | 16 | 4 | 0 | 11 / 9 / 0 |
| near | 25 | 16 | 4 | 16 | 5 | 2 / 19 / 4 |
| no, ground cover | 25 | 15 | 0 | 10 | 15 | 0 / 4 / 21 |
| no, ground none / patchy | 10 | 10 | 0 | 0 | 10 | 0 / 0 / 10 |

- Precision of majority yes: 33 of 40 (82%; weighted by pool sizes 83%; 95% interval about 68-91%). Every miss is a "near", none a "no".
- Majority yes at least marginal for a photographer: 40 of 40. Fully happy: 30 of 40 (3 votes 19 of 20, 2 votes 11 of 20).
- near that I call yes: 4 of 25 (16%; 2 of them only marginal for a photographer).
- hard negatives (no + ground cover) that I call yes: 0 of 25. Easy negatives: 0 of 10.
- The near / no line is soft on both sides: 10 "no" days I called near, 5 "near" days I called no. Reading my own sub-answers
  mechanically (one thing short = near) removes 4 of my 10 nears in the hard negatives (I was looser than the brief on
  2009-12-14, 2010-11-23, 2021-01-28, 2024-03-04); the yes counts do not move (33 of 40; near -> yes 5 instead of 4).

## trees_am, majority (rows) vs mine (columns)
| | plastered | dusted | bare | cannot tell |
|---|---|---|---|---|
| plastered | 14 | 4 | 0 | 0 |
| dusted | 5 | 32 | 4 | 2 |
| bare | 0 | 1 | 35 | 2 |
(one day labelled na, mine plastered: 2023-03-01, frozen feed until noon.) 81 of 95 agree (85%). Ground: 98 of 100 agree.

## Systematic errors seen
1. yes although the sky never opens by noon: 3 of 40 (2018-03-03, 2019-11-28, 2011-02-16). The labellers' own sky columns say
   overcast / socked at both am and noon on all three. In the whole file 16 of 129 majority-yes days have that pattern
   (7 are in my sample: I found no opening on 3, a thin one on 4: 2008-01-09, 2019-02-09, 2024-03-03, 2015-04-25).
2. yes although the meadow has only a skiff with grass showing: 3 of 40 (2012-02-13, 2025-03-03, 2015-04-25). On the first two
   the majority's own ground label is patchy (3 such yes days in the file: + 2025-03-06).
3. Frost / day-old snow taken as dusted fresh snow: 1 clear case in 40 (2026-12-23: hoar frost on the cottonwoods, green
   conifers, day-old snow), 1 partial (2025-03-03: frost and skiff at 08 only). Thin snow + frost days that I accepted as
   dusted: 2026-01-08, 2026-12-22, 2015-12-15.
4. dusted where I see bare trees: 4 days (trace / remnant snow, wet snow not sticking, frost) against 1 the other way.
   plastered vs dusted swaps go both ways (4 and 5): no bias.
5. Trees and sky not at the same time: the brief does not ask for it, and several yes days pass on "trees white at 08-09 in
   murk" + "sky opens at 12 when the trees are dark" (2017-02-27, 2025-03-15, part of 2023-01-15; and 2015-12-11 in near).
   This is where "yes by the brief" (33) and "photographer fully happy" (30) part.
6. Not an error, a definition point: 38 of 129 yes days are cloudless, mist-free mornings by the labellers' own columns
   (bluebird after the storm, sometimes day 2 or 3 with snow still on shaded trees: 2008-12-18, -27, -28, 2023-03-02).
   They meet the brief ("open sky") and are good pictures, but they are "clear after a storm", not a clearing storm.
7. Old snow taken for fresh is rare inside yes (1 of 40). It is common at the near / no line (old pack + bare trees + blue
   sky labelled near: 2008-02-26, 2008-02-27, 2016-02-04, 2017-01-06, 2019-02-22), which does not touch the yes count.
8. Noon tile deciding a morning call: 33 of 129 yes days have a closed sky_am, so the opening is the 12 h tile; in my sample
   those were mostly right (2011-02-19, 2023-03-01, 2019-02-09). No sign that 15 h pictures were used.

## What it means for "71 of 115 storms had at least one prize = yes morning"
(out_storm_effect.txt) 44 of the 71 yes-storms rest on a single yes day (13 of them a 2-vote yes); 33 of the 44 non-yes storms
hold 64 near days. Applying the audited rates per day (yes 3 votes 0.85, yes 2 votes 0.80, near 0.16, no 0):
- losses alone: 71 -> about 63; gains from near days: about +10; net about 73-74 of 115.
- With the sampling error of the four rates: 90% range about 67 to 85 (the near -> yes rate, 4 of 25, drives the width).
- With the stricter "photographer fully happy" judgement: about 69 (range about 64 to 81).
- Direct check on the 55 storms my sample touches, swapping in my calls for the sampled days only: 3 go yes -> not
  (S034, S049, S072), 2 go not -> yes (S052, S068).
So 71 is about right: not too high; if anything a few low. Honest statement: somewhere between about 65 and 80 of 115,
best guess 70-74. Errors within a storm are treated as independent, which they are not quite.
