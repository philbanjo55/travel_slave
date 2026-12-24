# TIGGE queue re-aimed: NCEP 2007-2017 first, then ECMWF 2006-2016

Written 24 Dec 2026. Nothing was submitted, deleted or listed at the Data Store for this: only the public catalogue
entry and the constraints / form files were read (same files as the earlier search: `form_3dfb8d8b...json`,
`constraints_dd84761d...json`, both unchanged at 09:52 UTC). Everything under "Proof" ran without the network.

## 1. What the queue should fetch now

| order | origin | winters (Nov-Mar) | members | months | requests |
|---|---|---|---|---|---|
| 0 | the one-day test already queued (`test_2019-02-01`, ECMWF) | - | 50 + control | - | 2 queued + 2 still to send |
| 1 | `ncep` (the American GEFS) | 2007-08 .. 2016-17 | 20 perturbed + control | 50 | 200 |
| 2 | `ecmwf` | 2006-07 .. 2015-16 | 50 perturbed + control | 50 | 200 |
| - | old plan, ECMWF 2015-16 .. 2021-22 (35 months, 140 requests) | dropped: none of them had been sent | | | |

Total 100 months, 400 requests, 200 rounds of 2.

## 2. The NCEP request values

One request = one month x one forecast type x one level type (4 a month), exactly as before, only the origin, the box
and the day list differ. Example (`python3 tigge_fetch.py request ncep/2007-11`, full text in `proof/request_examples.txt`):

    origin         ncep
    year, month    2007, 11
    day            ["01", ... "30"]          every day of the month that the constraints file lists (see gaps below)
    time           00:00
    forecast_type  perturbed_forecast | control_forecast
    level_type     single_level, variable ["total_precipitation"], leadtime_hour 6..240 every 6   (40 values)
    level_type     pressure, variable ["temperature"], level_value ["850_hpa"], leadtime_hour 24..228 every 12   (18 values)
    data_format    grib
    area           [38.5, -120.35, 37.0, -118.85]      (N, W, S, E)

What the constraints and form files say for `origin: ncep` (read, not from memory):

- The origin code is `ncep`. Forecast types offered: `control_forecast`, `perturbed_forecast` (no high-resolution one).
  Runs at 00:00, 06:00, 12:00, 18:00.
- **Members are not a request value.** The form has no member field: `perturbed_forecast` is labelled "Perturbed forecast
  (all members)", so a request returns every perturbed member there is.
- **Steps at 00 UTC:** on every day NCEP has between March 2007 and December 2017, both fields are listed at lead hours
  0..384 every 6 (65 values) for perturbed and control alike. So 6..240 every 6 and 24..228 every 12 are always there;
  384 h would be available if ever wanted (change `tp_steps` / `t_steps` in the plan).
- **First and last day:** precipitation from 19 Mar 2007, 850 hPa temperature from 5 Mar 2007, both to 20 Dec 2026.
  The first winter that is whole is 2007-08.
- **Gaps in the 00 UTC run, winters 2007-08 .. 2016-17** (1,513 winter days): precipitation is missing on 29 days,
  temperature on 17; the same days for perturbed and control. None before January 2015.
  - precipitation: 21, 23-25 Jan 2015; 10, 15 Feb 2015; **3-19 Dec 2015 (17 days)**; 29-31 Mar 2016; 6-7 Nov 2016; 11 Dec 2016
  - temperature: 23 Jan 2015; 10, 15 Feb 2015; 3-5, 10-11, 13, 15-19 Dec 2015; 6-7 Nov 2016; 11 Dec 2016
  - so 12 days have temperature but no precipitation (21, 24, 25 Jan 2015; 6-9, 12, 14 Dec 2015; 29-31 Mar 2016)
  - by winter: 2014-15 six days, 2015-16 twenty, 2016-17 three. (Outside the winters there are 30 more missing days,
    June-October 2016 and 2017; and 3 in Nov-Dec 2017, which is outside this plan.)
  - on some of these days another run exists (06 UTC on 23 Jan, 10 and 15 Feb 2015, 31 Mar, 7 Nov, 11 Dec 2016); not asked for.
  The plan leaves these days out of the request (`skip_days` in state.json) and does not count them as short.
- ECMWF, winters 2006-07 .. 2015-16: no missing day, both fields, perturbed and control (archive starts 1 Oct 2006).

What could NOT be read here, and is from memory until the first file arrives:

