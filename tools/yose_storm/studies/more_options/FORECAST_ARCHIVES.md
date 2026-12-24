# Past-forecast archives for the Yosemite snowstorm watcher

Written 24 Dec 2026 (UTC). Point of interest: Yosemite Valley floor, 37.75 N, 119.59 W, 1,200 m.

Evidence marks used everywhere below:

- **PROBED** = I saw the data host answer from this machine today (URL and answer are in `probes.txt`).
- **DOCS** = a provider page or a search summary of a provider page says so; I did not see the data.
- **UNSURE** = from memory or from an old / second-hand page; check before relying on it.

Files in this folder that belong to this report (a second agent shares the folder; its files are `probes_truth.txt`, `awc*`, `goes*`, `phenocam*`, `dl_goes/`, `dl_halfdome/`, `img_*`, `pages/`, `notes_raw.md`, `pns_portal.txt`, `ta1901.txt` and the top-level `probe.sh`):

- `FORECAST_ARCHIVES.md` (this file), `probes.txt` (every URL probed and its answer)
- `tigge_summary.txt`, `s2s_summary.txt` (per-centre availability worked out from the ECMWF Data Store constraints files, saved in `dl_tigge/`, `dl_s2s/`)
- `fa/` = my scripts: `wb2_point.py` (one grid point, all 50 members, from the 0.25 degree ECMWF ensemble by range requests), `wb2_refc_point.py` (ECMWF reforecast column), `s3ls.py`, `gcsls.py`, `zmeta.py`, `zcoord.py`, `tds.py`, `probe.sh`, `reach.sh`; `pylib/` = numcodecs + numpy installed with pip for decompression.

---

## 1. The short version

Two sources that were assumed to be queue-only or not public are sitting in a public Google bucket, reachable from this machine with no login and no queue:

1. **The ECMWF 50-member ensemble itself, 0.25 degree, every 00 and 12 UTC run from 1 Jan 2016 to 31 Dec 2024** (WeatherBench 2, `gs://weatherbench2/datasets/ifs_ens/`). This is the same TIGGE data the slow Data Store job is fetching for 2016-2022. One grid point for all 50 members can be read with range requests on the compressed blocks (about 11% of each chunk; tested, real values came back).
2. **ECMWF's 20-year reforecasts** (10 members, twice a week, hindcast years 1996-2021, 6-hour precipitation, daily 850 hPa temperature, 1.5 degree) in the same bucket (`datasets/ifs_extended_range/raw/ifs-ext-reforecast-*`). Adds four winters nobody has stored (1996-97 to 1999-2000) and an independent 10-member ensemble for all twenty reforecast winters.

The largest gain in *new winters* (15 more, Dec 1984 to 2000, 11 members every day) is the old GEFS reforecast version 2, but every host that serves it is refused by this session's network.

---

## 2. Source table

Columns: years / winters (Nov-Mar) | members | runs | precipitation step and furthest lead | 850 hPa temperature or stand-in | grid | access | reachable from here | size for one point, winters only | what it adds beyond what is stored | what would make it unusable.

### 2a. Reachable today, probed

