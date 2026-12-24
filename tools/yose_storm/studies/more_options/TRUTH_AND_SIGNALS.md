# Yosemite snowstorm watcher: more truth and more signals

Written 24 Dec 2026 from the session container. Every probe (URL and what it answered) is in
`probes_truth.txt` in this folder. Tags: **PROBED** = I called it and it answered as described;
**DOCS** = read in documentation or a search result, not called; **UNSURE** = my belief, not checked.

Valley floor 37.745 N, 119.59 W, about 1,200 m. "Prize" = first clear morning with fresh snow on the
floor and trees.

---

## 0. The short version

1. **Past camera pictures exist for every storm that matters, back to 2007.** Three independent
   archives, all reachable from here with no login:
   - **halfdome.net** keeps one full-day time-lapse movie per Conservancy camera per day since
     January 2007 (Half Dome from Ahwahnee Meadow, El Capitan from Turtleback, Sentinel Dome;
     Yosemite Falls since Dec 2012, Badger Pass since 2013).
   - **PhenoCam "ahwahnee"** keeps hourly stills (06:00 to 19:00) of the Ahwahnee Meadow camera,
     28 Aug 2008 to 20 Jul 2022.
   - **NPS air-quality archive** keeps the Turtleback Dome camera every 15 minutes (5 min in the
     early years), 18 Oct 2005 to today, 6,917 days.
2. On a rough re-make of the station truth (149 prize days, winters 2000-01 to 2025-26), **113 of the
   113 since January 2007 have at least one camera archive** (PROBED per day; list in
   `proxy_prize_days_camera_coverage.csv`).
3. The pictures already contradict the station truth on days I opened: 4 Mar 2024 09:33 is overcast
   with bare trees (station rule would call it a prize); 2 Mar 2023 and 20 Feb 2026 are textbook
   prize mornings; on 1 and 2 Mar 2023 the valley station sent nothing at all.

---

## 1. Camera and stream history (section 5 of the brief, done first)