- **20 perturbed members + control** for these winters (30 + control only from September 2020). The member count is not
  in the constraints file and the TIGGE model pages (`confluence.ecmwf.int`) are refused by this session's network.
  So "first and last date with a full member set" is not established: the constraints say which days and steps exist,
  not how many members each has. The decoder records the members it finds per month (`members_seen`) and `status`
  prints `MEMBERS: n seen, 21 expected` if they differ; a day with fewer rows than expected is listed as short.
- **Grid.** NCEP sent TIGGE a 1 degree latitude-longitude grid (memory). The box is therefore wider than the ECMWF one:
  it holds four points of a 1 degree grid, and the nearest to the valley, 38 N 120 W (45.6 km away), is not on its edge.
  A one-point box is what failed the very first request, hence the margin. The decoder takes the nearest point of
  whatever grid arrives and writes which one into state.json (`grid_points`); it refuses anything over 60 km away.
  45 km is far for mountain precipitation: these numbers will need the same re-scaling against truth as any coarse model.
- **GRIB keys.** Taken from the TIGGE convention as ecCodes encodes it (checked by writing and reading back a GRIB2
  message with ecCodes 2.50.2: `productionStatusOfProcessedData` 4, `typeOfProcessedData` 3 / 4 read back as `dataType`
  `cf` / `pf`; `paramId` 228228 reads back as `tp`, units `kg m**-2`, step range `0-N`): control = member 0, perturbed
  members by `perturbationNumber` (NCEP 1..20), precipitation a running total from hour 0 in kg m-2 = mm (the dataset's
  own page says "Accumulations start from step 0. Bitmap is used to indicate missing values"), temperature in K.
  The decoder checks the centre (`kwbc` for ncep, `ecmf` for ecmwf), the units, that the total starts at hour 0, and
  now treats a bitmap-missing value as missing instead of writing the placeholder number. A real NCEP file has not been seen.
