# Yosemite Valley webcams: research for the 3-7 Mar 2027 trip

Done 9 Dec 2026 (UTC ~01:50). Read only. Centre: 37.745, -119.59.

## Limits on this research

This session's network allows only a few of the camera hosts. Fetches **worked** for `www.nps.gov`, `usgs-nims-images.s3.amazonaws.com`, `services1.arcgis.com` (the NPS camera list), `i.ytimg.com` and GitHub. These hosts were **refused by the proxy** (HTTP 403 on CONNECT), so their images could not be tested here: `yosemite.org`, `pixelcaster.com`, `cdn.pixelcaster.com`, `cs1.pixelcaster.com`, `www.travelyosemite.com`, `www.yosemite.com`, `cameras.alertcalifornia.org`, `www.alertcalifornia.org`, `www.alertwildfire.org`, `hpwren.ucsd.edu`, `cwwp2.dot.ca.gov`, `phenocam.nau.edu`, `developer.nps.gov`, `www.wunderground.com`, `www.tenayalodge.com`, `www.evergreenlodge.com`, `www.youtube.com`, `arc.lib.montana.edu`, `web.archive.org`.

Where an image could not be fetched, the address comes from:
- the live NPS pages (fetched),
- the NPS GIS layer `YOSE_Webcams` (fetched),
- the code of other projects that pull these cameras every minute (GitHub: `Codorono/Web` YosemiteWebCams.htm, `disquisitioner/11ty-dqcom` webcams.json, `lucastweather`, `GWUvision/AMOSEast` cams_update.csv, `glance-led-dev` parks-live),
- the ALERTCalifornia camera list (`Sqrl34/RTE-UCSD-Project` alert_california_cameras.json, ~2025),
- web search summaries.

**Retest each one once the hosts are allowed.**

## Ranked: "are the Valley walls / peaks clear right now"

