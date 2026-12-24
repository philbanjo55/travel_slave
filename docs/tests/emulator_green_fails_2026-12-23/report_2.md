# Why the ten emulator checks failed in run B (51473734277) — investigator 2

Read-only. Nothing was changed. Database: SELECT only.

**Bottom line:** none of the ten failures is something the person using the app would see as wrong. Nine are faults or
stale expectations in the test; one (wg-real-3-days) is the calendar catching up with an assumption the test made.
One small app wording fault turned up on the way that is NOT one of the ten (see "Seen on the way").

Notes on the material
- The test tree in `e2e_src` is at run A's commit (9d5e5c8, 22:23 UTC). Run B ran dd67061 (00:31 UTC). The only test
  difference is 16 added lines of `cam410-*` checks at `verify_buttons.py` line 3272, so the code of all ten checks is the
  same; line numbers below are the tree's (add 16 for run B after line 3272). The app differences between the two are
  laptop-layout only and touch none of the words these checks read.
- Log lines are given as `file:line`. "B" = `logs/51473734277_*.log`.
- The checks are in the reverse of the brief's order, as asked.

---

## 1. dr-teton-readonly

1. **Expects:** on Teton Live (read-only on the emulator) the day review opens, a mark and a Save are tried, nothing
   reaches the server, and after Save the screen leaves the review and returns to the trip page.
2. **On screen:** everything happened as it should. B `r1.log:622`: `said ['blocked by emulator test (read-only)']; Save
   'Save and plan tomorrow | Save ' back in None`. `r1.log:623` (the next screen read, with no Back pressed in between) is
   the trip page: `🧪 Teton Live ¦ … ¦ Today is done ¦ 4 stops · none marked yet ¦ Review your day`.
   `r1.log:624`: `writes blocked 4 (mark 2); Save came back in None s; app alive True; server untouched True`.
3. **Cause:** `test-side`.
4. **Evidence (sure):** the test decides "still on the review" with `on_review` = `V.has(s, 'REVIEW YOUR DAY')`
   (`day_review.py:112`), and `V.has` compares in lower case (`verify.py:44-46`). The trip page's own button reads
   "Review your day", so the trip page counts as "still on the review" and the wait loop (`day_review.py:752-759`) can
   never see the return. The app did leave: the blocked save is logged at 01:32:54.754 and the re-plan call that
   follows it at 01:32:55.539 (`r1.log:621`); `DayReviewScreen.tsx:205-227` goes back right after those. Every other part
   of the check's condition was true. It only bites when the reviewed day is today (button "Review your day"), i.e. on
   runs after today's stops are over; an earlier day's button reads "Review this day" and does not collide. Run A failed
   the same way (`51452502016_r1.log:612-614`).
5. **User sees a problem?** No.

## 2. robot-tell-next-tab

1. **Expects:** after sending a Tell T note about the next day, the day tab of "the day after the card" can be opened.
2. **On screen:** B `r1.log:498`: `CHECK robot-tell-next-tab FAIL no tab Dec 25`. The trip header reads
   `DEC 18 — DEC 24, 2026`; the card was Thu 24 Dec (`r1.log:493` `robot-tell-tab PASS Dec 24`); the note was read as
   `Thu 24 Dec only · Back at the hotel by 4 PM Thursday` (`r1.log:496`); the next check, `robot-tell-on-card`, PASSED
   (`r1.log:499`).