| # | Source (provider) | Years / winters | Members | Runs | Precipitation | 850 hPa T | Grid | Access | Reachable | Size (one point, winters) | Adds | Unusable if |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | **ECMWF ENS in WeatherBench 2, complete store** `ifs_ens/2018-2022-1440x721.zarr` (Google / ECMWF TIGGE) | 1 Jan 2018 - 31 Dec 2022; 4 full winters + 2 halves **PROBED** | 50 perturbed **PROBED** | 00, 12 UTC **PROBED** | `total_precipitation_6hr` every 6 h to 360 h; also cumulative `total_precipitation` and `_24hr` **PROBED** | `temperature` at 500/700/850 every 6 h to 360 h; also `2m_temperature` **PROBED** | 0.25 deg global | zarr v2 over HTTPS, `https://storage.googleapis.com/weatherbench2/datasets/ifs_ens/2018-2022-1440x721.zarr/<var>/<time>.0.<lead>.0.0`; no login, no queue | **yes** (read 50 members for 1 Feb 2019 00 UTC: 6-h precip mean 10.6 mm, T850 mean 0.3 C at +84 h) | transfer about 0.8 GB per 00 UTC run (40 x ~14.5 MB precip + 20 x ~12.5 MB T850); 755 winter runs = about 630 GB transferred, about 10 MB kept; measured 1.8-2.4 s per chunk | 0 new winters, but the 50-member ECMWF ensemble for 2018-2022 **now** instead of from the queue: a second, independent ensemble for five of the GEFS years | chunks are whole-globe: a plain zarr reader would download 130-310 MB per chunk (15 TB in all); only the block range-read in `fa/wb2_point.py` makes it practical. Research / education licence (TIGGE terms, ECMWF must be credited) |
| A2 | **ECMWF ENS in WeatherBench 2, long store** `ifs_ens/2016-2024-1440x721.zarr` | 1 Jan 2016 - 31 Dec 2024; 8 full winters + 2 halves **PROBED** | 50 | 00, 12 UTC | as A1 | as A1 | 0.25 deg | as A1 | **yes** (read 4 Jan 2017 00 UTC +120 h: 6-h precip mean 18 mm, T850 mean +8 C) | as A1; 1,360 winter 00 UTC runs = about 1.1 TB transferred | adds 2016-17, 2017-18 (Jan-Mar 2016 too) and Nov 2022 - Dec 2024 to A1; with A1 it covers the whole TIGGE job (2016-2022) and reaches the stored open data (2023+) | **about 1 chunk in 5 is missing** (written March 2026, looks like an unfinished upload; no sign it is still being filled). In 12 sampled winter runs: 6-h precip present for 31 of 40 leads, recoverable from the cumulative field for 36.5 of 40, 24-h totals for 9.9 of 10 days, T850 within 6 h for 19.6 of 20. Use A1 for 2018-2022 and A2 only outside it |
| A3 | **ECMWF extended-range reforecast (S2S) in WeatherBench 2** `ifs_extended_range/raw/ifs-ext-reforecast-single-level-inst-6h.zarr` + `...pressure-levels-inst-24h.zarr` | reforecast sets made each Mon and Thu, 4 Jan 2016 - 29 Dec 2022 (730 sets, 302 in Nov-Mar), each re-running the same calendar day in the previous 20 years: **start dates 1996-2021**; winters 1996-97 to 2020-21 (25) **PROBED** | 10 perturbed **PROBED** (the control is not in the store) | 00 UTC, Mon + Thu; each hindcast winter is covered by up to 7 model versions on different weekdays | accumulated `total_precipitation` every 6 h to 1,104 h **PROBED** (label says kg m-2, the numbers are metres) | `temperature` at 10 levels incl. 850, once a day (00 UTC) to day 46 **PROBED**; 6-h max / min 2 m temperature also there | 1.5 deg global; the cell used is 37.5 N, 120.0 W | zarr v2 over HTTPS, whole chunks: `.../total_precipitation/<set>.0.<hindcast 0-19>.<0 or 1>.0.0` (20 MB each, 23 leads per chunk), `.../temperature/<set>.0.<hindcast>.0.7.0.0` (14 MB) | **yes** (read the 26 Dec 1996 start, 5 days before the New Year 1997 flood: 10 members, 49-206 mm in 11 days, T850 up to +11 C; 55.8 MB in 1.5 s) | 56.6 MB per start; 302 x 20 = 6,040 winter starts = **342 GB** transferred (about 3 h at the 37 MB/s measured); 30 of 30 sampled starts complete | **4 new winters** (1996-97 to 1999-2000) and an independent 10-member ensemble for the 20 GEFS-reforecast winters, at twice a week per model version | 1.5 deg cell averages foothills, west slope and crest: the 5-inch rule must be re-scaled against truth (quantile mapping), not applied raw. T850 once a day only. Winters 1996-99 have 1-3 model versions (twice a week), not daily starts |
| A4 | ECMWF extended-range real-time ensemble in WeatherBench 2 `ifs-ext-single-level-inst-6h.zarr` | Mon + Thu, 2016-2022 **PROBED** | 50 | 00 UTC twice a week | 6 h to 1,104 h | separate 24-h pressure-level store | 1.5 deg | as A3 | yes (metadata) | not sized | nothing over A1 / A2 | redundant with A1 / A2 at coarser grid |
| A5 | **GEFS v12 reforecast, the weekly 11-member runs** (NOAA, AWS `noaa-gefs-retrospective`) | 2000-2019; 20 winters **PROBED** | c00 + p01-p04 every day; **p05-p10 on Wednesdays only** (checked 14 dates in 2000-2019) **PROBED** | 00 UTC | `apcp_sfc` 3-h and 6-h accumulations to 240 h (`Days:1-10`, 0.25 deg); Wednesday runs continue to 35 days (`Days:10-35`), other days to 16 (`Days:10-16`) **PROBED** | `tmp_pres` has 850 mb every 3 h to 240 h **PROBED**; `tmp_2m` too | 0.25 deg to day 10, 0.5 deg after | `https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast/YYYY/YYYYMMDD00/pNN/Days:1-10/apcp_sfc_YYYYMMDD00_pNN.grib2` (+ `.idx` for byte ranges) | **yes** | about 14 MB per member-run by byte range (5.5 MB precip + 8.3 MB T850); 6 extra members x ~432 winter Wednesdays = about 36 GB | 11 members instead of 5 on one day a week for 20 winters (~432 runs): the only place the reforecast is a real ensemble | weekly only; the strong-call rule on 5 members stays as it is the other six days |
| A6 | GenCast (WeatherBench 2 `gencast/2020-1440x721.zarr`) | calendar 2020 only **PROBED** | 56 samples | 00, 12 UTC | `total_precipitation_12hr`, `_24hr`, 12-h steps to 360 h | 850 hPa every 12 h | 0.25 deg | as A1 (same chunking) | yes (metadata) | as A1 per run | an independent (machine-learning) ensemble for Jan-Mar + Nov-Dec 2020 only | one year; trained on ERA5 so its precipitation is ERA5-like (smooth) |
| A7 | FGN (WeatherBench 2 `fgn/2022-1440x721.zarr`) | calendar 2022 only **PROBED** | 64 samples | 00, 06, 12, 18 UTC | `total_precipitation_6hr`, `_24hr`, 6 h to 360 h | 850 hPa every 6 h | 0.25 deg | as A1 | yes (metadata) | as A1 | independent ML ensemble for 2022 only | one year |
| A8 | NeuralGCM-ENS (WeatherBench 2 `neuralgcm_ens/2020-256x128.zarr`) | 15 Dec 2019 - 16 Jan 2021 **PROBED** | 50 | 00, 12 UTC | **no precipitation variable in the store** **PROBED** | 37 levels, 12 h | 1.4 deg | as A1 | yes (metadata) | - | nothing | no precipitation |
| A9 | FuXi, Aurora, GraphCast, Pangu (WeatherBench 2; NOAA `noaa-oar-mlwp-data`) | 2020 / 2022 (WB2), 2020+ (NOAA) **PROBED** listing | 1 (deterministic) | - | - | - | 0.25 deg | public | yes | - | nothing for an agreement rule | single forecasts, not ensembles |
| A10 | CFS reforecast, 45-day runs (NOAA NCEI THREDDS) | 1999-2011; 12 winters **PROBED** | 1 per run; 3-4 runs a day make a lagged set | up to 4 a day (06 and 18 UTC seen in the one day listed; 19 of 31 days present in Dec 2005) | 6-hourly `flxf` files (PRATE) to 45 days; per-variable yearly tars in `high-priority-subset/time-series-45-day/` (`prate_f`, `t850_f`, `tmp2m_f`) **PROBED** | `t850_f` series **PROBED** | about 1 deg (T126) | `https://www.ncei.noaa.gov/thredds/catalog/model-cfs-allfile-reforecast/...` | **yes** | yearly tars: prate 13 GB, t850 9 GB (whole-globe, no subsetting seen) = about 260 GB | no new winters (inside 2000-2019); a second American model as a lagged ensemble | coarse, lagged members have different leads, CFSv2 is a seasonal model |
| A11 | CFSv2 operational (AWS `noaa-cfs-pds`) | 31 Oct 2018 - now **PROBED** | 4 members x 4 cycles a day | 00, 06, 12, 18 | 6-hourly flux files; daily time series | `time_grib` series | about 1 deg | S3, public | yes | not sized | no new winters | as A10 |
| A12 | NDFD, the forecasters' grids (AWS `noaa-ndfd-pds` 2020+; NCEI THREDDS Jun 2018+) **PROBED** | 2018-06 - now | none (one human forecast) | hourly issuances | `qpf`, `snow` elements exist **PROBED**; lead UNSURE (QPF and snow amount 2-3 days, 12-h PoP and temperatures to day 7, from memory) | none; snow level is not a national element (UNSURE) | 2.5 km CONUS | S3 / THREDDS, public | yes | small (CONUS grib, 220-260 KB per issuance) | no ensemble, no new winters; a human check for 2018+ | no QPF at the 3-8 day leads the rule uses |
| A13 | NWS Hanford forecast discussions (Iowa State IEM text archive, `AFDHNX`) | 2005 - now (0 products before; 4 on 5 Jan 2005) **PROBED** | none | 2-5 a day | words only (snow levels and amounts written out) | words | - | `https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=AFDHNX&sdate=...&edate=...&fmt=text` | **yes** | KB | a human yes / no for 21 winters, incl. 2005-2016 where no big ensemble is stored | free text: needs reading, not a number |
| A14 | Open-Meteo Previous Runs API | deterministic models only, from Jan 2024 **DOCS** | none: ensemble model names are rejected (`Cannot initialize MultiDomains from invalid String value gfs025_ensemble`) **PROBED** | - | previous_day1..7 | yes | point | `previous-runs-api.open-meteo.com` | host answers, but **today's daily request limit is already spent** (429 on this and on `archive-api`) | - | nothing | no ensembles, no history |
| A15 | Open-Meteo open-data bucket (AWS `openmeteo`) | `data_run/` holds only 2026 and ensemble *means*; `data/ncep_gefs025/` holds only precipitation probability **PROBED** | no members kept | - | - | - | - | S3 | yes | - | nothing | members kept 3 days only **DOCS** |

