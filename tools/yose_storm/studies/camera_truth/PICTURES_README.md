# Camera truth: Yosemite Valley mornings, picture set

Built 24 Dec 2026. Pictures only, fetched and organised; nothing here is judged. All clock times in file names, captions and
`index.csv` are **PST (UTC-8) all year**, including summer-time days.

## What is here

| File / folder | What |
|---|---|
| `days.csv` | 299 days and why each is in the list (columns below) |
| `trips.csv` | the 22 trips the two rules would have flown (A0: 7, B: 15; the 7 A0 trips are also B trips or overlap them) |
| `index.csv` | 2093 rows = 7 wanted pictures x 299 days: date, source, slot (the hour wanted), clock_pst (the picture's own time), file, bytes, note |
| `img/<date>/<source>_<HHMM>.jpg` | 1910 pictures (326 MB); HHMM = the picture's own clock time, PST |
| `sheets/<date>.jpg` | 299 contact sheets, one row of 7 tiles (410 px each, 2,900 px wide): valley floor 08, 09, 10, 12, 15 h, then Turtleback 09, 12 h |
| `sheets_blind/<code>.jpg` + `blind_key.csv` | the same 299 sheets under random 4-letter codes, with the camera's own printed date / clock corner covered on the valley tiles |
| `work/` | every script, the fetch logs (`hd_log.csv`), the per-movie records (`hd/<date>.json`) and check pictures (`probe/`) |

Sources: `phenocam` = PhenoCam "ahwahnee" hourly stills; `halfdome` = a frame cut from the halfdome.net daily movie of the same
camera; `turtleback` = NPS air-quality camera on Turtleback Dome; `valley` = a wanted valley-floor picture that does not exist.

## Days (299)

| Why | Days |
|---|---|
| (a) strict prize day (the test's `payoff_strict`), winters 2006-07 to 2025-26 | 79 |
| (a) dry after 3 in+ of snow, loose reading (`payoff`) | 131 (includes all strict days; 52 are loose only) |
| (a) strict with the floor rule (`CONS`: Hetch Hetchy stands in only at 6 in+), marked in `prize_floor` | 63 (a subset of strict) |
| (b) a day of a simulated trip (decision morning, fly day, stay, last day + 1) | 132 |
| (c) storm windows | 65 |
| (d) control days (seed 20261224, drawn from 2,785 Nov-Mar days of winters 2006-07 to 2025-26 that are in none of the above) | 40 |
| **Total after removing repeats** | **299** |

Days in the list for one reason only: {'control': 40, 'dry_after_3in_loose': 42, 'trip': 76, 'storm_window': 17}.
57 of the 299 days are summer-time (PDT) days (mid-March on, April, early November).
The truth and the trips were taken by importing the project's own `chase.py`, `ab.py` and `arrive.py` (read only; the trips match
`results/arrive_main.txt` trip for trip). `ab.TR` gives the three prize readings; the code has no reading called "likely" for
the truth (that word is only a forecast level in `audit_table.py`), so "loose" is the reading marked.
A trip's days run from the decision morning to the stay's last day + 1, where the stay is `arrive.stay()` (through the aimed
clear day + 1, and up to 3 more days when no strict prize came).

## Pictures

| Source | Pictures | Missing | MB kept |
|---|---|---|---|
| PhenoCam stills (valley floor) | 822 | 0 | 172 |
| halfdome.net movie frames (valley floor) | 595 | 0 | 92 |
| valley floor, no picture | 0 | 78 | 0 |
| NPS Turtleback | 493 | 105 | 61 |
| **All** | **1910** | **183** of 2093 wanted | 326 |

Valley-floor source by day: {'none': 12, 'halfdome': 117, 'phenocam': 166, 'halfdome+phenocam': 4}.
Downloaded: PhenoCam 107 MB (843 stills + 190 day pages), NPS 41 MB (495 pictures + 299 day lists), halfdome.net 2145 MB.
PhenoCam stills wider than 1280 px were resized to 1280 (1296 px in 2015-2021, 2592 px from Dec 2021).

Notes in `index.csv` on pictures that exist: {'halfdome: FROZEN': 9, 'halfdome: clock fitted': 17, 'halfdome: clock read': 363, 'halfdome: picked by hand': 5, 'halfdome: time from the frame number': 210, 'phenocam: dark picture': 1, 'phenocam: min from the hour': 6, 'phenocam: thumbnail': 2, 'turtleback: min from the hour': 6, 'turtleback: near-uniform': 21}.

### Days with no usable valley-floor picture at 8, 9 or 10 AM (14)

"Usable" = a picture exists and is not dark and not from a frozen feed. Fog or cloud filling the picture counts as usable.

| Day | Why in the list | What is wrong | Valley pictures later that day | Turtleback pictures |
|---|---|---|---|---|
| 2006-11-01 | control | before both archives (movies start January 2007, PhenoCam 28 August 2008) | none | 0 |
| 2006-11-16 | control | before both archives (movies start January 2007, PhenoCam 28 August 2008) | none | 0 |
| 2009-03-05 | prize_strict|dry_after_3in_loose | camera down: the movie is one frozen picture | none | 0 |
| 2011-03-22 | dry_after_3in_loose | dark picture; printed clock could not be followed (reads agree 37%, 60 s a frame) | none | 0 |
| 2016-01-08 | prize_strict|dry_after_3in_loose|prize_floor | camera down: the movie is one frozen picture | none | 2 |
| 2018-03-11 | trip | no PhenoCam picture near this hour and halfdome.net has no Ahwahnee movie that day (no Falls movie either) | none | 0 |
| 2021-12-26 | prize_strict|dry_after_3in_loose|prize_floor | camera down: the movie is black | none | 2 |
| 2021-12-30 | prize_strict|dry_after_3in_loose|prize_floor | camera down: the movie is black | none | 0 |
| 2021-12-31 | dry_after_3in_loose | camera down: the movie is black | none | 0 |
| 2023-03-01 | trip|storm_window | frozen feed (the picture did not change for hours) | 1200, 1500 | 2 |
| 2023-04-01 | trip | camera down: the movie is one frozen picture | none | 2 |
| 2023-04-02 | trip | no clock and no clear first/last light (4 of 4 frames lit): frames not placed | none | 2 |
| 2023-04-03 | trip | camera down: the movie is black | none | 2 |
| 2023-04-04 | trip | camera down: the movie is one frozen picture | none | 2 |

Days with one or two of the three morning pictures missing or unusable (4): 2009-12-09 (0900), 2018-02-26 (0900/1000), 2018-02-27 (0800/0900), 2023-02-25 (1000).

Days with no Turtleback picture (48): 2006-11-01, 2006-11-16, 2007-02-24, 2007-03-01, 2007-03-08, 2007-03-28, 2009-03-05, 2010-01-23, 2010-01-24, 2011-03-22, 2012-12-24, 2012-12-27, 2015-04-26, 2015-12-14, 2015-12-15, 2017-01-19, 2017-01-20, 2017-01-21, 2017-01-22, 2017-01-23, 2017-01-24, 2018-03-11, 2018-03-15, 2018-03-16, 2018-03-17, 2018-03-18, 2018-03-19, 2018-12-02, 2018-12-03, 2019-01-21, 2019-02-10, 2019-02-11, 2019-11-24, 2019-11-25, 2021-01-22, 2021-01-23, 2021-01-24, 2021-01-25, 2021-01-29, 2021-01-30, 2021-01-31, 2021-02-01, 2021-02-03, 2021-03-12, 2021-03-16, 2021-03-31, 2021-12-30, 2021-12-31.

Days with no picture at all (6): 2006-11-01, 2006-11-16, 2009-03-05, 2018-03-11, 2021-12-30, 2021-12-31.
## Time zones: what each archive's clock is

Everything here is PST (UTC-8). What I found, and how:

- **PhenoCam file names are PST all year.** The clock printed in the stills agrees with the file name to 1-4 minutes on
  standard-time days and reads 58-60 minutes ahead on summer-time days (2010-2021: the camera printed PDT; the file name did not
  move). The 19:00 file of 12 Mar 2018 (a PDT day) is dark, as 19:00 PST is and 19:00 PDT is not. Checked by machine reading of the
  printed date and clock in 820 stills (all but two thumbnails): 682 carry a readable date and clock, 674 of them agree; the other 8 are reading errors (weekday and
  neighbours fit the file's day). No stale still found.
- **NPS Turtleback: `ImageCreateDateTime` is PST all year**; the archive's `LocalTimeString` gives the wall clock ("7:30 AM
  Pacific Daylight Time" for 06:30:00) and its own sun height fits PST.
- **halfdome.net movies: the clock printed in the frames is the camera's own, and it did not always follow the wall clock.**
  Each movie's reading was tested against the sun (the sun's height at the first and last daylight frame must be the same
  few degrees below the horizon, morning and evening):
  - 2007: PST all year (28 Mar and 2 Nov 2007 are summer-time days and print PST).
  - 2009-2012: wall clock (PDT in summer time), except 11 Mar 2012, when the camera's clock was put forward during the day
    (after 10:22 printed, before 12:51 printed); that day's five frames were picked by hand from zoomed clocks.
  - 2022 to Nov 2023: no clock in the frame. A full movie is 228-229 frames, one per 5 minutes of wall clock, frame 0 = 04:00.
    Calibrated on 4 Feb 2022, a day both archives have: the PhenoCam stills of 08, 09, 10, 12 and 15 h match movie frames 48, 60,
    72, 96 and 132 exactly. On summer-time days the start moves an hour earlier in PST, as first/last light confirms
    (2022-03-27, 2023-03-26 to 31). The feed itself changes only every 10-15 minutes, so a picture can be that much older than its time.
  - Dec 2023 on: a green label with the clock. The movie runs 00:59-22:22 by the wall clock; the label printed PDT in March
    and April 2024, but in March 2025 it stayed on PST until the 14th and was put forward that day at about 16:25 PST. Handled per movie.
- So: **on summer-time days the clock printed inside a picture can read one hour later than the caption.** The caption is right.

## Problems met

1. **halfdome.net files that are not that day.** A missing day answers HTTP 200 with an 867-byte HTML page (6 of 142 requests).
   Worse, 8 Ahwahnee movies exist but are black or one frozen picture (2009-03-05, 2016-01-08, 2021-12-26/30/31, 2023-04-01/03/04;
   2023-04-02 is 4 frames), and the movie filed under 2018-02-27 shows 23-24 Feb 2018 (the feed was stale). All are marked
   missing. The Falls movie was fetched for six of the dead days: frozen too. A frozen single picture looks like a good
   picture: only frame-to-frame identity or the printed date gives it away.
2. **Frozen stretches inside good movies (2022-23, no clock to show it):** 2023-02-25 from before 10:00 to after 15:00,
   2023-03-01 from about 07:10 to 11:30, 2023-03-08 from about 10:45 on, 2023-03-31 afternoon. The frames are bit-identical for
   hours. Flagged `FROZEN FEED` in `index.csv` and in the tile caption. For those years the printed date cannot be checked
   (there is none), so a whole-day stale movie that still varies would not be caught.
3. **The frame clocks.** Five overlay layouts over the years, tiny fonts in 2008-2012, a different label size and place in
   Jan-Feb 2024, Mar 2024 and 2025-26. Machine reading is exact for Dec 2023 on, good for 2007-08, poor for 2009-2012. Times were
   set by following the clock through the whole movie (longest forward-moving chain of readings), then, for the hard years, by
   taking the frame whose own clock two readings agree on. Checked by eye on zoomed strips for every 2007-2012 day. Six
   2009-2012 pictures keep a fitted time that may be off by up to about 20 minutes (caption has `~`).
4. **My own false alarm.** The machine reading confuses 5/6 and 3/8 in the small fonts; it called 2008-01-26 and 2012-02-16
   stale. Both print the right day when looked at. The date check is therefore advisory, and only 2018-02-27 was dropped on it.
5. **PhenoCam gaps.** 16 days in its range have no still at all, 16 have some hours missing, and on six 2011 days the archive
   kept only 160x120 thumbnails (movie frames used instead where they exist; 2 thumbnails remain). 2008-12-16 to 18 stills
   are 15-30 minutes off the hour. From Dec 2021 the PhenoCam still is the new wide camera and carries no printed date.
6. **NPS Turtleback gaps.** 48 days have no picture (2006-07 before the archive's winter coverage, and runs in Jan 2017,
   Mar 2018, Jan-Mar 2021), and on several days the archive holds only night or afternoon pictures. A picture more than 20
   minutes from the hour is noted; one nearer the other hour is not used twice. 21 Turtleback pictures are near-uniform grey
   (the camera is in cloud); the picture of 2021-12 is out of focus.
7. **Not fetched on purpose:** the movie for 7 PhenoCam days that have the 8, 9 and 10 AM stills but lack 12:00 or 15:00
   (those hours are marked missing), and anything before Jan 2007 (two control days in Nov 2006 have no picture at all).
8. `chase.py` reads `truth/camera_open_daily.csv.gz` into its "clear" test, so the strict prize list already leans on an
   earlier camera reading for 2007 on. The labels from this set are not fully independent of the list of days.

## halfdome.net: how gently, how long, how much

- One request at a time, at least 10 seconds between requests (its robots.txt asks `Crawl-delay: 10`; `/moviefiles/` is not
  disallowed). 144 requests in all: robots.txt, one header probe, 142 movie requests (136 movies, 6 "no movie" pages).
- 10:03 to 10:36 UTC, 33 minutes. **2,145 MB** pulled (130 Ahwahnee movies, 6 Falls movies). No error, no refusal. Speeds 0.4 to
  30 MB/s, median 10; 13 of the 122 larger files came at under 1.5 MB/s, scattered through the run, not a trend.
- Three movies already on disk from the earlier probe were reused, not fetched again (2023-03-02, 2024-03-04, 2026-02-20; 85 MB).
- Beyond the plain list: one calibration movie (2022-02-04, 10 MB, a PhenoCam day, to time the clockless movies), four 2011
  days where PhenoCam has only thumbnails, and the six Falls movies.
- Every movie was deleted after its frames were cut and checked; only the frames are kept.
- Cutting and clock reading took far longer than the download (about three hours of machine time, with several re-runs as the
  clock problems above turned up).

## What a labeller must know

- **Captions are PST.** A clock printed in the picture may read an hour later on summer-time days (57 of the 299 days).
- **`FROZEN FEED` in a caption** = the picture is hours old; do not label it. **`~` before a time** = the time may be off by up to
  about 20 minutes. A grey "no picture" tile = nothing exists for that hour.
- **The valley camera changed.** 2007-2010 movie frames 480x360, 2011-12 640x480 (soft, heavy compression); PhenoCam stills
  1024x768 (2008-2014) and 1296x960 (2015-Nov 2021), all the same view: Royal Arches / Washington Column on the left, Half
  Dome right of centre, meadow in front, a branch across the top left in some years. From Dec 2021: a new, sharper, wider 16:9
  camera a little to one side, with tree branches and dead leaves in the left foreground. Compare like with like.
- **Lens reflections:** the 2021+ camera shows a pink or white lozenge in the sky when the sun is near the frame. It is not a cloud.
- **Snow or water on the lens** shows as blur or a grey veil over part of the picture; **cloud down on the floor** gives an
  almost uniform grey picture with only the nearest trees.
- **At 08:00 PST in December and January the valley floor is in shadow** (the sun is up but behind the south wall): blue, dim
  pictures are normal and are not night. No picture in the set is a night frame except the dark ones noted in `index.csv`.
  From Dec 2023 the camera's night picture is grey infrared, not black.
- **Turtleback** (1,605 m) looks south-west down the Merced canyon, away from the valley: it shows the sky, and snow on trees
  and slopes at 1,600 m, not the valley floor. Its view changed in 2019 (tighter, the burned slope of the 2018 fire in front)
  and again in 2024 (16:9). A blank grey Turtleback picture means the camera is inside cloud, which is common on storm days.
- **Blind sheets** cover the printed date strip, but the picture style still gives away the era.
- The 12:00 and 15:00 tiles are there as a reference for how the day went on; the question is about 08-10.