- Whether the service accepts a list of days (the old README's "surprise 5"): still unknown, the one-day test cannot show it.
  The first NCEP month will.

## 3. Counts

| | NCEP 2007-08 .. 2016-17 | ECMWF 2006-07 .. 2015-16 |
|---|---|---|
| months | 50 | 50 |
| requests | 200 | 200 |
| run days asked for (precipitation / temperature) | 1,484 / 1,496 of 1,513 | 1,513 / 1,513 |
| fields = CSV rows expected | 1,812,048 | 4,475,454 |
| largest single request (31 days of perturbed precipitation) | 24,800 fields | 62,000 fields |
| rows on a full day | 21 x (40 + 18) = 1,218 | 51 x 58 = 2,958 |

The service's cost limit is 1,000,000 fields a request (old README), so every request is far inside it.
Full list: `proof/plan.txt` (the output of `python3 tigge_fetch.py plan`).

Output files: `out/ncep/YYYY-MM.csv.gz`, `out/ecmwf/YYYY-MM.csv.gz`, columns `init,member,kind,hour,value` as before
(member 0 = control). The test keeps its old place, `out/test_2019-02-01.csv.gz`.

## 4. Expected wall time at 2 requests a round

Measured, not guessed:

- the two queued test requests were sent at 04:24:52 and 04:24:55 UTC and were still waiting at 09:09 UTC
  (the GitHub job's own log of 09:09: "ours at the service now: 2"; queue: 30 running, 250 waiting).
  So one round takes **more than 4 h 44 min**; how much more is not known, nothing has ever started.
- the GitHub job looks every 2 hours, so a round can only end on a 2-hour tick.

From that:

| if a round takes | 100 rounds (NCEP) | 200 rounds (all) |
|---|---|---|
| 2 h (the floor: one tick) | 8 days | 17 days |
| 6 h (the least the measurement allows) | 25 days | 50 days |
| 12 h | 50 days | 100 days |

Add one round first for the test's two control requests. There is no upper bound until one round has gone through;
the first finished round gives the real number (state.json keeps `submitted_at`, `started_at`, `finished_at` per request).
NCEP comes first so that the half nobody else has arrives first.

## 5. Something found on the way: the script on the branch would never have sent a month

`cmd_submit` compared a whole month (4 requests) with the cap (2) before sending any of it, so once the test was
written it would print "queue cap: 0 of ours already at the service, cap 2: stopping before 2015-11" every two hours
for ever. Shown against a pretend service in `proof/sim_old.txt` (old script, old state: 5 rounds, the test written,
0 months sent). The new script sends one request at a time up to the cap, so a month goes through in two rounds
(`proof/sim_new.txt`). The cap itself is unchanged (2), and the pretend service never saw more than 2 queued.

## 6. What changed in `tigge_fetch.py`

- `plans` list in state.json (origin, winters, months, members, steps, box, days to skip), worked through in order.
  The script's `DEFAULT_PLANS` is only what an old or empty state file is given; after that, edit state.json.
- Jobs are named `<origin>/YYYY-MM` (requests `<origin>/YYYY-MM/<part>`), files go to `out/<origin>/YYYY-MM.csv.gz`.
  Jobs without an origin (the test, and any old month that had already been sent) are read with the old ECMWF values
  and written where they always were.
- An old (version 1) state file is converted on first use: old monthly requests that were never sent are dropped,
  anything with a job at the service is kept untouched. A note is added to `notes`.
- New: `request <job> [part]` prints the exact request without sending; `test YYYY-MM-DD ncep` makes a one-day NCEP test.
- Decoder: per-plan member count and steps, centre check, bitmap-missing values, days that are not at the service.
- The submit fix of section 5.
- Unchanged: the cap of 2, three tries per request, the rejected / expired handling, fetching a downloaded file again
  when it is gone from a fresh runner, the key from `ECDS_KEY`, the test holding the months back until it is written whole.
  (The shebang line was moved to the top of the file; a stray `import os` stood above it.)

## 7. Switching over: exactly which files

On branch `claude/tigge-data` (one commit, both files):

1. `tools/yose_storm/tigge/tigge_fetch.py`  <-  `more_us/tigge_fetch.py`
2. `tools/yose_storm/tigge/state.json`      <-  `more_us/state.json`
   `more_us/state.json` was made from the branch's state.json as it stood at commit e26882af (blob 4179bb57, the
   job had not committed anything since: checked 10:08 UTC). **If the job has committed a newer state.json by the time
   of the switch, do not overwrite it:** replace only the script. The new script converts the old state by itself on its
   next run and gets the same result (shown in `proof/migrate_proof.txt`).

On `master` (the scheduled job runs the workflow file from the default branch):

3. `.github/workflows/tigge-fetch.yml`  <-  `more_us/tigge-fetch.yml`. One line changes:
   `git add state.json out/*.csv.gz 2>/dev/null || git add state.json`  becomes  `git add state.json out`.
   **Needed.** The old line stages only files directly in `out/`; as soon as `out/test_2019-02-01.csv.gz` exists the
   shell expands the pattern to that one file and `out/ncep/...` is never committed (tried in a scratch repository),
   while state.json says the month is done. Do this one first: it is harmless with the old script.

When: the job starts at minute 23 of every even hour UTC and takes under a minute. Push between runs.

Not replaced, now out of date: the folder's `README.md` (still describes 35 ECMWF months) and the comment in
`run_loop.sh` ("all 35 months"); `run_loop.sh` itself works with the new state. `compare.py` is untouched.

After the switch, `python3 tigge_fetch.py plan` on the branch must print "all plans: 100 months, 400 requests" and
`test_2019-02-01  pf_sfc=submitted pf_pl=submitted ...` with the job ids bdb60cac-... and 57007c92-... still in state.json.

## 8. Proof (all offline; files in `more_us/proof/`)

| file | what it shows |
|---|---|
| `plan.txt` | the new request list with counts, from the migrated state |
| `request_examples.txt` | exact requests: an NCEP month (4 parts), December 2015 with its missing days, an ECMWF month, the test |
| `migrate_proof.txt` | old state -> new: the 4 test requests byte for byte (statuses, job ids), 140 old requests dropped, 200 + 200 planned; the new script would send the test exactly as it was sent; an old month already sent would be kept |
| `decode_proof.txt` | made-up NCEP-shaped GRIB2 (20 + control, 1 degree, 4 points): 1,218 rows for one day, values and member numbers as expected; December 2015 with its gaps: 19,320 rows; a dropped field and a bitmap-missing value flagged as a short day; the ECMWF test 2,958 rows; a wrong-centre file refused |
| `sim_new.txt` | new script against a pretend service with the real state: the queued test finishes (its two job ids), is written (2,958 rows), then NCEP months go out two requests a round and `out/ncep/2007-11.csv.gz` (36,540 rows), `2007-12` (37,758) are written |
| `sim_wipe.txt` | the same with the downloaded files deleted every round (a fresh runner): they are fetched again and the month is still written |
| `sim_old.txt` | the old script: no month is ever sent (section 5) |
| `make_fake.py`, `decode_proof.py`, `migrate_proof.py`, `sim.py` | the scripts; `meta/` holds the before-files, the catalogue entry and `skip_days.json` |

The old and the new decoder give the same bytes for the ECMWF test file (compared on the same made-up input).