### 2b. Reachable catalogue, data behind the ECMWF Data Store queue (login + 2 queued requests per user; I submitted nothing)

Availability below is worked out from the public constraints files (**PROBED**: `ecds.ecmwf.int`, `object-store.os-api.cci2.ecmwf.int`); member counts are **DOCS / UNSURE** (the member count is not in the constraints file and the TIGGE models page host is refused). Perturbed forecasts, 00 UTC, winter months; full table in `tigge_summary.txt`.

| # | TIGGE centre | Winters with precipitation + T850 to at least 240 h at 00 UTC | Members | Furthest lead (6-h steps) | Other fields | Adds |
|---|---|---|---|---|---|---|
| B1 | **ECMWF** | Oct 2006 - now, no gap months | 50 + control DOCS | 360 h | snowfall water equivalent, 2 m T | winters 2006-07 to 2015-16 (10) are *not* in WeatherBench 2: 51 members for 10 winters that today have only the 5-member reforecast |
| B2 | **NCEP (GEFS)** | Mar 2007 - now, no gap months; 00/06/12/18 | 20 + control (30 + control from Sep 2020) DOCS | 384 h | snowfall from Aug 2008 | winters 2007-08 to 2016-17 (10) with 21 members: the operational American ensemble before the AWS archive starts |
| B3 | **ECCC (Canada)** | Oct 2007 - now; gap months Feb-May, Aug-Sep 2017, Feb-Mar 2018 | 20 + control UNSURE | 384 h | no snowfall field | a third independent ensemble for about 19 winters |
| B4 | UKMO | Oct 2006 - now (gap Aug-Oct 2014) | 23 + control to 2014, fewer later (17 + control UNSURE) | 360 h through 2014, **174 h from 2015**, 246 h in 2026 | snowfall | independent ensemble to 15 days for 2006-07 to 2013-14 only; later runs stop at 7 days |
| B5 | JMA | 00 UTC runs only from 2014 (12 UTC before) | 50 / 26 + control over time DOCS | 264 h | - | 2014+ |
| B6 | CMA | May 2007 - Apr 2025 (gap Oct 2014 - Feb 2015) | 14 + control DOCS (more later UNSURE) | 240 h to 2014, 360 h after | snowfall | weak model in early years |
| B7 | KMA | precipitation from Dec 2009 | 23 + control UNSURE | 240-288 h | - | UM-based until Jul 2022 (correlated with UKMO) |
| B8 | CPTEC | Feb 2008 - Apr 2020 | 14 + control UNSURE | 360 h | snowfall | coarse |
| B9 | BoM, NCMRWF, IMD, DWD, Meteo-France | BoM 2007-2010 and 2020-2025; NCMRWF 2017+; IMD 2020-2025; DWD Mar 2020+ **to 180 h only**; Meteo-France 00 UTC from 2021 **to 48 h** (its other runs to 108 h) | 11-40 UNSURE | see left | - | little: too short a lead or too few winters |