| # | Source | What it shows | First date / last | Images a day | URL pattern for a past date | Size | Past date PROBED | Verdict |
|---|---|---|---|---|---|---|---|---|
| C1 | **halfdome.net daily movies** (private site that re-packages the Conservancy cameras) | Whole day as a time-lapse. Ahwahnee Meadow = valley floor, trees, Half Dome, sky | Jan 2007 to yesterday (Ahwahnee, Turtleback "inspiration_pt", Sentinel Dome "glacier_point"); Yosemite Falls from Dec 2012; Badger Pass from Feb 2013; three-camera combo at least 2023+ | 2007-2016: ~1,130 frames; Dec 2016-2021: ~1,116; 2022-Nov 2023: ~228; Dec 2023+: 643 (one per ~2.2 min over 24 h) | `https://halfdome.net/moviefiles/<dir>/<yyyy>/<prefix>_<yyyy>_<mm>_<dd>.mp4` with dir/prefix `ahwahnee_meadow/ahw`, `yosfalls/falls`, `inspiration_pt/tb`, `glacier_point/gp`, `badgerpass/bp`, `tim3lapse/YosTim3Lapse` | 480x360, ~8 MB (2007-16); 1280x720, 26-28 MB (2017-21), 4-12 MB (2022-23), 20-55 MB (2024+) | **PROBED**: 16 Dec 2008, 27 Feb 2011, 1-12 Feb 2019 (6 Feb missing on every camera), 23 Feb-6 Mar 2023, 1-6 Mar 2024, 12-17 Mar 2025, 17-22 Feb 2026 all present; four movies downloaded and frames opened | Best single source. A missing day answers HTTP 200 with an 867-byte HTML page: test the content type. Frames before 2017 print the time and the valley's temperature, humidity and pressure in the picture; Dec 2023+ print the clock; 2022-Nov 2023 have no clock (time = frame position). It is one person's site: go gently (I spaced calls 0.2 s) and consider asking the owner before a bulk pull |
| C2 | **PhenoCam "ahwahnee"** (phenocam.nau.edu, the Conservancy's Ahwahnee Meadow camera, archived by NAU for the Park Service) | Valley floor, meadow, trees, Half Dome, sky | 2008-08-28 to 2022-07-20, 4,692 days | 14 (hourly 06:00-19:00 PST) | Day page `https://phenocam.nau.edu/webcam/browse/ahwahnee/YYYY/MM/DD/`; image `https://phenocam.nau.edu/data/archive/ahwahnee/YYYY/MM/ahwahnee_YYYY_MM_DD_HHMMSS.jpg`; day list `https://phenocam.nau.edu/api/middayimages/ahwahnee/?format=json` | 1296x960, ~140 KB | **PROBED**: 6 Feb 2019 09:00 downloaded and opened: fresh snow on floor and trees, sun breaking through cloud | Exact hour, fixed names, no video work. Winters covered 90-100% except 2008-09 (71%), 2011-12 (18%), 2021-22 (76%). Day list saved in `phenocam_ahwahnee_days.txt` |
| C3 | **NPS air-quality webcam archive** (Turtleback Dome, 1,605 m, looks south-west down the Merced canyon, away from the valley) | Sky state, snow on trees and ground at 1,600 m, how far down the canyon the snow reaches | 2005-10-18 to today, 6,917 days | 281-284 (2005-10), 48 (2011), 51-64 (2019-23), 96 (2024+) | Days: `GET https://www.nps.gov/airwebcams/api/GetAvailableDays/yose?<yyyymmddhhmm>`; a day's list: `POST https://www.nps.gov/airwebcams/api/Search/Execute` (JSON: LocationCode = yose AND ImageCreateDate = m/d/yyyy; the page's own call, script in `awc.py`); picture: `https://www.nps.gov/airwebcams/GetAsset/<AssetID>/proxy/hires` or `/thumbmedium.jpg` | ~1000 px wide, 25-140 KB; thumb 100 px, 1-2 KB | **PROBED**: 20 Nov 2005, 15 Dec 2008, 27 Feb 2011, 5-6 Feb 2019, 1-2 Mar 2023, 3-4 Mar 2024, 14-15 Mar 2025, 19-20 Feb 2026 (2 Mar 2023 09:00 = cloudless, everything white; 4 Mar 2024 = high overcast; 6 Feb 2019 = blank grey, lens in cloud or iced) | Official, longest, each picture carries the sun's height and "day / night". Winter (Nov-Apr) coverage 95-100% in 13 of 21 winters, 76-89% in five (2012-13, 2015-16 to 2018-19), none in 2006-07, 55% in 2020-21, 71% in 2021-22; single storm days can be blank (22 Jan 2010, 13 Dec 2015, 21 Jan 2017 had no images). Day list saved in `awc_yose_available_days.txt` |
| C4 | PhenoCam "turtleback" | Same camera as C3 | 2005-10-27 to 2019-03-26, 3,592 days | hourly-ish | `https://phenocam.nau.edu/data/archive/turtleback/...` | - | PROBED (list only) | Second copy of C3, fixed file names |
| C5 | **Yosemite Conservancy / Pixelcaster** (the cameras this project saves since 8 Dec 2026) | 5 cameras: halfdome, yosfalls, turtleback, sentinel, wawona | Live only, plus **yesterday's** time-lapse | Movie: 2,865 frames (one per ~30 s), 2304x1296 | Config `https://pixelcaster.com/live/yosemite/yosemite-<cam>.json`; yesterday's movie `https://cdn.pixelcaster.com/public.pixelcaster.com/videos/yosemite-<cam>/latest.mp4` (replaced about 04:00 PT); still `.../snapshots/yosemite-<cam>/latest_1920x.jpg` | 33 MB a movie | **PROBED**: only "latest" exists; three dated names I tried answered 404; the downloaded movie showed 22 Dec 2026, snow on the valley floor | No public past days. Worth saving `latest.mp4` once a day from now (5 cameras, ~165 MB a day, or keep 3 frames each). Live stream host cs9.pixelcaster.com needs allowing; the config shows no rewind (DVR) for these cameras (UNSURE) |
| C6 | ALERTCalifornia | Yosemite West 1 and 2 (19 km), Signal Peak, Yosemite Lakes, Cherry Lake Rd, Miami Peak | Last 12 hours only | 1 a minute (12 h), 1 per 10 s (30 min) | List `https://cameras.alertcalifornia.org/public-camera-data/<id>/1min/12-hour.json`, frames `.../<path from the list>`; names carry a random suffix | - | **PROBED**: 12-hour list answered (721 frames); a 2024 frame name answered 404 | No public history. Long archive is held by UC San Diego for partners (UNSURE). Forward saving only |
| C7 | Windy webcams (re-hosts the Conservancy cameras, e.g. id 1548444134 El Capitan) | Current and "last daylight" picture | Day / month / year / lifetime loops exist in Windy's player (DOCS) | Coarse beyond 24 h (about one a day for a month; UNSURE) | `https://imgproxy.windy.com/_/full/plain/current/<id>/original.jpg`, `.../daylight/...` | 140-465 KB | **PROBED**: current and daylight answered; player host webcams.windy.com and node.windy.com are refused here; api.windy.com answers 403 without a key | Cannot give "8 to 10 AM on a past date". Low value |
| C8 | FAA weather cameras | None in the valley (UNSURE which is nearest) | Current plus a few hours (DOCS) | - | site only | - | **PROBED**: page loads; its API answers 401, api host refused | Not usable |
| C9 | Wayback Machine snapshots of the Conservancy stills | Random moments | 2010s+ (UNSURE) | sparse | `web.archive.org/web/<ts>/pixelcaster.com/yosemite/webcams/ahwahnee2.jpg` | - | needs allowing: web.archive.org, archive.org | Low value now that C1-C3 exist |
| C10 | YouTube / explore.org | The Conservancy streams are not on YouTube (Pixelcaster HLS); a YouTube live stream rewinds 12 h at most (DOCS) | - | - | - | - | not reachable, not needed | No |
| C11 | PhenoCam "sequoia1" (Mariposa Grove, 2,000 m) | A sequoia, some sky | 2023-09-12 to 2026-08-26 | 2-3, with winter gaps | as C2 | - | **PROBED**: 3 images on 4 Mar 2024, none on 15 Mar 2025 or 20 Feb 2026 | Too sparse |
| C12 | Montana State "NPS Webcams Database", skimountaineer, Weather Underground, Weather Channel | Catalogue pages, no stored pictures (MSU PROBED; the rest UNSURE or refused) | - | - | - | - | - | No |

