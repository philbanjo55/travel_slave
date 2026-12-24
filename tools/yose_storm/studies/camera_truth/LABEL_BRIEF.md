# Labelling brief: what did Yosemite Valley look like that morning?

You label webcam contact sheets of Yosemite Valley. You work alone; other labellers do the same job separately and you must not look at
their output (never open the `labels/` folder except to write your own file) or at `days.csv`, `trips.csv`, `index.csv`, `blind_key.csv`,
`sheets/`, `img/`, `README.md` (they say which day each sheet is and why it was picked). Days were picked for many different reasons,
including a random control set: assume nothing about a day; label only what the pictures show.

## The pictures
- `/tmp/claude-0/s/812067163339/scratchpad/camtruth/sheets_blind/<CODE>.jpg`: one day. A row of up to 7 tiles in time order, each with a
  caption "source HHMM" (local standard time). The first five are the VALLEY FLOOR camera (Ahwahnee Meadow: a meadow in front, a band of
  trees, the cliff of Royal Arches / Washington Column on the left and Half Dome in the middle) at about 08, 09, 10, 12 and 15 h
  (captions start `phenocam` or `halfdome`: both are that same camera). The last two are `turtleback` at about 09 and 12 h: a different
  camera at 1,600 m looking away from the valley over forested hills (use it for the sky and as a second opinion on fresh snow on trees
  at that height; it does not show the valley floor).
- A missing tile is blank or says so. A tile captioned FROZEN or dark is not usable.
- When a tile is too small to judge (snow on trees especially), open the full-size picture:
  `/tmp/claude-0/s/812067163339/scratchpad/camtruth/imgb/<CODE>/<source>_<HHMM>.jpg` (list that folder to see the names).
  Do this whenever you are unsure, and always before answering "plastered" or "dusted" for trees.
- Winter sunrise reaches the meadow late: at 08 h the floor is often in shade under a bright sky; that is normal, not cloud.

## What to record, one row per CODE
CSV columns, in this order, with a header row:
`code,usable,sky_am,cliffs_am,ground,trees_am,trees_noon,mist_am,falling_am,sky_noon,prize,best_hour,sure,note`
- `usable`: `yes` if at least one valley-floor tile between 08 and 10 h shows the scene in daylight; `late` if only the 12 / 15 h valley
  tiles do; `no` if no usable valley-floor tile at all (then still fill sky from turtleback if you can, and put `na` elsewhere).
- `sky_am` (the 08-10 h valley tiles together): `clear` (blue or almost), `partly` (sun or blue patches with cloud),
  `overcast` (cloud deck, cliffs still visible), `socked` (cloud or fog hides most of the cliffs), `na`.
- `cliffs_am`: can Half Dome and the cliffs be seen between 08 and 10 h: `yes`, `partly`, `no`, `na`.
- `ground` (the meadow): `none` (bare grass), `patchy` (old or thin snow with grass showing), `cover` (a full white cover),
  `na`. Add `+` after `cover` when it looks freshly fallen (smooth, bright, unmarked, bushes loaded): `cover+`.
- `trees_am`: snow ON the trees between 08 and 10 h: `plastered` (branches clearly white, the tree band reads white or grey-white),
  `dusted` (some white on the branches, trees still mostly dark), `bare` (dark trees), `na`.
- `trees_noon`: the same at the 12 h tile.
- `mist_am`: mist or fog on the valley floor or drifting on the cliffs between 08 and 10 h: `yes` / `no` / `na`.
- `falling_am`: is it visibly snowing or raining in the 08-10 h tiles (streaks, grey veil, drops on the lens): `yes` / `no` / `na`.
- `sky_noon`: as `sky_am`, for the 12 h tile.
- `prize`: would a landscape photographer call this morning the classic "clearing storm" scene: fresh snow on the trees AND on the
  ground, cliffs at least partly visible, and open sky or breaking cloud / sun at some point between 08 and 12 h?
  `yes` (all of it), `near` (one thing short: e.g. snow on the ground and cliffs glowing but trees already bare; or trees plastered but
  the cliffs never show before noon), `no`, `na`.
- `best_hour`: the tile time (08, 09, 10, 12, 15) that looks best for a photograph, or `na`.
- `sure`: `high`, `med`, `low` (your confidence in the row as a whole).
- `note`: up to 12 words, no commas (e.g. `sun breaks 10h trees white till noon`).
Quote nothing; no commas inside fields. One row for every code in your list, in the list's order.

## How to work
Read the sheets in batches of about 10 (Read tool, one call per image; several calls in one message is fine). Write rows as you go:
append to your CSV after every batch (create it with the header first), so that nothing is lost if you stop. Do not write scripts that
guess labels from pixel statistics: look at every sheet yourself. At the end, check your file has one row per code in your list and
report: how many rows, how many `usable` yes / late / no, how many `prize` yes / near / no, and any sheet you could not judge and why.

## Round 2 notes (apply to lists named R2_*)
- A caption time with `~` in front may be off by up to 30 minutes; a time such as 09:26 in the 09:00 place is the picture's real time.
- Some 2011 valley tiles are tiny originals blown up (blurry blocks): use them for the sky and whether the ground is white; answer
  `na` for trees if you cannot tell.
- Many sheets have no valley-floor tile at all (only the two turtleback tiles): `usable` = no, fill the sky fields from turtleback,
  `na` elsewhere.
- Expect many ordinary grey, snowing or socked-in mornings. Label what you see; most days are not the scene.