| # | Camera | Owner | Direct still image | Host | View | Fetch from here |
|---|---|---|---|---|---|---|
| 1 | **High Sierra (Sentinel Dome)** | Yosemite Conservancy (run by Pixelcaster) | `https://pixelcaster.com/yosemite/webcams/sentinel.jpg` (newer copy: `https://cdn.pixelcaster.com/public.pixelcaster.com/snapshots/yosemite-sentinel/latest.jpg`) | pixelcaster.com / cdn.pixelcaster.com | Looks NE/E from ~2,470 m: Half Dome, Clouds Rest, Tenaya Canyon, North Dome, high country / Cathedral Range on the horizon | NO (host blocked) |
| 2 | **El Capitan (Turtleback Dome)** | Yosemite Conservancy (Pixelcaster) | `https://pixelcaster.com/yosemite/webcams/turtleback.jpg` (still). Since Feb 2023 also an HD live stream (no stream id found) | pixelcaster.com | Looks E up the Valley from the dome by the Wawona Tunnel: El Capitan left, Cathedral Rocks right, Half Dome in the distance | NO (host blocked) |
| 3 | **Half Dome (Ahwahnee Meadow)** | Yosemite Conservancy (Pixelcaster) | `https://pixelcaster.com/yosemite/webcams/ahwahnee2.jpg` | pixelcaster.com | From the Valley floor east of Yosemite Village, looks ESE / up at Half Dome; Glacier Point / Royal Arches walls | NO (host blocked) |
| 4 | **Yosemite Falls** | Yosemite Conservancy (Pixelcaster) | `https://pixelcaster.com/yosemite/webcams/yosfalls.jpg` (older pages: `https://cs1.pixelcaster.com/live/yosemite/yosfalls.jpg`; CDN form `https://cdn.pixelcaster.com/public.pixelcaster.com/snapshots/yosemite-yosfalls/latest.jpg`) | pixelcaster.com, cs1.pixelcaster.com, cdn.pixelcaster.com | From the Valley floor, looks N at Upper Yosemite Fall and the north rim (~2,000 m), with the sky above it | NO (host blocked) |
| 5 | Yosemite West 1 / 2 (fire PTZ) | ALERTCalifornia (UC San Diego) | `https://cameras.alertcalifornia.org/public-camera-data/Axis-YosemiteWest/latest-frame.jpg`, `.../Axis-YosemiteWest2/latest-frame.jpg` | cameras.alertcalifornia.org | 37.657, -119.7725 (~1,800 m, Henness Ridge, 19 km SW). The cameras pan around, so only some frames face NE toward the rim / high country | NO (host blocked) |
| 6 | Turtleback Dome & Air Quality | NPS Air Resources Division | `https://www.nps.gov/featurecontent/ard/webcams/images/yoselarge.jpg` (3840x2160); small: `.../images/yose.jpg` (640x360) | www.nps.gov | 37.7133, -119.7061, ~1,600 m. Looks **WEST**, away from the Valley, down the Merced / Wawona Road ridges: sky and the western horizon only. No walls or peaks | **YES**: 3,245,346 B (large), 173,485 B (small); Last-Modified 01:45:30 UTC, about a 15-min cycle |
| 7 | High-country fire cameras within ~50 km | ALERTCalifornia | `https://cameras.alertcalifornia.org/public-camera-data/<id>/latest-frame.jpg`. Ids and km from the Valley: Axis-YosemiteLakes 32, Axis-CherryLake 39, Axis-MiamiPeak1/2 39, Axis-Bullion/2 45, Axis-Edith/2 47, Axis-Buckhorn 48, Axis-Deadwood/2 49, Axis-GreeleyHill/2 49, Axis-JuneMountain2 47, Axis-MammothMtn1/2 51 | cameras.alertcalifornia.org | Foothill ridges W / S of the park, and Mammoth / June on the east side. The Sierra crest is at best on the far horizon; not the Valley walls | NO (host blocked) |
| 8 | Badger Pass Ski Area | Yosemite Hospitality (Aramark), via Pixelcaster | `https://pixelcaster.com/aramark/yosemite-ski.jpg` | pixelcaster.com | Ski slope at ~2,200 m on Glacier Point Rd, 37.6626, -119.6637. Ski-area sky only; no Valley peaks | NO (host blocked) |
| 9 | Merced River at Happy Isles | USGS (on the NPS page) | `https://usgs-nims-images.s3.amazonaws.com/overlay/CA_Merced_River_at_Happy_Isles_Bridge_Yosemite/CA_Merced_River_at_Happy_Isles_Bridge_Yosemite_newest.jpg` | usgs-nims-images.s3.amazonaws.com | River and trees at Happy Isles bridge (37.7325, -119.5586). **No sky, no walls**: useless for peaks | **YES**: 306,591 B, 1920x1080, prints "Tuesday, Dec 8, 2026 17:00:01 PST"; Last-Modified 01:00:13 UTC (hourly or less) |
| - | Tuolumne Meadows Store | Yosemite Hospitality | `https://pixelcaster.com/aramark/tuolumne.jpg` | pixelcaster.com | Fairview Dome. **Summer only (about Jun-Sep): off in March** | NO |
| - | Tenaya at Yosemite (Fish Camp) | Tenaya Lodge, listed by yosemite.com | not found (page `yosemite.com/plan-your-trip/yosemite-webcams/tenaya-lodge-at-yosemite-webcam/`) | ? | Over the lodge roof toward Fish Camp forest, ~40 km S. No Valley peaks | not tested |
| - | Big Creek Meadow (Fish Camp area) | listed by yosemite.com | not found | ? | Meadow, no Valley peaks | not tested |
| - | Caltrans road cameras (SR 41 / 49 Oakhurst, SR 120, US 395 Lee Vining / Conway) | Caltrans | from the district lists `https://cwwp2.dot.ca.gov/data/d10/cctv/cctvStatusD10.json` (Mariposa / Tuolumne), `/d06/` (Madera), `/d09/` (Mono) | cwwp2.dot.ca.gov | Road surfaces in towns well outside the Valley. No camera found at El Portal / Crane Flat / Tioga Pass in winter | NO (host blocked) |
| - | PhenoCam `ahwahnee` / `turtleback` | NPS ARD via PhenoCam (NAU) | `https://phenocam.nau.edu/data/latest/ahwahnee.jpg` | phenocam.nau.edu | Old NPS ARD camera; most likely no longer updated | NO (host blocked) |

### Nothing found for

- a 24/7 YouTube live stream of the Valley (so no `i.ytimg.com` still),
- Glacier Point, Wawona, Foresta, El Portal, Yosemite West (other than ALERTCalifornia), Evergreen Lodge or Rush Creek,
- a Weather Underground / personal cam near the Valley,
- HPWREN near Yosemite (HPWREN covers San Diego and Southern CA).

A third-party page says the Conservancy feed has cycled a "Wawona Dome" and a "Glacier Point" slot. Not confirmed.

## Details per camera

### 1. High Sierra: Sentinel Dome (Yosemite Conservancy)
- Page: https://yosemite.org/webcams/high-sierra/ (NPS lists it too: https://www.nps.gov/yose/learn/photosmultimedia/webcams.htm)
- Image: `https://pixelcaster.com/yosemite/webcams/sentinel.jpg`. Pixelcaster's newer CDN form is `https://cdn.pixelcaster.com/public.pixelcaster.com/snapshots/yosemite-sentinel/latest.jpg`; someone's script pulls it every minute.
- Position (NPS GIS layer `YOSE_Webcams`): 37.72312, -119.58417 = the top of Sentinel Dome, about 2,476 m (8,122 ft; NPS: "about 8,000 feet").
- Looks NE / E: Half Dome face-on, Clouds Rest, Tenaya Canyon, North Dome / Basket Dome, and the Cathedral Range / Tuolumne high country behind.
- Shows "the big walls" from above. It is above most valley fog and inversions, so it tells you whether the domes and the high country are in cloud.
- Updates: about every minute (the still is overwritten).
- Printed time: not checked (host blocked). Older Conservancy stills carried a caption bar; verify.
- Winter: the Conservancy says the high cameras near Sentinel and Turtleback Domes are hard to reach in winter, and snow sometimes covers this camera. Expect outages after storms.
- Older pictures were 1024x576 (AMOS archive).

