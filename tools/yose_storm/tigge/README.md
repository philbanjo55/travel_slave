# TIGGE: past ECMWF ensemble forecasts at Yosemite, winters 2015-16 to 2021-22

Source: ECMWF Data Store dataset `tigge-forecasts` (ECMWF's own ensemble, 00 UTC run, 50 perturbed members + control).
Output: `out/YYYY-MM.csv.gz`, same shape as `tools/yose_storm/ecmwf/*.csv.gz`:
`init,member,kind,hour,value` (kind `p` = mm in the 6 h ending at `hour`; kind `t` = 850 hPa temperature in K;
member 0 = control, 1..50 = perturbed; values with 2 decimals).

## Resume

    cd <this folder>
    python3 tigge_fetch.py collect     # download + decode whatever has finished; writes out/YYYY-MM.csv.gz
    python3 tigge_fetch.py submit      # queue the next requests (never more than 2 at the service)
    python3 tigge_fetch.py status      # where every month stands + the live queue

or leave it to the loop, which does `collect` then `submit` every 5 minutes and stops when all 35 months are written:

    nohup ./run_loop.sh 72 > run_loop.log 2>&1 &      # 72 = hours to keep going

Other commands: `plan` (the 35 monthly jobs), `test YYYY-MM-DD` (one day as its own job), `decode <name>`
(decode a month again from the kept GRIB files in `raw/`, e.g. after changing `LAT, LON`).
Everything is safe to run again; nothing is submitted twice. No key is handled anywhere: the environment's proxy
adds it to requests to `ecds.ecmwf.int`. Needs `pip install eccodes numpy`.

## What state.json holds

- `requests["<job>/<part>"]`: one request to the service. `job` is `YYYY-MM` or `test_YYYY-MM-DD`; `part` is
  `pf_sfc` (perturbed, precipitation), `pf_pl` (perturbed, 850 hPa temperature), `cf_sfc`, `cf_pl` (control).
  Fields: `status` (planned -> submitted -> downloaded; or failed / expired), `job_id` at the service, `tries`,
  `submitted_at`, `started_at`, `finished_at`, the exact `request` sent, `raw` (the GRIB file), `bytes`,
  `error` (the service's own message), `last_rejection` (queue-full rejections; not counted as a try).
- `months["<job>"]`: `done`, `file`, `rows`, `days`, `short_days` (days with fewer than 2,958 rows),
  `grid_points` (which model grid point was read, per grid, and how far it is from the valley).
- `notes`: things that went wrong while submitting.

A request is retried at most 3 times after a real failure. If the service has forgotten a job or its result
(`expired`), it is submitted again.

## The request

One request = one month (all its days) x one forecast type x one level type, so 4 requests a month, 140 in all:

    origin ecmwf, time 00:00, year, month, day [01..31],
    forecast_type perturbed_forecast | control_forecast,
    single_level / total_precipitation / leadtime_hour 6..240 every 6      (running total since the run's start, kg m-2 = mm)
    pressure / temperature / level_value 850_hpa / leadtime_hour 24..228 every 12
    data_format grib, area [38.0, -120.0, 37.25, -119.25]   (N, W, S, E)

## Surprises

1. **Licence.** The first retrieve was refused (403 "required licences not accepted"). The `tigge-licence`
   (revision 2) was then accepted for the account through the API
   (`PUT /api/profiles/v1/account/licences/tigge-licence {"revision": 2}` -> 201). For ECMWF's data it is
   CC BY 4.0: free to use, credit ECMWF / TIGGE when publishing.
2. **No single point, no regridding.** The service passes the request to MARS with an `area` but no `grid`,
   so fields come on the model's own grid and the box is a crop. A one-point box failed in 10 s:
   `MIR: Assertion failed: Area: non-empty area crop/mask (to at least one point)`. Hence the 0.75 degree box.
   The value written is the model grid point nearest the valley (37.7456, -119.5936, as `ens_fetch.py`),
   not 37.5 N 119.5 W; `state.json` records which point that was. Change `LAT, LON` and run `decode` to read another.
3. **Queue limit: 2.** A third and fourth request were rejected within 5 s: "Maximum number queued requests for
   this dataset has been reached. Please configure your scripts to request data sequentially". The script never
   has more than 2 at the service (`MAX_ACTIVE`), and treats that rejection as "try again later".
4. **The queue is long.** The service runs at most 30 TIGGE requests at once for everybody; 220-230 were waiting
   the whole time (24 Dec 2026, 04:25-08:25 UTC), and the service shows a standing notice, "Data Stores Service
   protection measures affecting data downloads and account access". See the measured times below.
5. **The web form takes one day per request** (year, month, day are single choices and the API schema says
   `string`), but the cost check accepts a list of days and prices it (a month of precipitation = 57,120 of the
   1,000,000 allowed). Monthly requests rely on that; if the service refuses a day list when it runs the request,
   the plan has to go day by day (4,240 requests), which this queue cannot serve in any useful time.
6. Precipitation in TIGGE is in mm (kg m-2), not metres as in the open data, so no x1000. The first 6-hour
   amount (hour 6) is the total itself; the existing open-data files start at hour 24, these start at hour 6.

## Measured on 24 Dec 2026 (UTC)

| what | measured |
|---|---|
| first request ever (one-point box) | submitted 04:22:48, started 04:23:00 (12 s wait), failed 04:23:11 (ran 10 s; surprise 2) |
| one-day test, perturbed precipitation (`bdb60cac-...`) | submitted 04:24:52; **still waiting at 08:25 (4 h 00 min), never started** |
| one-day test, perturbed temperature (`57007c92-...`) | submitted 04:24:55; still waiting at 08:25 |
| one-day test, the two control requests | rejected in 5 s at 04:29 (queue limit 2); to be sent when a slot frees |
| queue limit per user | 2 requests for this dataset (the 3rd and 4th were rejected) |
| the shared queue | 30 running for everybody, 221-260 waiting (260 at 08:25) |
| seconds from submit to finish for the test | not known: nothing has run yet |
| size of a month's result | not known: nothing has run yet |

Not measured, worked out: a month of perturbed precipitation is 31 x 40 x 50 = 62,000 fields; cropped to the box
(about 30 points on the 18 km grid) each GRIB message should be a few hundred bytes, so roughly 15-25 MB a month
for that request and well under 50 MB for all four. Treat as a guess until the first month is in.

The decoder was run on made-up GRIB files of the expected shape (50 perturbed + control, both fields, one day):
2,958 rows (51 x (40 + 18)), units checked, amounts de-accumulated. It has not yet seen a real file.

**Wall time for all 35 months: cannot be measured yet.** What is known: a pair of requests has waited 4 hours
without starting. 140 requests, 2 at a time, is 70 rounds; at 4 hours or more of waiting per round that is at
least 12 days, and there is no upper bound until one round has gone through. If the queue stays like this, ask
for more per request once the one-month run time is known: the cost limit allows 1,000,000 fields per request
(a month of perturbed precipitation counts 57,120), so a winter half (Nov-Dec, Jan-Mar) per request would cut
140 requests to 56. That needs a small change (month lists, one output file per month) and is not built.

## What is running / what remains

- A detached loop was left running in this container (`./run_loop.sh 72`, started 06:32 UTC, every 2 minutes,
  log `run_loop.log`): it collects the two queued test requests when they finish, then sends the two control
  requests, writes `out/test_2019-02-01.csv.gz`, and only then starts on the months, 2 requests at a time.
  It dies with the container; restart it with the line under "Resume".
- When the test file exists: `python3 compare.py out/test_2019-02-01.csv.gz <yose_storm>/ecmwf/2024-02.csv.gz`
  prints member counts, hours, sizes and five same-shaped rows side by side.
- Months hold back until the one-day test has been written with every row (2,958). If the test comes out short,
  `status` shows `short:` and nothing more is submitted: look before going on.
- To be checked on the first real file: that the service accepts a list of days (surprise 5); which grid the
  fields are on (expected, not yet seen: the ensemble's own reduced Gaussian grid, N320 about 32 km until
  8 Mar 2016, then O640 about 18 km; `months[...].grid_points` in state.json records what was found); the size.

## How these differ from the existing ecmwf/*.csv.gz

- Grid: the existing files are read from the open data, already regridded to regular 0.4 or 0.25 degrees, at the
  point nearest the valley. TIGGE gives the model's own grid, so the point read is a different one (a few to
  ~15 km away) and the numbers differ a little; mountain precipitation is the field most sensitive to that.
- Model: 2015-2022 forecasts come from older model versions (and a coarser grid before March 2016) than the
  2023-26 open data.
- Hours: precipitation rows cover hours 6..240 (existing: 24..240 or 24..234); temperature 24..228 every 12, the same.

`meta/` holds the dataset's form and constraints files, the licence text and the logs of the first tries.
The constraints file says every one of the 1,060 days has all four pieces for the 00 UTC run.