How the three good ones fit together (all PROBED):

| Storm | Valley floor (Ahwahnee) | Turtleback (NPS) |
|---|---|---|
| Feb 2019 train | PhenoCam hourly every day; halfdome.net movies except 6 Feb | 62-64 images a day, some blank in cloud |
| 23 Feb - 6 Mar 2023 | halfdome.net every day (PhenoCam ended Jul 2022) | 51 a day |
| 2-4 Mar 2024 | halfdome.net every day, clock printed | 96 a day |
| 13-15 Mar 2025 | halfdome.net every day | 95-96 a day |
| 18-20 Feb 2026 | halfdome.net every day | 95-96 a day |

---

## 2. Everything else, one row per source

Weakness key: **clear** = clear vs merely dry; **floor** = snow on the valley floor; **trees** = snow on trees;
**level** = rain / snow line; **closed** = park or road closures; **melt** = how long the snow lasts.

### 2a. Cloud / clear-sky truth

| Source | Provider | Measures | Years | Step | Access | Reachable here | Size for this use | Fixes | Reliability in the valley | Effort |
|---|---|---|---|---|---|---|---|---|---|---|
| **USCRN Yosemite Village 12 W** (really Crane Flat, 20 km west, 2,018 m) | NOAA NCEI | Measured sunshine (W/m2), temperature, precipitation, surface temperature, wetness | Sep 2007 - today | hourly (5-min files also exist, DOCS) | `https://www.ncei.noaa.gov/pub/data/uscrn/products/hourly02/<yyyy>/CRNH0203-<yyyy>-CA_Yosemite_Village_12_W.txt` | **PROBED** yes | 2 MB a year | clear | Good as a number for "sun at 8-11 AM": 2 Mar 2023 read 356 / 555 W/m2 at 9 / 10 AM (clear), 4 Mar 2024 182 / 359 (overcast, as the camera shows), 6 Feb 2019 284 / 317 (broken). It sits on the rim, so valley fog below it is not seen | small |
| GOES-West cloud mask (ABI-L2-ACMC) | NOAA on AWS | Clear / cloud per 2 km pixel | GOES-17: 27 Aug 2018 - 10 Jan 2023; GOES-18: 11 May 2022 - today; GOES-16 (east, slanted view): 19 Apr 2017 - Apr 2025; GOES-19 from Oct 2024 | 5 min (12 files an hour) | `https://noaa-goes17.s3.amazonaws.com/ABI-L2-ACMC/<yyyy>/<doy>/<hh>/...nc`, same for goes18 / goes16 / goes19; list with `?list-type=2&prefix=` | **PROBED** yes: one file 0.4 MB (2018-21), 3.3 MB (2024); whole file in 0.5 s; pixel row 439, col 1968 on the GOES-West grid (script `goes_px.py`) | ~1 MB a morning | clear | Mixed. **Every morning of Feb 2019 read "cloud", including cloudless ones** (snow taken for cloud, on GOES-17 and GOES-16); from Mar 2019 clear snowy mornings read clear (13 of 14 tested). A 2 km pixel cannot see fog on the valley floor. No GOES-15 on AWS (bucket refuses) so nothing before 2017 | medium |
| GOES visible / multi-band images (CMIPC, MCMIPC) | NOAA on AWS | The picture itself, 0.5-2 km | as above (CMIPC GOES-16 from Feb 2017) | 5 min | same buckets | **PROBED** yes (list): MCMIPC 64 MB a file, CMIPC 2-74 MB a band | large | clear | A snow / cloud test from the 1.6 micron band would beat the mask in Feb 2019, at real cost | large |
| Sentinel-2 | ESA via Element84 | 10 m picture with a per-pixel class (snow, cloud, shadow) | Jun 2015 - today | every 5 days, 2-3 days with both orbits; pass at 18:54 UTC = 10:54 AM PST | `https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a&bbox=-119.66,37.71,-119.53,37.76&datetime=...`; pictures are open files on sentinel-cogs S3 | **PROBED** yes: scenes on 6 Feb 2019 (cloud 10%, snow 38% of tile) and 2 Mar 2023 (cloud 9%, snow 50%); none clear on 4 Mar 2024, 15 Mar 2025, 20 Feb 2026 | a few MB per window read | clear, floor, melt | Sees the valley floor itself; shadows of the walls are deep in winter. Hits about 1 day in 3-5 | medium |
| Landsat 5/7/8/9 | USGS | 30 m picture | 1982 - today | 8-16 days | STAC search works; the files sit in a pay-to-read bucket | **PROBED**: search yes, files need AWS payment | - | floor, clear | Too rare | no |
| MODIS / VIIRS daily snow cover and cloud (MOD10A1, MYD10A1, VNP10A1) | NASA | 500 m snow fraction, cloud flag | 2000 - today | daily, about 10:30 AM and 1:30 PM | Earthdata (login) or GIBS / Worldview pictures (no login) | **needs allowing**: gibs.earthdata.nasa.gov, wvs.earthdata.nasa.gov, cmr.earthdata.nasa.gov | small through Worldview snapshots | clear, floor (weakly) | A 500 m pixel straddles the walls; confuses snow and cloud (DOCS). The only cloud picture for 2000-2005 | medium |
| Open-Meteo "satellite radiation" API | Open-Meteo | - | - | hourly | `satellite-api.open-meteo.com/v1/archive` | **PROBED**: answers, but **there is no satellite data for North America**: the default answer is identical to the ERA5 archive, and the satellite model returns nulls | - | none | It is a weather model here, not an observation | no |
| ERA5 / ERA5-Land cloud, snow depth, freezing level | ECMWF via Open-Meteo | Model analysis, 9-25 km | 1940 - today | hourly | `archive-api.open-meteo.com/v1/archive?...&hourly=cloud_cover,snow_depth` | **PROBED** yes (freezing_level_height returns nulls) | tiny | clear (weak) | Cell is 25 km wide; it said 2.2 m of snow "in the valley" in Feb 2019. Cloud agreed with the cameras on the days I looked, as a first guess only | small |
| HRRR analysis (cloud layers, snow depth, 0 C height, visibility) | NOAA on AWS | 3 km model analysis | 30 Jul 2014 - today | hourly | `https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.<yyyymmdd>/conus/hrrr.t<hh>z.wrfsfcf00.grib2` + `.idx` for byte ranges | **PROBED** yes (index read: TCDC, LCDC, SNOD, HGT 0C isotherm present) | ~1 MB a field | clear, level | Model, 3 km: valley not resolved. Needs a GRIB reader | medium |
| RTMA / URMA | NOAA on AWS | 2.5 km analysis of temperature, cloud | RTMA from 19 Mar 2013, URMA from 28 Jan 2014 | hourly | `noaa-rtma-pds`, `noaa-urma-pds` | **PROBED** yes (list) | - | level (temperature) | As HRRR | medium |
| CDEC sunshine sensors (Gin Flat 2000+, Tuolumne 2000+, Ostrander 2004+, White Wolf 2007+, Crane Flat and Wawona 2013+, **Yosemite Valley YYV since 23 Aug 2026**) | CA DWR | W/m2 | see left | hourly | `https://cdec.water.ca.gov/dynamicapp/req/CSVDataServlet?Stations=GIN&SensorNums=26&dur_code=H&Start=..&End=..` (End must be the next day) | **PROBED** yes | tiny | clear | **Poor on the mornings that matter: the sensors sit under fresh snow.** 20 Feb 2026 (blue sky on camera): White Wolf 0, Gin Flat 27-84, Tuolumne 6-87; Ostrander read properly. The new valley sensor will be worth having from now | small |
| ISCCP / CERES | NOAA / NASA | 10-100 km cloud | 1983+ | 3-hourly | S3 bucket answers (ISCCP) | **PROBED** list only | - | - | Far too coarse | no |