### 2. El Capitan: Turtleback Dome (Yosemite Conservancy)
- Page: https://yosemite.org/webcams/el-capitan/
- Image: `https://pixelcaster.com/yosemite/webcams/turtleback.jpg`. Two third-party lists label this still "El Capitan" / "El Capitan View".
- New HD live stream since 28 Feb 2023: "first live-streaming video camera above the Valley floor". Stream address not found (page blocked).
- NPS text: "Located on a dome near the Wawona Tunnel, this webcam provides a nice view of Yosemite Valley."
- Position: the NPS GIS point is 37.73121, -119.63824 (Valley floor near Bridalveil Meadow). That does not match "a dome near the Wawona Tunnel", so the real site is most likely Turtleback Dome, about 37.714, -119.704, ~1,600 m. **Verify.**
- Looks E up the Valley, the classic Tunnel-View line: El Capitan left, Cathedral Rocks / Bridalveil right, Half Dome and Clouds Rest in the distance, Sentinel Rock.
- **The best single frame for "are the walls out"**: El Cap, Cathedral Rocks and Half Dome all in one picture.
- Updates: still about every minute; stream live.
- Printed time: not checked. Winter: see #1.

### 3. Half Dome: Ahwahnee Meadow (Yosemite Conservancy)
- Page: https://yosemite.org/webcams/half-dome/
- Image: `https://pixelcaster.com/yosemite/webcams/ahwahnee2.jpg` (older pictures 1296x960). An NPCA article mentions a 2012 "hi-def" version.
- NPS: "view of Yosemite Valley from just east of Yosemite Village", "live streamed from Ahwahnee Meadow looking upward".
- Position: the NPS GIS layer and AMOS both give 37.7453, -119.5333. That is about 4 km east of Ahwahnee Meadow (~37.7465, -119.579, ~1,210 m), so one of them is off. **Verify.**
- Looks ESE / up at Half Dome's face, with Glacier Point / Washington Column walls. On the Valley floor, so valley fog / inversions can hide it while the rim is clear.
- Updates: about every minute. Up all year.

### 4. Yosemite Falls (Yosemite Conservancy)
- Page: https://yosemite.org/webcams/yosemite-falls/
- Image: `https://pixelcaster.com/yosemite/webcams/yosfalls.jpg` (older pictures 1280x720). Older pages used `https://cs1.pixelcaster.com/live/yosemite/yosfalls.jpg`.
- Position (NPS GIS): 37.75489, -119.59738, Valley floor, ~1,220 m.
- Looks N at Upper and Lower Yosemite Fall and the north rim (Yosemite Point ~2,000 m), with the sky above the north wall.
- Good for "is the north rim in cloud". Does not show Half Dome or El Cap.
- Updates: about every minute. Up all year.