| # | S2S reforecasts on the same Data Store (`s2s-reforecasts`) | Hindcast years | Starts | Members (DOCS / UNSURE) | Precipitation / T850 | Adds |
|---|---|---|---|---|---|---|
| B10 | **ECMWF** | 1995-2026 across model versions dated 2015-01 to 2027-01 (1,413 sets) **PROBED** | Mon + Thu (more often in recent versions UNSURE) | 10 + control DOCS | 6 h to 1,104 h; T850 daily | the same data as A3 plus model versions 2015 and 2023-2026 (hindcast years 1995 and 2022-2025) and the control member; only worth the queue for those extra years |
| B11 | NCEP CFSv2 | 1999-2010, every day **PROBED** | daily | 4 DOCS | 6 h to 1,056 h; T850 daily | as A10 |
| B12 | ECCC | 1995-2020, 704 sets **PROBED** | weekly UNSURE | 4 UNSURE | 6 h to 936 h | few members |
| B13 | CMA, HMCR, CNRM, CPTEC, IAP-CAS | 1994-2024 / 1985-2020 / 1992-2024 / 1999-2018 / 1999-2018, all calendar days **PROBED** | varies | 4-15 UNSURE | 6 h | weak models, few members |
| B14 | UKMO, KMA, JMA, BoM, ISAC-CNR | 1993-2016 / 1991-2022 / 1981-2020 / 1981-2013 / 1981-2020, but only 48-73 calendar days a year (20-30 in Nov-Mar) **PROBED** | 4-6 a month | 3-33 UNSURE | 6 h (BoM 24 h) | too few starts: most storms are never seen at 3-8 days |