### 2b. Snow on the ground

| Source | Provider | Measures | Years | Step | Access | Reachable here | Fixes | Reliability | Effort |
|---|---|---|---|---|---|---|---|---|---|
| **CDEC YYV, Yosemite Valley** (3,998 ft) | Merced Irrigation District via CDEC | Air temperature, tipping-bucket precipitation; humidity since Apr 2023 | Dec 1998 - today | hourly (15-min since 2013) | `.../CSVDataServlet?Stations=YYV&SensorNums=4&dur_code=H&...` (4 = temp, 16 = rain gauge) | **PROBED** yes: 5 Feb 2019 valley 28-30 F all day while 0.9 in fell | level, floor | The only hourly record on the floor for all 26 winters: "was it below 33 F while it precipitated" answers rain or snow at the floor. An unheated tipping bucket under-reads in snow (UNSURE how much) | small |
| GHCN-Daily Yosemite Park HQ USC00049855 | NOAA | Snowfall, depth, precipitation | 1906 - today | daily | `https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/USC00049855.csv` or NCEI access API | **PROBED** yes | (the current truth) | Snowfall present on only **61%** of Nov-Apr days since 2000, and 10-36% in winters 2017-18 to 2021-22; depth 0 on 4 Mar 2024 and 15 Mar 2025 right after snow; nothing on 1-2 Mar 2023 | - |
| Hetch Hetchy USC00043939 (1,180 m, 29 km) | NOAA | same | 1910 - today | daily | same | **PROBED** | floor (stand-in) | 90% complete (gap 2010-13) | - |
| Cherry Valley Dam USC00041697 (1,452 m, 38 km) | NOAA | same | 1955 - today | daily | same | **PROBED** | floor (second stand-in) | 91% complete (gap 2012-13) | small |
| South Entrance USC00048380 (1,538 m, 26 km) | NOAA | same | 1941 - today | daily | same | **PROBED** | floor | 58%; thin 2014-2022 | small |
| Tuolumne Meadows RS USC00049063 (2,650 m) | NOAA | same | 2012 - today | daily | same | **PROBED** | - | 30%; too high | no |
| Other GHCN within 40 km (29 stations, list in `ghcn_within40km.txt`) | NOAA | CoCoRaHS near Mariposa / Oakhurst 2008+, old stations ending by 2011 | - | daily | same | **PROBED** | - | Foothills (750-1,300 m): tells how low the snow got | small |
| CDEC snow pillows: Gin Flat GIN 7,050 ft (depth 2000+, water 1985+), Ostrander STR 8,200 ft, Tuolumne TUM, White Wolf WHW, Tenaya TNY, Dana DAN | CA DWR / NPS | Snow depth, water content, temperature | see left | hourly + daily | CSV servlet, sensors 18 (depth), 3 (water) | **PROBED** yes (Gin Flat depth 40 -> 87 in, 1-7 Feb 2019) | storm size | Rim and high country, not the floor | small |
| IEM "CA_DCP" stations in the valley: YYVC1, Happy Isles AHIC1 (2010-2024), Pohono POHC1, Tenaya Creek TENC1 (2023+), Peregoy Meadows PGMC1, Badger Pass BPWC1 (2023+), Foresta XOEC1 (2018-2024), Henness Ridge HRDC1 (2022+) | Iowa State (from NOAA HADS) | Temperature, precipitation, some snow depth (UNSURE which) | mostly Dec 2010+ | hourly | `https://mesonet.agron.iastate.edu/geojson/network/CA_DCP.geojson` then IEM download pages | **PROBED** (station list) | level | Extra points between 1,200 and 2,200 m | medium |
| SNODAS daily snow depth grid | NOAA NOHRSC | 1 km modelled depth | Oct 2003 - today | daily | NSIDC G02158 (whole US file, ~20-30 MB a day, DOCS) | **needs allowing**: noaadata.apps.nsidc.org, www.nohrsc.noaa.gov | floor, melt | 1 km model fed by few stations; weak in a 1 km wide valley (UNSURE) | medium |
| SNOTEL / snow courses | NRCS | - | - | - | wcc.sc.egov.usda.gov | **needs allowing**; California's pillows are on CDEC anyway | - | - | no |
| CoCoRaHS | volunteers | daily snow | 2008+ | daily | in GHCN already; data.cocorahs.org refused | via GHCN | level (foothills) | - | small |
| Synoptic / MesoWest, WRCC RAWS | - | RAWS hourly | - | - | token (Synoptic); hosts refused | **needs allowing** + token | - | The RAWS near the park are on CDEC (WWN Wawona, CFL Crane Flat, WHW) | no |
| KMPI Mariposa airport | - | - | - | - | IEM | **PROBED**: no data returned | - | Does not report | no |

