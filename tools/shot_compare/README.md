# Shot compare page (Phil, 24 Dec 2026)

"I need you to make a visualizer that compares the location/framing/inspiration photos so I can make the informed decision myself."
Page for the Moulton barns stop: https://claude.ai/artifact/SXpvVsFMgfr3g9iVTS8cH6 (private; picks saved in its db, collection `picks/<code>` {choice keep|merge|remove, target} + `picks/_note`).

- `page.src.html` + `build_page.py`: the page. `data.json` (not kept here) = the stop's shots from `scout_vantages` (stand spot in local metres, saved heading / tilt / lens / orientation / eye height / ideal time), the survey's buildings near them (`terrain_house_tiles`), and the map box. Beside the page: `map.jpg` (the close-up box's ground picture, darkened), `p_<code>.jpg` (each shot's reference photo), `r_<code>.jpg` / `ri_<code>.jpg` (3D view cropped to the film box, in one common light / at the shot's saved ideal time).
- 3D views: the app's own page driven as `tools/sun3d/yosemite/rv_yo.js` does, with the saved framing (`S3D.view`), lens object (portrait swaps fw / fh), eye height and the terrain picks of `services/terrain.ts`; crop to the frame box the page reports.
- Tabs: Spots (map, view wedges, group by distance), Look-alikes (every pair ranked: frame overlap x barn size ratio), Side by side (3D, overlay slider, photos, numbers), Picks.

To make it for another stop: same queries with that stop's id, same build.
