# Shooting order per stop (Phil, 24 Dec 2026)

Rules he gave on the Moulton barns: priority first (the starred shot), fewest lens and film-back changes, and never leave
footprints where a later frame looks. "do that for every stop now".

- `solve.py`: reads `shots_all.json` (every stop's shots: stand spot, saved heading / tilt / lens / orientation / eye height,
  `frame_more` extra framings, star) and, per place with 2+ shots, tries every order. Hard rule: a shot whose stand spot
  lies on the ground inside another shot's frame (within 400 m; real ground heights from `elev.json` when present, else
  flat) comes after it, unless it stands on a hard surface (bridge deck, boardwalk, platform, parking lot, road: by name,
  or a code in `hard.json`). Cost: 50 per place the starred shot is pushed back (so it leads unless footprints forbid),
  1 per lens change, 0.7 per film-back swap, metres walked / 100 plus metres climbed / 10, starting from the stop's own
  pin (`pins.json`). The framings inside a shot are sequenced with look-ahead; the starred shot opens with its main
  framing. It reproduces the hand-made Moulton order exactly.
- `apply.py` (Tetons) / `apply_yosemite.py`: write the note text and the two updates (`stop_sun_pairs.position` on the
  real trip and its practice copies by stop name; the SHOOTING ORDER block at the top of the real stops' `info`,
  replacing an older block).
- `stop_order_test.ts`: the app's full-screen arrows follow the stop's own list (`shotTour.ts` `stopOrder`).
- Inputs are made per trip in a work folder (`shots_all.json` from the query in the README of the session notes,
  `elev.json` / `pins.json` from the terrarium elevation tiles); they are not kept here.

Limits: stand spots only (not the path walked between them); trees and what the surface really is are not known to
it (hard surfaces go by the shot's name); the Teton run had no ground heights (flat).