### 2c. Snow level and freezing level

| Source | Provider | Measures | Years | Step | Access | Reachable here | Reliability | Effort |
|---|---|---|---|---|---|---|---|---|
| **Valley thermometer during precipitation** (CDEC YYV, row above) | - | Rain or snow at 1,200 m, directly | 1998+ | hourly | - | **PROBED** | The answer at the one height that matters | small |
| Snow-level radars: **New Exchequer Dam (on the Merced River itself, the closest)**, Pine Flat, Colfax, Shasta and others | NOAA PSL with CA DWR | Height of the melting layer overhead | about 2009+ (UNSURE per site) | 10 min to hourly | PSL archive: `RadarFMCW/BrightBand/<site>/<year>/<day>` (DOCS) | **needs allowing**: psl.noaa.gov, downloads.psl.noaa.gov | Measured, upstream of the valley by ~60 km; only reports while it precipitates | medium |
| Oakland / Reno / Vandenberg balloon soundings | via Iowa State | Height of 0 C | 1970s+ (PROBED 1975, 1999, 2019; some launches missing) | twice a day | `https://mesonet.agron.iastate.edu/json/raob.py?ts=YYYYMMDDHHMM&station=KOAK` | **PROBED** yes | 250 km upwind, twice a day: a regional number | small |
| CNRFC freezing-level product, CW3E pages | NOAA / Scripps | forecast and observed freezing level | recent | - | - | **needs allowing**: www.cnrfc.noaa.gov, cw3e.ucsd.edu | - | - |
| HRRR 0 C height; ERA5 temperature aloft | model | - | 2014+ / 1940+ | hourly | above | **PROBED** (HRRR index); Open-Meteo freezing level returned nulls | model | medium |
| Chain-control height on the approach roads | Caltrans | Where chains started | now only | - | below | - | A proxy for how low it stuck | - |

