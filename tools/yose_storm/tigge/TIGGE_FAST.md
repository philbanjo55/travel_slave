# TIGGE queue: 81 requests instead of 400

Written 24 Dec 2026. Nothing was submitted, deleted or listed at the Data Store for this, and its retrieve / jobs / cost
addresses were not called at all: only the public catalogue entry and its form, constraints, layout and messages files
were read (form `form_3dfb8d8b...json` and constraints `constraints_dd84761d...json`, both byte for byte what the earlier
search read; copies in `meta/`). Everything under "Proof" ran without the network, against a pretend service.

Short version: the wait at the service is per request (hours), not per byte, so the same days are now asked for in
81 requests instead of 400 (NCEP 53, ECMWF 28). That is a fifth, not a tenth: the service has no date range, and the
NCEP gaps of 2015-2016 force 22 small requests of their own (section 2). The files written do not change:
one CSV per month, `out/<origin>/YYYY-MM.csv.gz`.

## 1. What one request may span, by the service's own documents

- **There is no `date` field, so no date range and no date list.** The form has `year`, `month`, `day`, `time`, each
  a `StringChoiceWidget` (one value), as are `origin`, `level_type` and `forecast_type`. Only `variable`,
  `leadtime_hour` and `level_value` are list widgets. The constraints file (22,982 entries) has the keys `day,
  forecast_type, leadtime_hour, level_type, level_value, month, origin, time, variable, year` and nothing else.
  So a request is a product **year x month x day**, and a winter (1 Nov - 31 Mar) is not one product: years
  [2007, 2008] x months [11, 12, 01, 02, 03] also holds Jan-Mar 2007 and Nov-Dec 2008. The winter-sized piece that IS
  one product is **the winter months of one calendar year**: Jan-Mar (the end of one winter) + Nov-Dec (the start of
  the next), 151 days. That is what `winter` means in the script.
- **Several values per field are not documented for year, month or day, but the constraints file itself is written
  that way.** 2,196 of its entries list more than one year or month, for example NCEP control, pressure level:
  `month ["04","06","09","11"]`, `year ["2019",...,"2024"]`, `day` 01..30. None of them names a day that does not exist
  for one of its months. And the
  form's own help says a script may send more than the form shows: *"By default, all available ensemble members for
  given origin are retrieved in case of perturbed forecast. Users are advised to add keyword "number" to their batch
  request to select only arbitrary members."* From the earlier session (README): the service's cost check accepted and
  priced a list of days. Whether a list of days, months or years is accepted when a request RUNS has still not been
  seen: the only requests that have finished are one day each.
