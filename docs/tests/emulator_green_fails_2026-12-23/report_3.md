# Emulator check failures, run B (51473734277) - investigator 3

Read-only. Nothing was changed (no edits to the tree, no commits, no database writes; SELECT only).
Paths: logs are in `<scratch>/logs/`, test code in
`<scratch>/e2e_src/e2e/`, app code in `.../e2e_src/src/`.
Run B's trip time was Wed 23 Dec about 5:46 PM to 6:35 PM in Jackson; Teton Live and the robot trip both end Thu 24 Dec,
so only one day was left ahead and "today" was already over.

Short answer: none of the ten failures shows the app doing something wrong for the person using it. Eight are the test's
own fault (five of them only bite on the practice trip's last evening), two are a dated assumption about the data.
Two things I saw on the way that DO look wrong in the app are listed at the end (not part of the ten).

---

## proof-NEWER6
1. Expects: when two rows on a day page overlap in time, the drive line between them says so ("overlap" or "arrives ... late").
2. On screen: Tue 22 Dec (a finished day, "This day is over") shows `6:30 AM Taggart Lake / 6:30 AM / 1:10 PM`, then the
   drive line `16 min`, then `7:00 AM Wister G Townhouse — Depart` (`51473734277_proof.log:447`). Check line: `:504`
   "'16 min' between 6:30 AM Taggart Lake (to 790) and 7:00 AM Wister G Townhouse — Depart: overlap not said".
3. Cause: **test out of date**.
4. Evidence: the app drops the overlap / late words on a finished day on purpose: `src/components/planner/DayTimeline.tsx:101-104`
   ("A drive into a row that is over ... is history: the minutes only, no amber late / overlap advice (sweep 2, A-3)";
   `past || over ? driveWords(drive, null) : ...`). The test's NEWER6 loop (`verify_buttons.py:6361-6385`) walks every day,
   finished ones included, and the same file has another check that demands the opposite (`sw2-no-amber-past`, line 5153).
   The overlap itself is real stored practice data: database (today, row last changed 1 Dec) has Teton Live 22 Dec
   Taggart Lake 6:30 AM for 400 min over the 7:00 AM Depart row. It could only start failing once 22 Dec became a finished day.
   Looked for a contradiction: a day still ahead would say the words (same code line), so the app has not lost them. **Sure.**
5. User sees a problem? No (a finished day showing plain minutes is the intended look).

## proof-R3-1
1. Expects: the temperature on a card of a day ahead equals a stored forecast reading taken within 50 minutes of the card's time.
2. On screen: `7:30 AM Glacier View Turnout, new time in T's plan ... 4°F ... T moves it from 1:45 PM` (`51473734277_proof.log:452`).
   Check line `:565`: "Glacier View Turnout at 7:30 AM: 4°F, readings near that time [(5, 'Chapel of the ')]".
3. Cause: **test-side** (wrong assumption in the test).
4. Evidence: the app borrows the day's reading nearest the card's time from ANY stop of the day within 20 km
   (`src/services/cardWeather.ts:43-60`). The test only fetches readings of photo stops
   (`verify_buttons.py:6650`, `if st['shoot']`). Database rows that were newest during the run (fetched 23:04 UTC 23 Dec; the
   next fetch was 02:04 UTC, after the run, so nothing changed between the app's read and the test's read):
   hotel row "Wister G Townhouse — Check Out" reading for 7:00 AM, middle of T's sources -15.75°C = 3.65°F -> **4°F**;
   Chapel reading for 8:00 AM, -14.9°C = 5.18°F -> 5°F. Both are exactly 30 min from 7:30; the app took the hotel row
   (first in the list, about 14.6 km away), the test never looked at it. The next card (Teton Point 8:30 AM, 5°F) matches the
   Chapel row, so the app is reading the same 23:04 data. Passed in run A because T's plan then had no card at 7:30
   (`51452502016_proof.log:560`: cards at 8:30 and 9:30). **Sure** (today's database keeps the old rows by fetch time).
5. User sees a problem? No. 4°F is a real stored reading for 7:00 AM close by.

## proof-R3-7
1. Expects: the Plans tab's plan for a day that is over shows no "N/10" number (and says "Day over").
2. On screen: the over day's plan reads `Wed 23 Dec ... Day over · 68 min driving ... 7:45a, Teton Point Turnout, Day over ...`
   with no number in it. The only "N/10" on the screen is the next day's chip: `Thu 24 Dec, forecast ¦ Thu ¦ 24 Dec ¦ 4/10 ¦ FORECAST`
   (`51473734277_proof.log:605`, same at `:721`). Check line `:720`: "over day 'Wed 23 Dec, over': numbers ['4/10']".
3. Cause: **test-side** (it read Thursday's chip number as Wednesday's).
4. Evidence: in the app every number in the plan body is switched off when the day is over (`src/components/planner/PlanView.tsx:353,362,366`,
   all behind `anyOver`), and the chip row prints a number only for days not over (`src/screens/planner/PlansTab.tsx:71`).
   Thursday's own number is 4/10, the same as the leftover. The test reads two screens (before and after a swipe,
   `verify_buttons.py:7250-7265`) and tries to subtract the chips' texts; one "4/10" survived. Only the first screen is in the
   log, so **I could not determine exactly why the subtraction missed one copy** (the second screen was not dumped). Identical in
   run A (`51452502016_proof.log:686-687`). **Likely** for the category; the exact slip is not determined.
5. User sees a problem? No.

## proof-LA-strip
1. Expects: on the Snake River Overlook stop page exactly one day tile is labelled ", the day you opened", and it is the day opened.
2. On screen: `Thursday 24 Dec: 46 percent chance, Toss-up, T goes at 10:45 AM at 45 percent, the day you opened. Show that d...`
   (`51473734277_proof.log:834`). Check line `:837`: "opened-day tiles []".
3. Cause: **test-side**.
4. Evidence: the test's screen reader cuts every button label at 90 characters (`e2e/crawl.py:113`, `[:90]`). In this label
   ", the day you opened" ends at character 97, so the cut label reads "... at 45 percent, the day you" and the test's
   search for ", the day you opened" (`verify_buttons.py:8434`) finds nothing. The label got this long because T's time differs
   from the row's ("T goes at 10:45 AM at 45 percent") and the weekday is "Thursday". Run A's label is 96 characters, same result.
   The test's own comment (line 8428) already knows about the 90-character cut. **Sure.**
5. User sees a problem? No. The tile is there and correctly marked.

## robot-tell-next-tab
1. Expects: after sending a note from a day's card, the trip page has a tab for the NEXT day, where the note should be listed.
2. On screen: the test used Thu 24 Dec (`51473734277_r1.log:493` "robot-tell-tab PASS Dec 24"), the note was understood and saved
   (`:496` "Thu 24 Dec only · Back at the hotel by 4 PM Thursday", `:497`), then `:498` "robot-tell-next-tab FAIL no tab Dec 25".
   The very next check passes: `:499` "robot-tell-on-card PASS the note is listed on the card".
3. Cause: **the day's data** (the practice trip is on its last day), through a gap in the test.
4. Evidence: the robot trip ends 24 Dec (database `trips.end_date`). Today's stops were over, so the test picked tomorrow = the
   last day (`robot_planner.py:293-294`). It then always opens "card's day + 1" (`robot_planner.py:760-761`) = 25 Dec, which is
   not a trip day. A few lines earlier the same function already handles the last day for the note's wording (lines 728-736)
   but not for this tab. **Sure.**
5. User sees a problem? No.

## dr-teton-readonly
1. Expects: on Teton Live (read-only on the emulator) the day review opens, a mark and a Save are tried, nothing reaches the
   server, and after Save the app comes back to the trip page.
2. On screen: everything held except "Save came back in None s" (`51473734277_r1.log:624`): writes blocked 4, app alive, server
   untouched. Yet the screen after Save IS the trip page: `Today is done ¦ 4 stops · none marked yet ¦ Review your day` (`:622-623`).
3. Cause: **test-side**.
4. Evidence: the test decides "still on the review" with `V.has(s, 'REVIEW YOUR DAY')` (`day_review.py:112-113`), and `V.has` ignores
   capitals and matches part of a text (`verify.py:44-46`). Because the save is blocked, the day stays unreviewed, so the trip
   page's own button still says "Review your day", which matches. The test therefore never sees itself leave the review
   (`day_review.py:750-757`) and fails the last term of line 769. On the robot trip the same helper works (`dr-save PASS ... back on
   the trip page True (5 s)`) because a real save changes the bar to "Wednesday reviewed". It only bites when the day reviewed is
   today (button "Review your day"); for an earlier day the button is "Review this day". The app's two blocked calls right after
   the tap (`:621`, day_review_save then planner_t_replan_one within 1 s) show the Save went through its normal steps. **Sure**
   that the test's check is wrong; how many seconds the app really took to come back is not in the log.
5. User sees a problem? No.

## o3-added-opens-day
1. Expects: tapping a dashed "T adds this" card opens the stop page on that day, with a header starting "T adds it ...",
   "T goes ... · your row is ..." or "Showing ...", and never "This visit is over".
2. On screen: `Thu 9:30 AM ¦ — 10:15 AM ¦ T goes Thu 9:30 AM · no row of yours ahead ¦ ... ¦ Cunningham Cabin ¦ ... ¦ T · THU 24 DEC ¦ Toss-up ¦ 45%`
   (`51473734277_o3.log:585`); check line `:586`.
3. Cause: **test out of date** (the test's list of accepted wordings is missing one the app uses on purpose).
4. Evidence: the app's header has three endings: "your row is ...", "not on a day of yours", "no row of yours ahead"
   (`src/screens/StopDetailScreen.tsx:257-263`). The test accepts only the first (`verify_buttons.py:4054`); "T adds it" no longer
   exists anywhere in the app code. "No row of yours ahead" is true here: database (today) has Cunningham Cabin on Teton Live
   only on 19 and 20 Dec, both past. The page opened on the right day and time, and "visit is over" appears nowhere in the log.
   This wording shows up once all your own rows of the place are behind you, i.e. late in the practice trip. **Sure.**
5. User sees a problem? No.

## wg-cloud-mark
1. Expects: the weather grid's first screen has at least one small cloud mark ("Fine in cloud") beside a tier letter, and no
   "Fine in cloud" text line.
2. On screen: check line `51473734277_o3.log:609` "0 cloud marks, 0 text lines". The mark IS drawn, on the last row: the
   by-the-hour dump has `Emily's Pond Levee. Open its stop page ¦ C ¦ <cloud glyph U+F25D> ¦ Emily's Pond Levee` (`:624`), while
   `Swan Lake–Heron Pond Loop ... ¦ B ¦ Swan Lake–Heron Pond Loop` has none.
3. Cause: **test-side** (reads one screen only; its note about the data is dated).
4. Evidence: the check looks only at the first captured screen (`verify_buttons.py:4357-4359`); its comment says "Teton Live has
   Swan Lake / Emily's Pond marked". Database (today; rows last changed 7 and 8 Dec, before both runs): only Emily's Pond Levee
   is fine-in-cloud (`needs_peaks = false`); Swan Lake is not any more. Emily's Pond is tier C, the 17th and last of 17 rows;
   the first screen holds about 13 rows (39 checked cells / 3 per row, `:617`). The app still draws the mark
   (`src/screens/WeatherGridScreen.tsx:205`). **Likely** (the first screen's dump is cut at 90 texts, so "row 17 is below the
   first screen" is worked out, not read directly).
5. User sees a problem? No.

## wg-real-3-days
1. Expects: the real trip's weather grid shows its first three days as "No forecast" (three of them).
2. On screen: `Weather ¦ 5 sources ¦ Mon 28 Dec to Wed 30 Dec · forecast Wed 4:04 PM ¦ Tue: 4 of 5 sources (no France) · Wed: 4 of 5 sources (no France) ¦ ... ¦ MON 28 › ¦ AM ¦ MID ¦ P...`
   (`51473734277_o3.log:650`), check line `:651`.
3. Cause: **the day's data**.
4. Evidence: the test's own comment (`verify_buttons.py:4481`) says the check relies on "the real trip, whose first 3 days have no
   forecast yet". The real trip now starts in five days (database: day 0 is Mon 28 Dec), so the forecast reaches it and the grid
   shows real numbers. The next check in the same block already knows this: `:653` "wg-real-no-key SKIP the real trip has a
   forecast day now". The three-day layout itself is there (Mon 28 to Wed 30). **Sure.** It will keep failing until the trip is over.
5. User sees a problem? No (a forecast showing is what should happen).

## offo3-tcard-number
1. Expects: with no signal, a PHOTO stop's page shows T's number from the saved plan (or says why there is none).
2. On screen: the test opened a hotel row: `INFO o3 offline stop: 7:04 AM Wister G Townhouse — Check Out` (`51473734277_off.log:453`);
   its page says `Not a photo stop: T gives it no chance.` (`:461`, check line `:462`).
3. Cause: **test-side** (it tapped the wrong row).
4. Evidence: the row picker skips rows whose label has Motel / Hotel / Depart / Arrive / JAC ... (`verify_buttons.py:4104`), but not
   "Check Out" or "Townhouse". Today was done, so the test used tomorrow (`:448` "today is done, using tomorrow"), the trip's last
   day, whose first row is the check-out row; on other days that row is "... — Depart", which is skipped. The app's answer for a
   hotel row is correct. **Sure.**
5. User sees a problem? No.

---

## Failed in run A, passed in run B (one line each)
- **spot-done-photo**: test-side, guess. After opening photo 1's finished result and pressing Back, the test no longer found the
  photo viewer (only 1 photo tried, `51452502016_fo.log:451-469`); run B took the other path through photo 2.
- **o3-settings-open**: test-side, guess. The "Stop settings:" row was not on the screen the test tapped from ("no settings
  summary row", `51452502016_o3.log:518`); the same page in run B had it. No screen dump to say more.
- **wg-fo-fewer**: the day's data, sure. Faroes grid showed Wed 23 to Fri 25 with all 8 sources on every day, so no "N of 8"
  line (`51452502016_o3.log:680-681`); in run B the window had moved to Thu-Sat and Sat had 6 of 8.
- **tell-button-on-card**: test-side timing, sure. At 3:52 PM the test opened today (its rule switches to tomorrow only from
  5 PM, `verify_buttons.py:297`), but the app already showed "Today is done" (last stop ended 12:05 PM), which has no Tell T
  (`51452502016_p1.log:468-470`). Run B ran after 5 PM and used Thu 24.
- **proof-N5-7**: test out of date, sure, and it will come back. Run A's day weather counted sources ("Afternoon: 4 of 6 say
  peaks hidden") and the app's explaining line now reads "6 weather sources this day (one with no forecast, or a copy of
  another, is left out)."; the test still looks for "N weather sources for this day. The count can change"
  (`verify_buttons.py:7455`). Run B had no count, so the check was skipped, not fixed.
- **proof-R3-4c**: the day's data (time of day), likely. At 3:47 PM T's plan for today still had T.A. Moulton Barn to 5:00 PM,
  so the Accept bar warned "T's plan ends after sunset: Wed ..." while the test counts today as finished and expected no such
  line (`51452502016_proof.log:521`); by run B that visit was over. Not checked: whether offering a visit on a day the page
  calls "done" is itself odd.
- **proof-X6** and **proof-S11**: test-side timing, likely. The Feeds page still said "Loading…" when it was read, so no camera
  cards (`51452502016_proof.log:690-696`); loaded fine in run B. S11 reuses the same read.

## Seen on the way, not part of the ten (these the person WOULD see)
- **"After sunset" on morning rows of finished days.** Tue 22 Dec `6:30 AM Taggart Lake ... Not marked ¦ After sunset` and
  `7:30 AM Snake River Overlook ... After sunset` (`51473734277_proof.log:447`); Wed 23 Dec `7:30 AM Elk Ranch Flats ... After sunset`
  (`51473734277_r1.log:623`). Sunrise was 7:54 AM. `afterSunset()` (`src/components/planner/DayTimeline.tsx:54-59`) is true whenever
  the sun is down at the row's start, before sunrise included, and the history card prints "After sunset" for it (lines 291-307).
  App problem, sure about the wording; no check tests it.
- **Two temperatures for the same visit.** Cunningham Cabin at T's Thu 9:30 AM: trip-page card `13°F` (`51473734277_proof.log:454`),
  its stop page `Weather at 9:30 AM: 19°F ... Numbers: Snake River Overlook's fore...` (`51473734277_o3.log:585`), read six minutes
  apart on the same forecast. The card borrows the reading nearest in time (10:00 AM), the stop page seems to borrow Snake River
  Overlook's noon reading. Not looked into further: cannot tell which is intended.

## What I could not determine
- R3-7: exactly why one "4/10" survived the test's chip subtraction (second screen not in the log).
- wg-cloud-mark: the first grid screen's full row list (dump cut at 90 texts); "about 13 rows" is inferred.
- dr-teton-readonly: how long the app really took to return after the blocked Save.
- Database facts are today's (24 Dec about 09:35 UTC). I relied on them for: Teton Live 22 Dec stops, the weather rows (kept by
  fetch time, so the rows of the run are still there), the fine-in-cloud settings (last changed 7-8 Dec), trip dates.

## Summary table
| check | cause category | one-line why | sure/likely/guess | user sees a problem? |
|---|---|---|---|---|
| proof-NEWER6 | test out of date | App drops overlap words on finished days on purpose; the check still wants them on Tue 22 (now finished) | sure | no |
| proof-R3-1 | test-side | App borrowed the hotel row's 7:00 AM reading (4°F); the test only looks at photo stops' readings (5°F) | sure | no |
| proof-R3-7 | test-side | The "4/10" is Thursday's day chip, not the over day's plan; the app prints no number on an over day | likely (exact slip not found) | no |
| proof-LA-strip | test-side | The test cuts labels at 90 characters; ", the day you opened" ends at character 97 | sure | no |
| robot-tell-next-tab | the day's data | Card's day was the trip's last day (24 Dec); the test looks for a 25 Dec tab | sure | no |
| dr-teton-readonly | test-side | "Still on the review?" matches the trip page's own "Review your day" button after the blocked Save | sure | no |
| o3-added-opens-day | test out of date | App says "T goes Thu 9:30 AM · no row of yours ahead" (true, by design); the test does not accept that ending | sure | no |
| wg-cloud-mark | test-side | Only Emily's Pond is fine-in-cloud now and it is the last of 17 rows; the test reads the first screen only | likely | no |
| wg-real-3-days | the day's data | The real trip is 5 days away, so its first 3 days now have a forecast; the check assumes none | sure | no |
| offo3-tcard-number | test-side | The test opened the hotel "Check Out" row (last day's first row), not a photo stop | sure | no |