All S2S data are on a 1.5 deg grid (UNSURE from memory; the WeatherBench copy is 1.5 deg, PROBED); all share the A3 caveat.

### 2c. Not reachable from here: host refused by this session's network ("needs allowing"), or a login / order

| # | Source (provider) | Years / winters | Members | Runs | Precipitation | 850 hPa T | Grid | Access | Reachable | Adds | Unusable if |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | **GEFS reforecast version 2** (Hamill et al., NOAA PSL) | 1 Dec 1984 - 8 Jan 2020 DOCS; winters 1984-85 to 2019-20 (36) | control + 10 perturbed, each member downloadable (the NERSC form selects members) DOCS | 00 UTC daily DOCS | accumulated precipitation, 3-h to 72 h then 6-h to 384 h UNSURE (paper, from memory) | pressure-level temperature incl. 850 UNSURE; 2 m T | about 1 deg lat-lon files (native ~0.5 deg to day 8, ~0.7 deg after) UNSURE | (a) NERSC form `portal.nersc.gov/project/refcst/v2` (pick dates and members, e-mail when ready, one request at a time) DOCS; (b) anonymous FTP `ftp.cdc.noaa.gov/Projects/Reforecast2` in a 2017 README DOCS, probably now `downloads.psl.noaa.gov/Projects/Reforecast2/` UNSURE; (c) IRI Data Library has at least the ensemble mean DOCS. Not on AWS (the AWS bucket is v12 only) DOCS | **needs allowing**: `psl.noaa.gov`, `downloads.psl.noaa.gov`, `portal.nersc.gov` (all refused) | **15 new winters** (1984-85 to 1999-2000) with 11 members every day, and 11 instead of 5 for 2000-2019 | page calls the model obsolete since Sep 2020: the files may have been taken down; the NERSC route needs a form with an e-mail (Phil's call); 1 deg precipitation is far smoother than the valley |
| C2 | NCEI tape archive of operational GEFS ("HAS") | 1 Jan 2008 - 23 Sep 2020 at 1 deg and 2.5 deg **PROBED** (NCEI product page); online THREDDS holds only May-Sep 2020 **PROBED** | 21 | 00/06/12/18 | 6-hourly to 384 h | in pgrb2a files UNSURE | 1 deg | order form at `www.ncdc.noaa.gov/has/...`, "bulk request" only, no subsetting DOCS | **needs allowing** `www.ncdc.noaa.gov` + an order with an e-mail | same winters as TIGGE NCEP (B2) by another door | whole-globe bulk orders; order form is Phil's call |
| C3 | NCAR Research Data Archive / GDEX: TIGGE copy (ds330.0), GFS 0.25 deg (d084001, 2015+), CFS reforecast (ds094.x) | TIGGE at NCAR listed as 2006-10 to 2015-01 in an older catalogue entry UNSURE; d330003 is cyclone tracks only DOCS | as TIGGE | - | - | - | 0.5 deg | HTTPS / Globus; whether a sign-in is needed is UNSURE | **needs allowing**: `rda.ucar.edu`, `gdex.ucar.edu`, `data.rda.ucar.edu` | if the NCAR TIGGE copy is still served it is B1-B4 for 2006-2014 without the ECMWF queue | may be retired; research-only licence |
| C4 | SubX (IRI Data Library) | reforecasts 1999 to 2014-2016 depending on the page DOCS | 3-11 per model, 7 models (GEFS 11 UNSURE) | weekly | daily totals UNSURE | UNSURE | 1 deg | `iridl.ldeo.columbia.edu/SOURCES/.Models/.SubX/` | **needs allowing** `iridl.ldeo.columbia.edu` | no new winters | weekly starts, daily precipitation only |
| C5 | CNRFC archive (River Forecast Center) | forecast freezing level grids from 15 Jun 2001, QPF grids from 3 Jan 2001 with a gap Jul 2010 - Sep 2011 DOCS | none (one human-adjusted forecast) | 1-4 a day UNSURE | 6-h QPF, about 6 days UNSURE | **forecast freezing level**, the closest thing to a snow-level archive | 4 km | `www.cnrfc.noaa.gov/archive/yyyy/Mmm/netcdffzl/...` DOCS | **needs allowing** `www.cnrfc.noaa.gov` | 25 winters of what the forecasters themselves issued for this basin, incl. freezing level; not an ensemble | leads beyond day 6 absent; one opinion, no agreement count |
| C6 | WPC QPF and winter products | QPF image archive from 1 Apr 2010; days 4-5 and 6-7 are 48-h totals; GRIB history unclear DOCS | none; probabilistic winter products days 1-3 only UNSURE | 2 a day | 48-h totals at days 4-7 | none | 20 km / images | `www.wpc.ncep.noaa.gov/archives/qpf/` | **needs allowing** `www.wpc.ncep.noaa.gov` | little | images, not grids, for most of the record |
| C7 | CW3E (Scripps) atmospheric-river forecast archives, West-WRF ensemble | UNSURE | UNSURE | - | - | - | - | `cw3e.ucsd.edu` | **needs allowing** | unknown | no documented bulk archive found |
| C8 | Canadian ensemble at home: CaSPAr archive; MSC Datamart | CaSPAr: ECCC forecasts at native grid, free of charge, 7-day delay DOCS; years UNSURE (about 2017+) | 20 + control | 00, 12 | 3-6 h | yes | 0.5 / 0.35 deg | `caspar-data.ca` (account) ; `dd.weather.gc.ca`, `hpfx.collab.science.gc.ca` keep recent days only UNSURE | **needs allowing** (all three refused) + account | nothing over TIGGE ECCC (B3) | - |
| C9 | UK Met Office MOGREPS-G | AWS bucket `met-office-global-ensemble-model-data` is a **30-day rolling** archive DOCS | 18 UNSURE | 4 a day | to 198 h (246 h from Jan 2026) DOCS | - | 20 km | S3 (reachable host family); CEDA `data.ceda.ac.uk` refused | rolling only | nothing: use TIGGE UKMO (B4) | no history |
| C10 | DWD ICON-EPS | `opendata.dwd.de` keeps about a day UNSURE; history only via TIGGE from Mar 2020, **to 180 h** **PROBED** | 40 DOCS | 00, 12 | 6 h | yes | 0.5 deg | - | **needs allowing** `opendata.dwd.de` | nothing | 7.5-day lead |
| C11 | Google WeatherNext Gen / GenCast full archive | 2020 - now, plus a 2019 research set DOCS | 50+ UNSURE | 00, 12 | 12 h | yes | 0.25 deg | `gs://weathernext/...` behind a data-request form; anonymous listing denied **PROBED** | not public (form) | independent ML ensemble for the GEFS winters | request form (Phil's call); datasets being deprecated in favour of WeatherNext 3 DOCS |
| C12 | ECMWF AIFS ENS | from Dec 2024 / Jul 2025; **no hindcast** DOCS | 51 | 4 a day | 6 h | yes | 0.25 deg | `s3://dynamical-ecmwf-aifs-ens` (dynamical.org), not probed; ECMWF open data keeps 4 days | not tried | nothing (no past winters) | - |
| C13 | Open-Meteo Ensemble API, Historical Forecast API, Single Runs API | members kept about 3 days; ensemble means from Mar 2026 DOCS | - | - | - | - | - | `ensemble-api`, `historical-forecast-api`, `single-runs-api.open-meteo.com` | **needs allowing** (all three refused) | nothing | no member history exists |
| C14 | ECMWF research reforecast 1959-2023 (cycle 47R3, experiment `hnll`) | 1959-2023; 64 winters DOCS | 10 + control DOCS | 1st, 8th, 15th, 22nd of each month DOCS | 6 h UNSURE | UNSURE | about 50 km model, grid on request | MARS `class=rd, expver=hnll` through `apps.ecmwf.int/ifs-experiments/rd/hnll/` with an ECMWF account; licence UNSURE | **needs allowing** `apps.ecmwf.int` + account | up to 37 winters before 1996 with 11 members, four starts a month (roughly 6 storm days in 7 are seen at 3-8 days) | access terms unknown; may be restricted to member-state users |
| C15 | Copernicus seasonal hindcasts (C3S) | 1993-2016, 8 models, 25-51 members DOCS-from-memory = UNSURE | starts on the 1st of the month only | daily precipitation, 12-h pressure levels UNSURE | 1 deg | `cds.climate.copernicus.eu` + key + queue | **needs allowing** | only days 3-8 of each month are testable (about 1 day in 5) | too coarse in time, as expected |
| C16 | NMME | NCEI catalogue lists six NMME models **PROBED**; monthly starts and monthly / daily means, as the brief says (UNSURE, not opened) | - | monthly | - | - | - | - | - | nothing | monthly |
| C17 | NAEFS, SREF | NAEFS = GEFS + Canadian, no separate public history found; SREF is 87 h max UNSURE | - | - | - | - | - | NCEI tape orders | not tried | nothing | SREF lead too short |
| C18 | Hugging Face, source.coop, data.dynamical.org (cloud copies of GEFS 2020+, ECMWF ENS 2024+) | 2020+ / 2024+ DOCS | 31 / 51 | - | - | - | - | - | **needs allowing** (all refused) | nothing (already stored from AWS) | - |

Hosts I did not try at all (stopped sweeping after the proxy's notice): `tgftp.nws.noaa.gov`, `ftp.cdc.noaa.gov`, `ftp.wpc.ncep.noaa.gov`, NCAR's download host `osdf-director.osg-htc.org`, CMA's TIGGE / S2S mirrors, NASA GMAO.

---

## 3. Ranking: new strong-call evidence for the least effort

| Rank | Source | Why | Effort |
|---|---|---|---|
| 1 | A1 + A2, ECMWF 50-member ensemble 2016-2024 from WeatherBench 2 | With the open data already stored from 2023, a second, independent 50-member ensemble for every winter in which the 21/31-member GEFS made its 8 strong calls (2016-17 on), available today; frees the Data Store queue | script exists and works; about 1.1 TB of transfer for every 00 UTC winter run (about 0.6 TB for 2018-2022 alone), kept result a few MB |
| 2 | A3, ECMWF reforecast 1996-2021 from WeatherBench 2 | 4 new winters, plus 10 independent members for all 20 reforecast winters (the 5 strong calls there can be checked against a second model with twice the members) | script exists and works; 342 GB of transfer; needs a re-scaled threshold for the 1.5 deg cell |
| 3 | A5, GEFS v12 Wednesday runs, members p05-p10 | Same bucket, same code as what is already stored; turns one day a week into an 11-member test for 20 winters | about 36 GB; hours |
| 4 | C1, GEFS reforecast version 2 | The only source with 15 more winters (1985-2000) and 11 members every day | blocked: three hosts to allow, then find out whether the files are still there |
| 5 | B2 + B1 (+ B3), TIGGE through the queue, re-aimed | NCEP 21 members 2007-2016 and ECMWF 51 members 2006-2015: a real ensemble for the ten winters before the AWS archive, which today have only 5 members | slow queue, but the 2016-2022 ECMWF request no longer needs it |
| 6 | C5, CNRFC archived freezing level + QPF | 25 winters of the basin forecasters' own snow-level forecast; a human yardstick, not an ensemble | one host to allow |
| 7 | A13, Hanford forecast discussions | reachable now; a human yes / no for 2005+ | reading text |
| 8 | C14, ECMWF 1959-2023 research reforecast | potentially 37 more winters | account + unknown terms |
| 9 | C2 / C3, NCEI tape order or NCAR copy | duplicates rank 5 by another door | order form / hosts to allow |
| 10 | A6, A7, C11 machine-learning ensembles | one year each in the open; the rest behind a form | low |
| - | A10-A12, A14-A15, B4-B14, C4, C6-C10, C12-C13, C15-C18 | no new winters, too short a lead, too few members, or no history | not worth fetching |

---

## 4. Top five to fetch first, with the exact first step

1. **ECMWF ensemble 2018-2022 (then 2016-17 and 2023-24) from WeatherBench 2.**
   First step, from this folder: `PYTHONPATH=./pylib python3 fa/wb2_point.py ifs_ens/2018-2022-1440x721.zarr total_precipitation_6hr 792 14`
   (time index = 2 x days since 1 Jan 2018 for 00 UTC, +1 for 12 UTC; lead index = hours / 6; add a last argument `2` for the 850 hPa level of `temperature`). Loop lead indices 1-40 for precipitation and 2-40 step 2 for temperature over each Nov-Mar 00 UTC run. For 2016-17 and 2023-24 use `ifs_ens/2016-2024-1440x721.zarr` (time index from 1 Jan 2016) and fill a missing 6-h chunk from `total_precipitation` (cumulative) at the two neighbouring leads. The script reads the cell at 37.75 N, 119.5 W; change `ilat`, `ilon` for another cell.
2. **ECMWF reforecast 1996-2021 from WeatherBench 2.**
   First step: `PYTHONPATH=./pylib python3 fa/wb2_refc_point.py 2016-12-26 -20` (reforecast-set date, hindcast offset -20 to -1). Loop the 302 Nov-Mar set dates (Mondays and Thursdays, 4 Jan 2016 to 29 Dec 2022) x 20 offsets. Multiply precipitation by 1,000 for millimetres.
3. **GEFS v12 Wednesday members.**
   First step: `curl -s "https://noaa-gefs-retrospective.s3.amazonaws.com/GEFSv12/reforecast/2010/2010010600/p05/Days:1-10/apcp_sfc_2010010600_p05.grib2.idx"` then the usual byte-range reads, for p05-p10 on every Wednesday in Nov-Mar 2000-2019 (and `tmp_pres_..._pNN.grib2`, 850 mb).
4. **GEFS reforecast version 2.**
   First step: ask the owner to allow `psl.noaa.gov` and `downloads.psl.noaa.gov` (and `portal.nersc.gov` if the direct files are gone), then open `https://psl.noaa.gov/forecasts/reforecast2/download.html` and list `https://downloads.psl.noaa.gov/Projects/Reforecast2/` to see whether per-member GRIB2 files (expected: `.../YYYY/YYYYMM/YYYYMMDD00/{c00,p01..p10}/latlon/apcp_sfc_*.grib2`, UNSURE) are still served.
5. **Re-aim the TIGGE queue.**
   First step: in the Data Store job, replace the remaining `origin: ecmwf`, 2016-2022 requests (now covered by step 1) with `origin: ncep`, years 2007-2016, months 11-03, `time: 00:00`, `forecast_type: perturbed_forecast` + `control_forecast`, `total_precipitation` at lead hours 6-240 and `temperature` at `850_hpa`, the same small area; then `origin: ecmwf` for 2006-2015. (Nothing was submitted by me.)

---

## 5. Hosts that need allowing (refused by this session's network today)

For sources worth having: `psl.noaa.gov`, `downloads.psl.noaa.gov`, `portal.nersc.gov` (GEFS reforecast v2); `www.cnrfc.noaa.gov` (CNRFC archive); `apps.ecmwf.int` (ECMWF research reforecast, old S2S / TIGGE portals); `confluence.ecmwf.int` (TIGGE and S2S model tables: member counts); `www.ncdc.noaa.gov` (NCEI tape orders); `rda.ucar.edu`, `gdex.ucar.edu`, `data.rda.ucar.edu` (NCAR).

Refused, low value: `iridl.ldeo.columbia.edu`, `cw3e.ucsd.edu`, `www.wpc.ncep.noaa.gov`, `nomads.ncep.noaa.gov`, `dd.weather.gc.ca`, `hpfx.collab.science.gc.ca`, `caspar-data.ca`, `opendata.dwd.de`, `data.ceda.ac.uk`, `ensemble-api.open-meteo.com`, `historical-forecast-api.open-meteo.com`, `single-runs-api.open-meteo.com`, `data.ecmwf.int`, `cds.climate.copernicus.eu`, `huggingface.co`, `source.coop`, `data.dynamical.org`.

The web-page reader in this session is bound by the same list, so provider pages on these hosts could not be read either; what is marked DOCS for them comes from search summaries.

---

## 6. Things that surprised me

- The ECMWF ensemble being queued from TIGGE is already public at 0.25 degree for 2016-2024, and a single column costs about 11% of a chunk through block range requests (precipitation chunk 125-145 MB, 14-15 MB fetched; temperature chunk about 300 MB, 12.5 MB fetched).
- The 2016-2024 store is missing about one chunk in five (objects dated 3-10 March 2026); the older 2018-2022 store is complete (61 of 61 leads on every date sampled).
- ECMWF's 20-year reforecasts, usually described as licensed-only, are in the same bucket at 1.5 degree for hindcast years 1996-2021.
- The reforecast precipitation is labelled kg m-2 but holds metres (0.115 = 115 mm).
- NCEI's online catalogue keeps only May-Sep 2020 of GEFS; everything older is a tape order. The Met Office ensemble on AWS is a 30-day rolling window. Open-Meteo keeps ensemble members for about three days.
- Open-Meteo's daily request limit was already used up when I probed (429 on `archive-api` and `previous-runs-api`).
- This folder is shared with another agent: its `probe.sh` replaced mine seconds after I wrote it, so four of my early probes (one GEFS index file, three Iowa State requests) were logged into its `probes_truth.txt` with the URL shown as a number. My scripts now live in `fa/`.
