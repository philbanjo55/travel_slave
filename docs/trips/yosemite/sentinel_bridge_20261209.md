# Sentinel Bridge stop: shot pins (9 Dec 2026, paused here)

Stop `40278288-2a76-46f5-bc71-425e9359e52c` (S). Three old stops share the Sentinel Bridge lot: the bridge at dusk, the
Cook's Meadow walk, the chapel. Research by a helper (aerial photo with the extent the server really returns, Wikimedia
Commons geotags, NPS pages, photo guides). **These new pins were written to the database on 9 Dec** (before Phil said
he was pausing stop work); the old values are below for undo. Still to do with Phil: look them over, decide the two
merges (same stand spot, two directions), and re-run the drive matrix for the moved stop pins (a call was started and
stopped mid-way on 9 Dec, may or may not have run).

Parking (stop pin): Sentinel Bridge lot, north end of the bridge, west side: 37.74405, -119.58993 (was 37.74343, -119.58973).
The chapel has its own small lot at about 37.7414, -119.5915.

| # | Vantage id | Shot | New stand (confidence) | Old stand | Evidence |
|---|---|---|---|---|---|
| 1 | 947012e9 | Bridge deck, east rail, Half Dome (Adams) | 37.74345, -119.58960 (confirmed) | 37.74343, -119.58973 | Commons geotags on the deck; NPS Cook's Meadow tour stop 8 |
| 2 | 4051ecc9 | South bank west of the bridge, Half Dome mirrored | 37.74330, -119.59035 (estimated) | 37.7432, -119.5905 | aerial photo: open bank at the end of the paved path |
| 3 | 0669a71e | Northside Drive edge, elm in line with Half Dome | 37.74573, -119.59275 (estimated) | 37.7448, -119.5925 | Commons Half Dome photos from that edge; elm 160 m away, long lens |
| 4 | 6998cf40 | Cook's Meadow boardwalk, oaks framing Half Dome | 37.74550, -119.58948 (estimated) | 37.746, -119.593 | NPS blog "A view from Cook's Meadow" |
| 5 | 54dfc7be | Boardwalk, Yosemite Falls | 37.74550, -119.58948 (estimated; researched spot 37.74578, -119.58942 at the bend) | 37.7455, -119.5935 | geometry, falls at 333 deg |
| 6 | b003f23a | South bank, falls reflection | 37.74330, -119.59035 (estimated) | 37.7445, -119.5935 | same spot as 2; the one geotagged reflection photo (37.74417, -119.59083) is likely meadow floodwater |
| 7 | 79a73283 | Chapel lawn, close in, Sentinel Rock | 37.74127, -119.59159 (estimated) | 37.74083, -119.59056 | chapel front at 37.74100, -119.59165 (footpaths, Sygic) |
| 8 | b9d71822 | Behind the chapel, Upper Yosemite Fall | 37.74067, -119.59155 (estimated) | 37.7409, -119.591 | photo guide (whimsysoul.com): walk behind it |
| 9 | 9951eb37 | Across Southside Drive, chapel against the cliffs | 37.74155, -119.59220 (estimated) | 37.7412, -119.5905 | Commons "Yosemite Valley Chapel Far Away" / "From Across The Street" |

Subjects moved too: Cook's Meadow elm `7815be0f` 37.7441, -119.5908 -> 37.74570, -119.59091 (the only lone big tree in
the meadow); Yosemite Valley Chapel `71bdb438` 37.74083, -119.59056 -> 37.74100, -119.59165. Light cache cleared for
these shots.

Suggested merges (Phil to decide): 2 + 6 and 4 + 5 are one stand spot each, looking two ways.

Sources: https://www.nps.gov/places/000/cooks-meadow-tour-looking-into-the-future-stop-8.htm,
https://www.nps.gov/yose/blogs/a-view-from-cooks-meadow.htm,
https://whimsysoul.com/yosemite-photo-spots-instagram-pictures-sunset-sunrise,
https://travel.sygic.com/pl/poi/yosemite-valley-chapel-poi:15108177, Wikimedia Commons geosearch.
Helper work files (session scratchpad, not kept): yosemite/sentinel/. Aerial-photo lesson: USGS exportImage returns a
larger box than asked unless `size` matches the box's degree ratio; ask `f=json` for the real `extent`.