- **No size or field limit is documented** in the form, the constraints, the page text or the messages (the messages
  list is empty). The page only says: *"The data discovery and sample downloads can be done either via ECDS forms
  (under Download tab) or alternatively via dedicated MARS TIGGE catalogue"*. The one limit known is not in these
  files: the cost check's 1,000,000 per request, where a month of ECMWF perturbed precipitation counted 57,120
  (README, 24 Dec), which is 28 days x 40 lead hours x 51. The guide the page links to ("User guide for migration of TIGGE
  to ECDS", confluence.ecmwf.int) is refused by this session's network, as before.
- From memory, not read here: MARS keeps TIGGE on tape by date, centre, forecast type and level type, which is why one
  request stays one centre x one forecast type x one level type (unchanged: still 4 kinds of request).

Fields per request (fields = days x lead hours x members; the control is 1 member), and in brackets what the cost check
would count if it counts as it did for the test month (listed days x lead hours, x 51 for a perturbed request; a request
of several months lists 31 days for each):

| NCEP, 20 perturbed | perturbed precipitation (40 h) | perturbed temperature (18 h) | control precipitation | control temperature |
|---|---|---|---|---|
| one month (31 days) | 24,800 (63,240) | 11,160 (28,458) | 1,240 | 558 |
| winter months of one year (151 days) | 120,800 (316,200) | 54,360 (142,290) | 6,040 (6,200) | 2,718 (2,790) |
| all ten winters (1,484 / 1,496 days asked) | 1,187,200 (3,478,200) | 538,560 (1,565,190) | 59,360 (68,200) | 26,928 (30,690) |

| ECMWF, 50 perturbed | perturbed precipitation | perturbed temperature | control precipitation | control temperature |
|---|---|---|---|---|
| one month (31 days) | 62,000 (63,240) | 27,900 (28,458) | 1,240 | 558 |
| winter months of one year (151 days) | 302,000 (316,200) | 135,900 (142,290) | 6,040 (6,200) | 2,718 (2,790) |
| all ten winters (1,513 days) | 3,026,000 (3,478,200) | 1,361,700 (1,565,190) | 60,520 (68,200) | 27,234 (30,690) |

So against the 1,000,000 limit: one year of winter months fits for every kind of request (a third of the limit at
most); all ten winters fit only for the two control requests; perturbed precipitation would fit 3 years at the very
most, perturbed temperature 6 or 7. Not known: whether the 51 also applies to NCEP's 20 members, and whether a control
request counts 1.

## 2. What is asked for now

`python3 tigge_fetch.py plan` (full output: `proof/plan.txt`):

| | before | now |
|---|---|---|
| NCEP 2007-08 .. 2016-17 | 200 requests | **53** |
| ECMWF 2006-07 .. 2015-16 | 200 requests | **28** |
| all | 400 requests, 200 rounds of 2 | **81 requests, 41 rounds of 2** |
| the test `test_2019-02-01` | 2 queued, 2 downloaded | the same, untouched |

How the 81 come about (a plan's `chunk` in state.json, per kind of request):

- **Perturbed requests: `winter`** = the winter months of one calendar year in one request (`ncep/w2008`: Jan-Mar +
  Nov-Dec 2008, 152 days, 121,600 fields). NCEP 2007 is Nov-Dec only, 2017 Jan-Mar only.
- **Control requests: `all`** = as many years as stay under the cost limit, which is all of them: `ncep/a2008` is the
  winter months of 2008-2014 in one request (1,059 days, 42,360 fields), `ecmwf/a2007` those of 2007-2015. They are a
  twentieth (NCEP) or a fiftieth (ECMWF) of the size of the perturbed ones, and cost a queue wait each like any other.
- **A month with days to skip always travels alone, with its own day list**, exactly the monthly request of before
  (same name, same values). A product cannot leave out 3-19 December 2015 without leaving out the 3rd to the 19th of every
  month in it. That is 6 months for precipitation (Jan, Feb, Dec 2015; Mar, Nov, Dec 2016) and 5 for temperature, 22
  requests in all, and it is why the years 2015 and 2016 take 30 of NCEP's 53 requests. No day of the skip lists is ever asked
  for (checked for all 81: `proof/migrate_proof.txt`).
- Smaller sizes exist and are what the fallback uses: `half` (Jan-Mar, or Nov-Dec, of one year), `month`.

Other settings: `chunk: "winter"` for all four kinds gives 110 requests; `"all"` for all four gives 61 (perturbed
precipitation 2 years a request, temperature 6) but then a winter is only written when a 2-year request has come through,
and those run longest; `"month"` gives the 400 of before. After editing `chunk` in state.json run
`python3 tigge_fetch.py rechunk`: it re-cuts only what was never sent.

One thing every request of more than one month does that the monthly ones did not: its day list is 01..31 for all its
months, so it names days that do not exist (31 November, 30 February). Every Data Store dataset I know is asked that
way and passes over them (from memory; not shown for this one). If this service objects, the script stops asking for
them by itself (section 3), and `"exact_days": true` in a plan does it from the start (233 requests).

## 3. If the service will not take a request

Nothing loses its place: a request the service will not take is kept in state.json with status `split`, the smaller
ones that replace it take its position in the order, and the same cut is applied at once to the requests of that kind
that have not been sent, so the same refusal is not met again winter after winter.

| what the service does | what the script does |
|---|---|
| refuses when sent, "too large" / "cost limits exceeded" (answers at once, no queue time lost) | one size down (`all` -> `winter` -> `half` -> `month`), same run, and sends the smaller one |
| refuses when sent, for another reason, a request that names days that do not exist | first the same size with months of equal length only (Jan + Mar + Dec together, Feb and Nov alone), for the whole plan; if that is refused too, one size down |
| refuses when sent, for another reason (say "month must be a string"), a request without such days | one size down, down to months, all in the same run |
| refuses when sent because of the key, the licence, a full queue, or the service is down | stops for this run, changes nothing |
| the request FAILS when it runs, saying it is too big | one size down for it and for the ones of its kind not yet sent |
| it fails naming a date / a value it does not accept | as above: without the days that do not exist first; else many years -> single years, anything smaller -> months |
| it fails without such a reason | sent once more as it is; after 2 failures it alone is cut one size down; when that has happened to two requests of a kind, the rest of that kind are cut too |
| a monthly request is refused when sent | noted; after 3 refusals it is left alone and shown by `status` as GIVEN UP (before: it blocked everything behind it) |

One run of `submit` stops after 10 refusals. A refusal when sent costs nothing; a failure when the request runs costs
one queue wait of one slot. What that adds up to:

- the service refuses when the request is sent, whatever the reason: nothing lost;
- it fails when the request runs and says why in words the script knows (too large, time limit, invalid date): one round
  lost, once per plan and kind of request at most;
- it kills every request of more than one month and gives no reason the script can read: each kind of request pays two
  failed tries at each size before it is down to months, about 14 rounds a plan (`proof/sim_fail2.txt` shows the first
  nine). That case is easy to see and to cut short by hand: if the first big requests (`ncep/w2007`, then `ncep/a2008`)
  come back FAILED twice in `status`, set `"chunk": "month"` in both plans and run `python3 tigge_fetch.py rechunk`:
  the plan is then the 400 monthly requests of before, with everything already sent or fetched kept.

The first big requests happen to be small ones: `ncep/w2007` is two months (Nov-Dec 2007). Their fate answers the open
questions of section 9 within the first round.

## 4. Order, and the two slots

- **NCEP first, oldest years first.** Chosen because complete winters arrive fastest that way: after the first 4 rounds
  every further round completes one winter up to 2013-14 (7 winters in 10 rounds), whereas the newest three winters
  need 17 rounds between them because of the gap months. Newest first would give 2016-17 after 6 rounds and the second
  winter only after 13. If 2016-17 (a very wet winter in California, from memory) is wanted first all the same: `"order": "newest"` in the NCEP
  plan; it takes effect at the next run, nothing else to do.
- **The two slots hold one precipitation and one temperature request of the same piece** (the perturbed pair, then
  the control pair), so a piece is complete after two rounds.
- **`interleave` (state.json `settings`, on in the new state): a free slot is always filled.** A request that cannot go
  right now is passed over instead of stopping the line, and the plans may use the slot that the unfinished test leaves
  free. That last point is a change of behaviour: before, nothing of the plans was sent until the test was written whole,
  so while one test request sat in the queue (13 hours so far) the other slot stayed empty. A test that is written
  SHORT still stops everything, as before. `"interleave": false` gives the old behaviour back.

## 5. Expected wall time

Measured so far (state.json): the test's perturbed precipitation waited 5 h 05 min and ran 2 min 58 s; its control
precipitation waited 1 h 19 min and ran 16 s; its perturbed temperature has been waiting since 04:24 UTC (13 h at the
last run). The GitHub job has run about every 4 h 07 min (13:16, 17:23 UTC), not every 2 h, so finished results lay
3 h 44 min and 2 h 48 min before they were fetched: that is part of the 9-13 h per request.

At 9-13 h per request as seen by the job, 2 slots:

| | requests | rounds | at 9 h | at 13 h |
|---|---|---|---|---|
| before: everything | 400 | 200 | 75 days | 108 days |
| now: everything | 81 | 41 | **15 days** | **22 days** |
| now: NCEP | 53 | 27 | 10 days | 14.5 days |
| now: the first 7 NCEP winters (2007-08 .. 2013-14) | 20 | 10 | 4 days | 5.5 days |
| now: ECMWF, after NCEP | 28 | 14 | 5 days | 7.5 days |

How the job's timing changes it: a round takes the service's own time plus half the gap between two runs of the job on
average. With the service at 5 to 9 h a request (the 9-13 h less the 3 to 4 h the results lay unfetched):

| the job runs | a round takes | 41 rounds |
|---|---|---|
| every 2 h, on time | 6-10 h | 10-17 days |
| every 4 h (as today) | 7-11 h | 12-19 days |
| every 8 h | 9-13 h | 15-22 days |
| once a day | 17-21 h | 29-36 days |

So a dispatcher that keeps the 2-hour rhythm is worth about 2 days against today and 5 against an 8-hour gap; it matters
more now than before, because each request carries five times as much. Also unknown: how long the service keeps a
finished result; one that is gone before the job fetches it is sent again (a whole wait lost).

Not in these numbers: a bigger request also RUNS longer. One day of ECMWF perturbed precipitation ran 178 s, of control
16 s. If running time goes with the number of fields at that rate (about 12 a second; two points, weak), a year of NCEP
perturbed precipitation runs about 3 h and one of ECMWF about 7 h; all the fields of both plans together about 6 days of
running, so about 3 more days on the calendar with two slots, the same whatever the size of the requests. If the
service has a limit on running time, the big requests will hit it and be cut down by the script (a failure that says
"time limit exceeded" counts as too big).

## 6. What changed in `tigge_fetch.py`

- A plan's `chunk` (`all` | `winter` | `half` | `month`, one for all or one per kind of request), `order` (`oldest` |
  `newest`), `exact_days`; state `settings.interleave`. State version 3.
- A request now says which months it fills (`years`, `months`); a month is written when the request that fills it is
  downloaded for each of its four parts, whatever size those requests are. Months that come out of the same files are
  decoded together, each file read once, and split by month: `out/<origin>/YYYY-MM.csv.gz` as before, same columns, same
  bytes as the old script writes from monthly files (section 8).
- Names that cannot collide: `<origin>/wYYYY` (winter-sized), `hYYYYa` / `hYYYYb` (halves), `aYYYY` (many years), with an
  `e` at the end when cut without impossible days; downloaded files `raw/<origin>_wYYYY_<part>.grib`. Monthly requests keep
  `<origin>/YYYY-MM`.
- The fallback of section 3; `status` shows complete winters and requests given up; new commands `rechunk` and `cost`
  (`python3 tigge_fetch.py cost ncep/w2008 pf_sfc` asks the service's cost check; it queues nothing, but it is an
  address of the retrieve service, so it was NOT run here: tested against a stub only).
- `submit [n]` now means at most n requests (was: n months).
- Unchanged: the queue cap of 2, one request sent at a time, three tries per monthly request, the queue-full rejection not
  counted as a try, a downloaded file that is gone being fetched again, the key from `ECDS_KEY`, the skip-day lists, the
  test's four requests and its file `out/test_2019-02-01.csv.gz`, the decoder's checks (centre, units, running total,
  missing values, short days).

## 7. Switching over: exactly which files

On branch `claude/tigge-data` (one commit):

1. `tools/yose_storm/tigge/tigge_fetch.py`  <-  `tigge_fast/tigge_fetch.py`
2. `tools/yose_storm/tigge/state.json`      <-  `tigge_fast/state.json`
   Made from the branch's state.json at commit 2575375a (blob 8f1e3a2f, 17:23 UTC). **If the job has committed a
   newer state.json by the time of the switch, do not overwrite it: replace only the script.** It converts the old state
   by itself on its next run and gets the same result, and it keeps a monthly request the old script may have sent in the
   meantime (both shown in `proof/migrate_proof.txt`).
3. Optional: add this file as `tools/yose_storm/tigge/TIGGE_FAST.md`. The folder's `README.md` and `TIGGE_REAIM.md`
   still describe one request a month.

On `master`: **`.github/workflows/tigge-fetch.yml` needs no change.** It calls `collect`, `submit`, `status` as before,
`git add state.json out` takes the monthly files wherever they are, and the cache of `raw/` holds the bigger files
under their new names. Two things to know, neither needing an edit: decoding a year takes minutes inside the job
(about 800 fields a second here: 3-4 min for an NCEP year, about 9 min for an ECMWF one; the job's limit is 50 min),
and the cache step saves a fresh copy of `raw/` every run (by the end about 1.2 GB for ECMWF at the test's 272 bytes a
field, NCEP not measured, perhaps 0.4 GB: the same in total as with monthly requests).

When: the job is due at minute 23 of every even hour UTC and takes about a minute; push between runs. Sooner is better:
with the old script on the branch, the run that writes the test also starts sending monthly requests. The conversion keeps
those (they are in the queue), but each then holds a slot for one month only. After the switch
`python3 tigge_fetch.py plan` on the branch must print "all plans: 100 months, 81 requests" and
`test_2019-02-01  pf_sfc=downloaded pf_pl=submitted cf_sfc=downloaded cf_pl=submitted` (or further along).

Worth one call before or right after the switch, by whoever may call the service: `python3 tigge_fetch.py cost
ncep/w2008 pf_sfc` and `... cost ncep/a2008 cf_sfc`. The answer comes at once and settles whether the service takes a
list of months and years as written and what it counts them as, without waiting half a day for the first request.

## 8. Proof (all offline; files in `tigge_fast/proof/`)

The pretend service allows 2 queued requests (a third is rejected, as the real one does), takes a request as year x
month x day lists, returns every real day of it as made-up GRIB of the right shape, and counts any request for a day on
the skip lists. The decode proof uses the full lead hours; the runs against the pretend service use fewer lead hours so
that many rounds run in minutes (4 + 3, and 1 + 1 for the whole plan): the logic is the same, only the row counts are smaller.
In every run: never more than 2 queued, no day of the skip lists asked for.

| file | what it shows |
|---|---|
| `plan.txt` | the new request list with day and field counts, from the new state: 81 requests, 41 rounds |
| `request_examples.txt` | the exact requests: NCEP Nov-Dec 2007, the winter months of 2008, the control request for 2008-2014, December 2015 with its gaps, the pieces of 2015 and 2016, ECMWF, the test |
| `migrate_proof.txt` | the state change. The 4 test requests byte for byte (statuses, job ids; the block of text in the two files identical, 4,884 bytes); 400 monthly requests replaced by 81; every month has exactly one request for each of its 4 parts; the new requests ask for exactly the days the monthly ones did, each once (NCEP 1,484 / 1,496, ECMWF 1,513), none from the skip lists; no bigger request has the name or file name of a monthly one; the new script leaves the new state unchanged; replacing only the script and letting it convert the old state gives the same state; a monthly request already sent by the old script is kept and not asked for twice |
| `decode_proof.txt` | one made-up NCEP request (4 files) holding November AND December 2007 -> two CSVs, **36,540 and 37,758 rows** (30 and 31 days x 21 members x 58), every row in the file of its own month, each file **byte for byte what the OLD script writes from one-month files** of the same days; December alone from the two-month files; March 2016 from parts of different sizes (28 days of precipitation from its own request, temperature from the Jan-Mar request): 35,238 rows; a field of a month the file is not for refused; a field left out listed as a short day in its own month only; the ECMWF test: 2,958 rows, same bytes from the old and the new script |
| `sim_full.txt`, `summary_full.txt` | the whole plan to its end: 81 requests in 42 rounds (round 1 is the test finishing), all 100 months written with the expected rows, no short day. NCEP winters complete after rounds 5, 6, 7, 8, 9, 10, 11 (seven winters), then 17, 22, 28; ECMWF after 32 .. 40 and 42 |
| `sim_refuse.txt` | the first big request refused once when sent with "request too large": cut, the smaller one sent in the same run, the next in line goes, the requests of that kind not yet sent are cut the same way, nothing lost |
| `sim_limit.txt` | a cost limit that only a year of perturbed precipitation exceeds (403 "cost limits exceeded"): that kind goes on in halves, the other three kinds as they were; 2 winters complete after 7 rounds |
| `sim_nolist.txt` | a service that refuses every list of months ("month must be a string"): the plan goes down to single months by itself, always at the moment of sending, so no queue time is lost: 11 refusals over 9 rounds, at most 6 in one run, both slots full after every round |
| `sim_bdpost.txt`, `sim_bdrun.txt` | a service that will not pass over a 31 November, saying so when the request is sent / when it runs ("invalid date 20071131"): the plan re-cuts itself to months of equal length (`ncep/w2008e` = Jan + Mar + Dec, February and November alone) and goes on |
| `sim_fsize.txt`, `sim_fshape.txt`, `sim_fplain.txt`, `sim_fail2.txt` | failures when the request runs. "request too large": smaller ones for that kind. "invalid date": as above. No reason given, once ("MARS server busy"): sent once more, works, the first winter is complete in the same round as without the failure plus one. No reason, every time: cut down after the second failure |
| `sim_wipe.txt` | a fresh machine every round (the downloaded files gone): they are fetched again and the months are still written |
| `sim_slow_on.txt`, `sim_slow_off.txt` | one test request stuck in the queue for 3 rounds: with `interleave` 3 plan requests go out in that time and the test is still written when it finishes; without, none (the old behaviour) |
| `sim.py`, `make_fake.py`, `decode_proof.py`, `migrate_proof.py`, `run_sims.sh` | the scripts. `make_fake.py` writes the same bytes as the earlier proof's maker (checked), about five times faster |

`before/` holds the branch's script, state and the workflow file as they were taken; `meta/` the catalogue files read.

## 9. Not known until the first big request has run

- whether the service accepts a list of months (and of years, for the control requests) when the request runs; the old
  monthly plan had the same open question for its list of days;
- whether it passes over days that do not exist;
- what the cost check makes of a product, and of NCEP's perturbed members;
- how long a year-sized request runs, whether there is a limit on that, and how long a result is kept;
- whether the queue serves a big request later than a small one (the control request of 40 fields waited 1 h 19 min,
  the perturbed ones 5 h and more than 13 h: three requests, no rule can be read from that).
In each of the first three cases the script falls back by itself as in section 3.