### 2d. Closures and chain controls

| Source | What exists | History? | Reachable here |
|---|---|---|---|
| Caltrans chain-control feed | `https://cwwp2.dot.ca.gov/data/d10/cc/ccStatusD10.json` (District 10 = SR-120 and SR-140; District 6 = SR-41). 18 points on SR-120 / 140 incl. "Yosemite Park Boundary" (4,757 ft), "Midpines" (2,595 ft), "Crane Flat Rd closure gate" | **Current status only**, but each point carries the time of its last change (e.g. Midpines last changed 19 Feb 2026 23:23). No archive in the feed | **PROBED** yes (D10); D6 answered 500; lane-closure feed and site root reset the connection |
| Caltrans lane closures (LCS), PeMS, roads.dot.ca.gov | planned closures; PeMS needs an account (DOCS) | LCS current; PeMS has history behind a login | reset / **needs allowing** |
| NPS Yosemite conditions page and news releases | `www.nps.gov/yose/planyourvisit/conditions.htm`, `.../learn/news/newsreleases.htm` | Conditions = now only. News list is built by script; no structured closure history found | **PROBED** pages load |
| NPS alerts API | developer.nps.gov, needs a free key | current alerts only (DOCS) | **needs allowing** + key |
| Wayback copies of the conditions page | sparse snapshots | yes, sparse | **needs allowing**: web.archive.org |
| The valley station's own silence | Days with no report at HQ cluster on closures (1-2 Mar 2023) | indirect | have it |
| @YosemiteNPS on X, the recorded road line | - | not reachable | no |

### 2e. Forecast-side signals with long archives

| Source | What | Years | Access | Reachable here | Use |
|---|---|---|---|---|---|
| **NWS watches and warnings for the valley** (Iowa State VTEC archive) | Every Winter Storm Watch / Warning / Advisory with start, end and the issuing product | Nov 2005 - today | By point (follows zone changes): `https://mesonet.agron.iastate.edu/json/vtec_events_bypoint.py?lat=37.745&lon=-119.59&sdate=2005-01-01&edate=2026-12-31`. By zone: `.../json/vtec_events_byugc.py?ugc=CAZ324&sdate=...&edate=...` | **PROBED** yes: 1,043 events, 170 watches, 181 warnings, 133 advisories | See the table below |
| The warning text itself | Forecaster's amounts by height, e.g. 13 Feb 2026: "1 to 2 feet down to 4,000 feet" | 2005+ | `https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=WSWHNX&sdate=YYYY-MM-DD&edate=YYYY-MM-DD&limit=9&fmt=text` | **PROBED** yes | A human snow-level and amount call for the valley's height, readable by rule or by Claude |
| Area Forecast Discussions (Hanford) | Forecaster reasoning, snow levels | 2005+ (17 Dec 2005 PROBED) | same with `pil=AFDHNX`; list `.../api/1/nws/afos/list.json?cccc=KHNX&pil=AFDHNX&date=YYYY-MM-DD` | **PROBED** yes | Lead-time and confidence wording |
| WPC winter outlooks | Probability of 4 / 8 / 12 in | - | www.wpc.ncep.noaa.gov | **needs allowing** | - |
| CW3E atmospheric-river scale archive | AR landfall strength | - | cw3e.ucsd.edu | **needs allowing** | - |
| CPC 6-10 day outlook archive | wet / cold odds | - | www.cpc.ncep.noaa.gov | **PROBED**: host answers, archive folder 403 | low |
| MJO index (CPC), PNA | large-scale state | 1978+ | `https://www.cpc.ncep.noaa.gov/products/precip/CWlink/daily_mjo_index/proj_norm_order.ascii` | **PROBED** yes (MJO); the PNA address I tried was 404 | Weak for a single valley |