3. **Cause:** `test-side` (shows up on `the day's data`: only when the card is the trip's last day).
4. **Evidence (sure):** at 18:02 trip time today was over (`r1.log:491`), so `day_choice` took tomorrow, Dec 24
   (`robot_planner.py:293-294`), the robot trip's last day (database: end_date 2026-12-24). The test already knows this
   case for the note's wording: it names the card's own day when the day after is off the trip
   (`robot_planner.py:724-731`). But a few lines later it opens `date + 1 day` with no such cap
   (`robot_planner.py:761-762`), and Dec 25 is not a trip day. Run A the same (`51452502016_r1.log:492`).
5. **User sees a problem?** No. The note was saved, shown on the right card, and removed.

## 3. proof-LA-strip

1. **Expects:** on Snake River Overlook's stop page, exactly one day tile is labelled ", the day you opened", it is the
   day opened, and no tile claims "best day".
2. **On screen:** the tile is there and right. B `proof.log:838` (and 834):
   `Thursday 24 Dec: 46 percent chance, Toss-up, T goes at 10:45 AM at 45 percent, the day you opened. Show that d`.
   The check line (`proof.log:837`): `opened-day tiles []; best-day tiles []`.
3. **Cause:** `test-side`.
4. **Evidence (sure):** the check reads the tiles from the test's list of tappable things, and that list cuts every label
   at 90 characters (`crawl.py:113`, `' | '.join(texts(n))[:90]`). In this label ", the day you opened" starts at
   character 77 and ends at 97, so the cut label ends "…45 percent, the day you" and the test's search for
   `', the day you opened'` (`verify_buttons.py:8434`) finds nothing. The label got this long when "T goes at H:MM at NN
   percent" was added to it (`StopTCard.tsx:370`); any opened day that is still ahead and that T visits is too long. A day
   that is over is short enough (run A, another stop: `Sunday 20 Dec: over, not marked, the day you opened`). The test's
   own comment at 8427-8428 blames the 90-character cut on the screen reader; it is the test's own cut. Run A the same
   (`51452502016_proof.log:812-813`).
5. **User sees a problem?** No.

## 4. proof-R3-7

1. **Expects:** in the old Planner's Plans tab, the plan of a day that is over shows no "N/10" number and says "Day over".
2. **On screen:** the over day shows no number. B `proof.log:721`: `… Wed 23 Dec, over ¦ Wed ¦ 23 Dec ¦ OVER ¦ Thu 24 Dec,
   forecast ¦ Thu ¦ 24 Dec ¦ 4/10 ¦ FORECAST ¦ Wed 23 Dec ¦ This day ¦ … ¦ Day over · 68 min driving ¦ 7:45a, Teton Point
   Turnout, Day over …`. The only "4/10" is on Thursday's day chip (a day still ahead). Check line (`proof.log:720`):
   `over day 'Wed 23 Dec, over': numbers ['4/10']`.
3. **Cause:** `test-side`.
4. **Evidence:** sure that the number is Thursday's chip and not the over day's; likely on exactly why the test's filter
   missed it. The test reads the over day on two screens (before and after one swipe up) and removes the day chips'
   texts using the chips it finds as tappable things (`verify_buttons.py:7246-7265`). The saved pictures show the
   difference between the two screens: `e2e_shots` run `51473734277-proof` seq 377 has the chip strip on screen; seq 379
   (after the swipe) has the strip scrolled away under the page header. The strip is part of the scrolling page
   (`PlansTab.tsx:60-75`). Yet the text read after the swipe still lists the chips' texts (`proof.log:604`, same scrolled
   state: `Thu 24 Dec, forecast ¦ Thu ¦ 24 Dec ¦ 4/10 ¦ FORECAST`). The test's list of tappable things drops anything
   under 8 pixels high or wide (`crawl.py:107`); its list of texts does not. So the hidden chip's "4/10" stays in the
   texts of the second screen while its chip is no longer there to remove it by: exactly one "4/10" left, which is what
   the check reports. I could not confirm the hidden chip's size (the screen's XML is not saved). The app's rule is in
   `PlanView.tsx:361-362` ("a day that is over has no number"). Run A the same (`51452502016_proof.log:686`).
5. **User sees a problem?** No.

## 5. proof-R3-1 (failed only in run B)

1. **Expects:** a stop card's temperature is a stored weather reading taken within 50 minutes of the time the card shows.
2. **On screen:** B `proof.log:566`: `7:30 AM Glacier View Turnout, new time in T's plan ¦ 7:30 AM ¦ 8:00 AM ¦ Glacier
   View Turnout ¦ GOD ¦ 4°F · sources unsure about the peaks · T moves it from 1:45 PM`. Check line (`proof.log:565`):
   `4°F, readings near that time [(5, 'Chapel of the ')]`.