### 5. Yosemite West 1 / 2 (ALERTCalifornia fire PTZ)
- Pages: https://cameras.alertcalifornia.org/?id=Axis-YosemiteWest and `?id=Axis-YosemiteWest2`
- Images: `https://cameras.alertcalifornia.org/public-camera-data/Axis-YosemiteWest/latest-frame.jpg` and `.../Axis-YosemiteWest2/latest-frame.jpg`. A small `latest-thumb.jpg` also exists.
- Position: 37.657, -119.7725, ~1,800-1,900 m (Yosemite West / Henness Ridge), 19 km SW of the Valley.
- Pan-tilt-zoom fire cameras (the list marked #2 as "patrol" = rotating): which way a given frame faces changes.
- Northeast frames should show the Valley rim / Half Dome / Clouds Rest area in the distance; the Valley floor is out of sight.
- Updates: about every minute. Prints time: ALERTCalifornia frames normally carry a time overlay; verify.
- Terms: ALERTCalifornia (UC San Diego) data are public; attribution expected; check their terms page.
- Up all year (fire-season network, runs all year).

### 6. Turtleback Dome & Air Quality (NPS ARD)
- Pages: https://www.nps.gov/media/webcam/view.htm?id=81B464EA-1DD8-B71B-0B367470E91A4A7F and https://www.nps.gov/subjects/air/webcams.htm?site=yose
- Images: `https://www.nps.gov/featurecontent/ard/webcams/images/yoselarge.jpg` (3840x2160, 3.2 MB) and `.../images/yose.jpg` (640x360, 173 KB).
- **Fetched OK** (CloudFront, `last-modified` header present).
- Position: AirNow site 060430003, 37.713299, -119.7061, ~1,600 m.
- NPS: "shows the view to the west from near Yosemite Valley". The 9 Dec 01:45 UTC frame was a sunset over the western ridges: no Valley walls.
- Use: a sky / cloud-deck check to the west (storms come from the W / SW) and valley haze, not peaks.
- No printed time (checked: no overlay). Use Last-Modified. Image about every 15 min (page reloads every 60 s).
- Status: Active. Public domain (NPS).

### 7. Other ALERTCalifornia cameras within ~50 km
- Positions in WGS84, from the list's Web Mercator:
  - Yosemite Lakes 37.807, -119.942 (Tuolumne Co., 32 km W)
  - Cherry Lake Rd 37.852, -120.007
  - Miami Peak 1/2 37.419, -119.746 (S, above Mariposa / Oakhurst)
  - Mt Bullion 1/2 37.533, -120.028
  - Edith Hill 1/2 37.748, -120.121
  - Buckhorn Peak 37.664, -120.124
  - Deadwood Mtn 1/2 37.314, -119.687 (Bass Lake)
  - Greeley Hill 1/2 37.740, -120.151
  - June Mountain 2 37.748, -119.060 (east side)
  - Mammoth Mtn 1/2 37.631, -119.033 (east side, 51 km)
- None of these sits in or above the Valley. Use them only as regional cloud context.
- The Crane Flat Lookout camera (an older listing on skimountaineer.com) was not in the ~2025 ALERTCalifornia list: probably gone.

### 8-9. Badger Pass and Happy Isles
- Badger Pass: NPS id 81B46503-1DD8-B71B-0BABF33689031F0B, image `https://pixelcaster.com/aramark/yosemite-ski.jpg`.
- Happy Isles: NPS id 81B46521-1DD8-B71B-0BB6424139EC91BE, image fetched OK. River view only; prints its time in the corner (PST).
- Both are on the NPS page but show no peaks.

### Off in March
- Tuolumne Meadows Store: NPS id 81B46511-1DD8-B71B-0BF4530A57767712 shows NPS's "inactive webcam" picture; "In service approximately June through September".

## Terms of use (as stated)
- **Yosemite Conservancy** cameras (#1-4): NPS pages say "This webcam image is provided courtesy of Yosemite Conservancy. For permission to feature Yosemite Conservancy webcams, fill out our webcam usage agreement." The 2023 press release: media may use images with attribution.
  - Phil has permission. Keep the credit "Yosemite Conservancy" and file the usage agreement if not done.
  - The pictures are served by Pixelcaster (pixelcaster.com, the Conservancy's camera contractor since 1998).
- **NPS ARD** (#6): US government, public domain.
- **USGS** (#9): public domain.
- **ALERTCalifornia**: UC San Diego public camera data; attribution "ALERTCalifornia / UC San Diego". Check the site's terms before automated hourly pulls.
- **Yosemite Hospitality / Aramark** (Badger, Tuolumne): served through Pixelcaster; no terms seen (page blocked).

## Hosts to allow

Needed for the useful cameras:
- `pixelcaster.com` (Conservancy stills: sentinel, turtleback, ahwahnee2, yosfalls; Aramark: yosemite-ski, tuolumne)
- `cdn.pixelcaster.com` (newer snapshot CDN `/public.pixelcaster.com/snapshots/yosemite-*/latest.jpg`)
- `cs1.pixelcaster.com` (older Yosemite Falls address)
- `cameras.alertcalifornia.org` (Yosemite West and other fire cameras)
- `www.nps.gov` (already reachable: Turtleback AQ)

Optional / context:
- `usgs-nims-images.s3.amazonaws.com` (already reachable)
- `yosemite.org` (camera pages, to find the El Capitan HD stream address and check the newest still names)
- `www.travelyosemite.com`, `www.yosemite.com` (pages listing cameras)
- `cwwp2.dot.ca.gov` (Caltrans lists and images)
- `phenocam.nau.edu`

## Next steps once hosts are allowed
1. Fetch the four pixelcaster stills and the CDN `latest.jpg` forms. Check size, Last-Modified and whether a time is printed; check a still changes after 10 min.
2. Open `yosemite.org/webcams/el-capitan/` and find the HD stream's snapshot address. Pixelcaster may give a `snapshots/yosemite-<name>/latest.jpg` for it too.
3. Confirm the real positions of the El Capitan and Half Dome cameras (the NPS GIS points look off) from the pictures and a skyline fit, as was done for the Teton cameras.
4. Fetch the Yosemite West 1/2 frames a few times to see which way they face and how often they point at the Valley.