Watches and warnings covering the valley, per winter (PROBED):

| Winters | Zone | Watches | Warnings | Advisories |
|---|---|---|---|---|
| 2005-06 to 2017-18 (13) | CAZ096, one zone from Yosemite to Kings Canyon, all heights | 3 to 20 a winter | 3 to 20 | 0 to 14 |
| 2018-19 to 2020-21 | CAZ096 then CAZ192 (from spring 2019) | 14, 8, 7 | 15, 8, 4 | 16, 6, 11 |
| 2021-22 to 2025-26 | **CAZ324 "Yosemite Valley"** (its own zone; CAZ323 is the park outside the valley) | 2, 5, 3, 2, 1 | 1, 8, 4, 1, 1 | 4, 1, 5, 2, 0 |

In the valley's own zone the warnings line up with the storms the owner named: watch issued 110 h
before 2 Mar 2024 (warning 86 h), 58 h before 12 Mar 2025 (warning 34 h), 58 h before 16 Feb 2026
(warning 34 h). Median watch lead in that zone is about 57 h. Before 2019 a warning meant "somewhere
in the Sierra between Yosemite and Kings Canyon", so the count says little about the valley floor;
the text's "down to N feet" line is what carries the valley information in those years.

### 2f. Other records of "it snowed, then it cleared"

| Source | Idea | Reachable here | Verdict |
|---|---|---|---|
| Wikimedia Commons dated, geotagged photos | Count snowy photos per day | **PROBED**: API answered 429 (rate limit) on the first call; not retried | Few photos a day; cameras make it unnecessary |
| Flickr, iNaturalist | same | **needs allowing** (Flickr also needs a key) | same |
| Badger Pass ski area | Movie archive on halfdome.net (2013+); IEM station BPWC1 (2023+) | **PROBED** | Shows the rim (2,200 m) |
| Ansel Adams Gallery / Conservancy blogs | prose | not looked at | low |

---

## 3. Ranking: what would most improve the prize definition or the calls

| Rank | Source | Why | Cost |
|---|---|---|---|
| 1 | **Camera pictures at 8-10 AM** (C2 PhenoCam 2008-22, C1 halfdome.net 2007+, C3 NPS 2005+) | Replaces "dry" with seen sky, and "3 in at the gauge" with seen snow on floor and trees. Covers every prize day since 2007 | ~150 prize days + the storm days around them: a few hundred pictures to fetch and label |
| 2 | **Valley hourly temperature + precipitation** (CDEC YYV, 1998+) | Rain or snow at the floor, hour by hour, all 26 winters; fills the valley station's gaps; says when it stopped | 26 small downloads |
| 3 | **Measured morning sun** (USCRN Crane Flat, 2007+), checked against the pictures; GOES mask from Mar 2019 as a second vote | A number for "clear" on every day, not only labelled ones, so near-misses and non-events get a sky too | 20 files of 2 MB; GOES ~1 MB a morning |
| 4 | **NWS watch / warning + its text** (2005+) | Independent human forecast with lead time; candidate second trigger or confirmation, valley-specific since late 2021 | one JSON (saved) + ~400 short texts |
| 5 | **Save from now on**: Conservancy `latest.mp4` daily, Caltrans chain-control status every 15 min, the new YYV sunshine sensor | Builds the closure history that exists nowhere, and a full-day picture record | add to the existing camera job |
| 6 | Sentinel-2 valley-floor class on pass days | Independent check of floor snow and clear sky at 10:54 AM | medium |
| 7 | Snow-level radar at New Exchequer; SNODAS; MODIS | Only after the hosts are allowed | medium |

### First steps for the top five

1. **Pictures.** Take the watcher's prize-day list and each storm's last day and next two days. For
   2008-08 to 2022-07 fetch `ahwahnee_YYYY_MM_DD_08/09/10*.jpg` from PhenoCam (names from the day
   page). Otherwise download the halfdome.net Ahwahnee movie and cut the frames at 8, 9 and 10 AM
   (`ffmpeg -vf select=eq(n\,K)`, K = frames x hour / 24 for 2024+; check the printed clock). Add the
   NPS 9 AM picture. Have each labelled: sky (clear / broken / overcast / in cloud), snow on floor,
   snow on trees, fog. Start with the ~37 prize days of the ensemble winters.