3. **Cause:** `test-side` (brought out by `the day's data`: T's new plan moved the stop to 7:30 AM).
4. **Evidence (sure):** Glacier View's own reading is for its own time on the list (1:45 PM), so for T's 7:30 AM the app
   borrows the day's reading nearest in time from a stop within 20 km (`cardWeather.ts:47-63`), looking at every stop of
   the day in list order (`TripScreen.tsx:660-664`), hotel rows included. Stored rows from the fetch the phone had
   (fetched 2026-12-23 23:04 UTC; these rows are kept, so this is the run's own data, not today's):
   - Wister G Townhouse — Check Out (7:04 AM, hotel row, 14.6 km away): reading for 7:00 AM, middle of T's sources
     −15.75 °C = 3.65 °F → **4°F**
   - Chapel of the Transfiguration (7:30 AM, 4.8 km away): reading for 8:00 AM, −14.9 °C = 5.18 °F → **5°F**

   Both are exactly 30 minutes from 7:30. The app keeps the first one it meets (the hotel, first on the list) → 4°F. The
   test only loads readings of photo stops (`verify_buttons.py:6650`, `if st['shoot']`), so it knows only the Chapel's
   5°F and calls 4°F wrong. In run A T's time for this stop was 9:30 AM, one photo stop's reading matched, and it passed
   (`51452502016_proof.log:560`).
5. **User sees a problem?** No. 4°F is a real reading for that hour. (A nit, not a fault: on an exact tie in time the app
   takes the first stop on the list rather than the nearer place; here that is 1°F.)

## 6. proof-NEWER6

1. **Expects:** when two rows on a day's list overlap in time, the drive line between them says so ("overlap").
2. **On screen:** B `proof.log:447`, Tuesday 22 Dec (a finished day, "This day is over."):
   `6:30 AM Taggart Lake ¦ 6:30 AM ¦ 1:10 PM ¦ Taggart Lake ¦ B ¦ Not marked ¦ After sunset ¦ ¦ 16 min ¦ 7:00 AM Wister G
   Townhouse — Depart`. Check line (`proof.log:504`): `'16 min' between 6:30 AM Taggart Lake (to 790) and 7:00 AM Wister G
   Townhouse — Depart: overlap not said`.
3. **Cause:** `test out of date`.
4. **Evidence (sure):** the app shows only the minutes on a finished day on purpose: `DayTimeline.tsx:100-104`, "A drive
   into a row that is over … is history: the minutes only, no amber 'late' / 'overlap' advice (sweep 2, A-3: finished
   days kept 'overlap by 5h 45m' under 'This day is over')". The test's loop over drive lines does not skip finished days
   (`verify_buttons.py:6364-6383`). The practice trip's Tuesday has a 6:30 AM, 400-minute Taggart Lake row ahead of the
   7:00 AM hotel row, so the check fails on every run once that Tuesday is over. Run A the same
   (`51452502016_proof.log:499`).
5. **User sees a problem?** No.

## 7. offo3-tcard-number

1. **Expects:** with no signal, a photo stop's page still shows T's chance number from the saved plan (or says why it has
   none), never "no chance".
2. **On screen:** the test opened a hotel row. B `off.log:453`: `INFO o3 offline stop: 7:04 AM Wister G Townhouse — Check
   Out | 7:04 AM | 🏨`. Its page says, rightly, `Not a photo stop: T gives it no chance.` (`off.log:461-462`).
3. **Cause:** `test-side` (shows up on `the day's data`: the day used is the trip's last day).
4. **Evidence (sure):** the stop picker skips hotel-type rows by a word list
   (`verify_buttons.py:4104`: `Wyoming|Skinny|Jenny|Sleep|Motel|Hotel|Inn\b|Lodge|Depart|Arrive|Return|Dinner|JAC`).
   Thursday's first row is "Wister G Townhouse — Check Out", which has none of those words (the other days say
   "— Depart"), so it is taken as a photo stop. Today was over, so the test used Thursday. Run A the same
   (`51452502016_off.log:450, 462`).
5. **User sees a problem?** No.

## 8. wg-real-3-days

1. **Expects:** the weather grid of the real trip shows three days that all say "No forecast" (written when the real
   trip was too far away for any forecast).
2. **On screen:** three days, with forecasts. B `o3.log:650`: `Weather ¦ 5 sources ¦ Mon 28 Dec to Wed 30 Dec · forecast
   Wed 4:04 PM ¦ Tue: 4 of 5 sources (no France) · Wed: 4 of 5 sources (no France) ¦ … ¦ Glacier View Turnout Mon morning:
   65%`. Check line `o3.log:651`.
3. **Cause:** `the day's data`.
4. **Evidence (sure):** the check counts texts equal to "No forecast" and wants 3 (`verify_buttons.py:4490`); its comment
   (4482) says "the real trip, whose first 3 days have no forecast yet". The trip is now 4-5 days away and inside the
   forecast. The test's own next line agrees: `wg-real-no-key SKIP the real trip has a forecast day now` (`o3.log:653`).
   The 3-day layout itself is there (Mon, Tue, Wed columns). This will fail on every run from now until the trip. Run A
   the same (`51452502016_o3.log:675`). (Aside: the grid and the database start the real trip on Mon 28 Dec; the brief
   says 29 Dec.)
5. **User sees a problem?** No.

## 9. wg-cloud-mark

1. **Expects:** on the weather grid, a "fine in cloud" stop carries a small cloud mark by its tier letter (and no
   "Fine in cloud" text line).
2. **On screen:** the first screen of the grid has no such stop on it. B `o3.log:609`: `0 cloud marks, 0 "Fine in cloud"
   text lines`. The mark is drawn where it belongs: in the same run's by-the-hour view (`o3.log:624`) the row reads
   `Emily's Pond Levee. Open its stop page ¦ C ¦ <icon> ¦ Emily's Pond Levee`, while its neighbours have no icon
   (`Elk Ranch Flats. Open its stop page ¦ C ¦ Elk Ranch Flats`).
3. **Cause:** `test-side`.
4. **Evidence (likely):** the check looks only at the first screen read (`verify_buttons.py:4355-4359`, `g.root`).
   Rows are sorted by tier, GOD first (`weatherGrid.ts:125-133`). The saved picture of that first screen (`e2e_shots` run
   `51473734277`, seq 5) shows the "T's record · this round" card and four source rows on top, then GOD, S and A rows down
   to Willow Flats Overlook; the B and C rows are below the screen. The only fine-in-cloud place on Teton Live is Emily's
   Pond Levee, tier C, the last of 17 rows (database, today's data, but these settings were last changed on 7 and 8 Dec:
   Emily's Pond `needs_peaks = false`; Swan Lake, which the test's comment also names, is `true` since 7 Dec). The mark
   uses the same row code in both views (`WeatherGridScreen.tsx:196-209`). Not determined: whether the test would find the
   mark by its label even with the row on screen (the label is not in the logs), which is why this is "likely" and not
   "sure". Run A the same (`51452502016_o3.log:633`).
5. **User sees a problem?** No.

## 10. o3-added-opens-day

1. **Expects:** tapping a dashed "T adds this" card opens the stop page on the day tapped from, with a line starting
   "T adds it …", or "T goes … · your row is …", or "Showing …", and never "This visit is over".
2. **On screen:** the page opened on the right day with the app's current words. B `o3.log:585`: `Thu 9:30 AM ¦ — 10:15 AM
   ¦ T goes Thu 9:30 AM · no row of yours ahead ¦ … ¦ Cunningham Cabin ¦ … ¦ T · THU 24 DEC ¦ Toss-up ¦ 45% ¦ CHANCE`.
   Check line `o3.log:586`.
3. **Cause:** `test out of date`.
4. **Evidence (sure):** the app's line is "T goes <day> <time> · " followed by one of three endings: "your row is …",
   "not on a day of yours", or "no row of yours ahead" (`StopDetailScreen.tsx:256-263`; the last case is described at
   134-135, dated 7 Dec 2026). The test accepts only the "your row is" ending (`verify_buttons.py:4054`); "T adds it" no
   longer exists anywhere in the app. Cunningham Cabin's own rows were on 19 and 20 Dec (over), so "no row of yours
   ahead" is the right ending. No "This visit is over" on the page. Run A the same, with T.A. Moulton Barn
   (`51452502016_o3.log:613`).
5. **User sees a problem?** No.

---

## Failed in run A, passed (or skipped) in run B — one line each

- **spot-done-photo:** in A the first photo's pill read "Find spot" although the server had a finished result, so the test
  took its other path, opened the result, pressed Back out of the photo viewer and then found no pill
  (`51452502016_fo.log:447-469`); in B the pill read "Your spot" at once. Test-side path; why the pill was not yet
  "Your spot" in A I could not tell.
- **o3-settings-open:** in A the "Stop settings:" row was not on the screen the test had read (it answered in 0.6 s
  without scrolling, `51452502016_o3.log:517-518`); the helper only moves a row it can already see. Test-side, likely.
- **wg-fo-fewer:** in A Faroes Live showed Wed-Fri with all 8 sources on all three days, so there was no "fewer sources"
  line to find (`51452502016_o3.log:680-681`); in B the window had rolled to Thu-Sat and Sat had 6 of 8. The day's data.
- **tell-button-on-card:** A ran at 3:53 PM trip time; the test only switches to tomorrow after 5 PM
  (`verify_buttons.py:297`) but the app already had today as done, and a done day has no Tell T
  (`51452502016_p1.log:469-470`); B ran at 5:58 PM and used Thursday. Test-side.
- **proof-N5-7:** the test wants the old words "N weather sources for this day. The count can change"; the app says
  "6 weather sources this day (one with no forecast, or a copy of another, is left out)." (`plannerWords.ts:78-80`,
  `51452502016_proof.log:452`). Test out of date. B did not pass, it SKIPPED, because Thursday's day weather had no
  "N of M say peaks" count that hour; it will fail again when it has one.
- **proof-R3-4c:** at 3:46 PM T's own plan for today still had T.A. Moulton Barn to 5:00 PM, so the Accept bar rightly
  warned about it, while the test counts today as finished and expects no warning (`51452502016_proof.log:521-522`);
  in B that visit was over and the check SKIPPED. Test-side, time of day.
- **proof-X6** and **proof-S11:** in A the Feeds page still said only "Loading…" 10 seconds after opening
  (`51452502016_proof.log:690-696`), so no camera cards were read; in B it loaded. The feeds call to the server had not
  answered in that time; whether the server was slow or the 10 s wait is too short I could not tell.

## Seen on the way (not one of the ten)

- **"After sunset" under morning rows on a finished day.** B `proof.log:447`: `6:30 AM Taggart Lake … Not marked ¦ After
  sunset` and `7:30 AM Snake River Overlook … After sunset`; `r1.log:623`: `7:30 AM Elk Ranch Flats … Not marked ¦ After
  sunset`. Sunrise there is 7:55 AM. `DayTimeline.tsx:54-59` (`afterSunset`) is true whenever the sun is down at the row's
  start, morning included, and the finished-row label at 293 / 307 always says "After sunset" (the cards ahead do tell
  "Before sunrise" apart, line 331). A person would see this. No check covers it.

## Could not determine

- R3-7: the hidden chip's size on the second screen (the XML is not saved); the cause above is the one reading that
  fits both the pictures and the single leftover "4/10".
- wg-cloud-mark: whether the mark's label reaches the screen read at all (never on screen in a logged read of the grid).
- Run A's Feeds "Loading…" and the "Find spot" pill: no server logs in the material.

## Summary

| check | cause category | one-line why | sure / likely / guess | user sees a problem? |
|---|---|---|---|---|
| dr-teton-readonly | test-side | "Still on the review?" is matched without regard to capitals, so the trip page's "Review your day" button counts as the review and the return is never seen | sure | no |
| robot-tell-next-tab | test-side (on the trip's last day) | Opens "card day + 1" = Dec 25, a day after the trip's last day (Dec 24) | sure | no |
| proof-LA-strip | test-side | The test cuts labels at 90 characters; ", the day you opened" falls past the cut on a day T visits | sure | no |
| proof-R3-7 | test-side | The "4/10" is Thursday's day chip, not the over day; after the swipe the chip is hidden but its text is still read, and the filter misses it | sure on the screen, likely on the mechanism | no |
| proof-R3-1 | test-side (T's new time) | App borrowed the hotel row's 7:00 AM reading (4°F); the test only knows photo stops' readings (5°F) | sure | no |
| proof-NEWER6 | test out of date | App shows only the minutes on a finished day on purpose; the test still wants "overlap" there | sure | no |
| offo3-tcard-number | test-side (last day's list) | Test opened the hotel row "Wister G Townhouse — Check Out", which its word list does not skip | sure | no |
| wg-real-3-days | the day's data | The real trip is now inside the forecast; the test expects three "No forecast" days | sure | no |
| wg-cloud-mark | test-side | Only the first screen is read; the one fine-in-cloud place (Emily's Pond Levee) is the last row, below the screen | likely | no |
| o3-added-opens-day | test out of date | App says "T goes Thu 9:30 AM · no row of yours ahead"; the test only accepts "… · your row is …" | sure | no |
