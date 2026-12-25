# Shooting order per stop (Phil, 24 Dec 2026)

Rules he gave on the Moulton barns: priority first (the starred shot), fewest lens and film-back changes, and never leave
footprints where a later frame looks. "do that for every stop now".

- `solve.py`: reads `shots_all.json` (every stop's shots: stand spot, saved heading / tilt / lens / orientation / eye height,
  `frame_more` extra framings, star) and, per place with 2+ shots, tries every order: a shot whose stand spot lies on the
  ground inside another shot's frame (flat ground, within 400 m) must come after it; cost = 1 per lens change, 0.7 per
  film-back swap, metres walked / 300, 3 per place the starred shot is pushed back. It reproduces the hand-made Moulton
  order exactly. Unframed shots aim at their subject with no lens.
- `apply.py`: writes the note text and the two updates (`stop_sun_pairs.position` on the real trip and its practice
  copies by stop name; the SHOOTING ORDER block at the top of the real stops' `info`).
- `stop_order_test.ts`: the app's full-screen arrows follow the stop's own list (`shotTour.ts` `stopOrder`).

Limits: flat ground (a rim or a drop is not known to it), stand spots only (not the path walked between them).