2. **Valley hours.** `https://cdec.water.ca.gov/dynamicapp/req/CSVDataServlet?Stations=YYV&SensorNums=4,16&dur_code=H&Start=1998-11-01&End=1999-05-01`, one call a winter. Mark hours with rain-gauge rise and temperature at or below 33 F. Compare with the HQ snow reports on days both exist.
3. **Sun.** Download `CRNH0203-<yyyy>-CA_Yosemite_Village_12_W.txt` for 2007-2026; for each morning
   take measured sun at 8-11 AM over the clear-sky value for that date; test the ratio against the
   labelled pictures from step 1 before trusting it.
4. **Warnings.** The by-point JSON is saved at `pages/iem_vtec_point.json`. For each WS.A / WS.W pull
   the text, read the lowest height named and the amount there, then score against the prize days:
   how many prizes had a watch 2-4 days ahead, how many watches had no prize.
5. **Savers.** Daily at 05:00 PT fetch the five `latest.mp4`; every 15 min store
   `ccStatusD10.json` (and D06 when it answers) rows for SR-120 / 140 / 41.

---

## 4. Hosts that need allowing (each tried once, none worked around)

For camera history: `web.archive.org`, `archive.org`, `cs9.pixelcaster.com`, `webcams.windy.com`, `node.windy.com`.
For snow and snow level: `psl.noaa.gov`, `downloads.psl.noaa.gov`, `noaadata.apps.nsidc.org`, `www.nohrsc.noaa.gov`, `www.cnrfc.noaa.gov`, `cw3e.ucsd.edu`, `wcc.sc.egov.usda.gov`.
For satellite pictures: `gibs.earthdata.nasa.gov`, `wvs.earthdata.nasa.gov`, `cmr.earthdata.nasa.gov`.
Others: `www.wpc.ncep.noaa.gov`, `api.synopticdata.com` (also a token), `mesowest.utah.edu`, `raws.dri.edu`, `roads.dot.ca.gov`, `pems.dot.ca.gov` (also a login), `developer.nps.gov` (also a key), `api.weathercams.faa.gov`, `www.flickr.com`, `api.inaturalist.org`, `data.cocorahs.org`, `webarchive.library.unt.edu`, `www.skimountaineer.com`, `www.yosemite.org` (yosemite.org works), `npgallery.nps.gov` (not needed).

Refused by the site, not by this network: Windy API (key), FAA camera API (401), Wikimedia API (429),
CPC archive folder (403), Landsat files (pay to read), GOES-15 and NEXRAD buckets (403).

---

## 5. Surprises

1. A hobby site (halfdome.net) holds 20 years of daily movies of the Conservancy cameras, and the
   Conservancy's own Ahwahnee camera was archived hourly by a university phenology network. Neither
   is linked from the Conservancy's webcam pages.
2. Open-Meteo's "satellite" API has no satellite over North America; what it returned for the valley
   is the ERA5 model, digit for digit.
3. The GOES cloud mask called every February 2019 morning cloudy, clear ones included.
4. Mountain sunshine sensors are buried on exactly the mornings that matter (White Wolf read 0 W/m2
   under a blue sky on 20 Feb 2026). The climate-network station at Crane Flat and Ostrander read properly.
5. The valley station is weaker than assumed: snowfall reported on 61% of winter days since 2000 and
   10-36% in five recent winters; depth 0 the morning after 7 in of snow (4 Mar 2024).
6. Old webcam frames (2007-2016) print the valley's temperature, humidity and pressure in the picture.
7. The valley has had its own warning zone only since late 2021; earlier warnings cover the whole
   range, so raw warning counts are not comparable across years.
8. Caltrans' feed has no history, but each chain-control point shows when it last changed.
9. The Conservancy's movie for 22 Dec 2026 shows snow on the valley floor.

## 6. Files in this folder from this task

`TRUTH_AND_SIGNALS.md` (this), `probes_truth.txt` (every probe), `awc_yose_available_days.txt` (NPS archive days),
`phenocam_ahwahnee_days.txt`, `ghcn_within40km.txt`, `proxy_prize_days_camera_coverage.csv`,
`awc.py` (NPS archive query), `goes_px.py` (GOES pixel reader), `probe.sh`,
sample pictures in `img_awc/`, `img_pheno/`, `dl_halfdome/`, `dl_pc/`, saved pages in `pages/`.
The proxy prize list is my own rough re-make of the rule (3 in in two reports at HQ, Hetch Hetchy
when HQ has neither, no precipitation in the next report); it is not the watcher's list.
