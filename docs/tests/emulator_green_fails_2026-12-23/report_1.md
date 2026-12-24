# Why the ten emulator checks failed (run B, 51473734277) — investigator 1

Read-only. Nothing was changed (no edits, commits, pushes or database writes; SELECT queries only).

Short answer: none of the ten failures shows something wrong in the app. All ten are the test's own doing; most of them
only show because the practice trip is on its last day (Wed 23 Dec evening in Jackson, "tomorrow" = Thu 24 = last day).
For one check (proof-R3-7) I could prove the screen is right but not find exactly why the test misread it.

Notes on the material
- Log files are in `<scratch>/logs/`. Below "B-o3:585" means
  `51473734277_o3.log` line 585; "A-" means `51452502016_`.
- The test tree `<scratch>/e2e_src` is at commit 9d5e5c8, which is what run A
  checked out (A-o3:109). Run B checked out dd67061 (B-o3:109). I compared the two (git diff, read only): run B only
  adds the `cam410-*` checks (16 lines after line 3272 of `e2e/verify_buttons.py`) and laptop-layout code. None of the
  ten checks' code differs. Line numbers below are from the tree as saved (add 16 for run B after line 3272).
- Run B ran 5:44–6:59 PM Jackson time on Wed 23 Dec. The app showed "Day 6, Wed Dec 23, today, done" and the test
  wrote "INFO o3: today is done, using tomorrow" (B-o3:564), so most checks ran on Thu 24 Dec, the practice trip's
  last day (trip row today: start 2026-12-18, end 2026-12-24).

---

## 1. o3-added-opens-day
1. Expects: after a tap on a dashed "T adds this" card, the stop page says "T adds it …", or "T goes … · your row is …",
   or "Showing …", and never "This visit is over" (`verify_buttons.py:4054`).
2. On screen (B-o3:585): `Thu 9:30 AM ¦ — 10:15 AM ¦ T goes Thu 9:30 AM · no row of yours ahead ¦ … Cunningham Cabin ¦ … T · THU 24 DEC ¦ Toss-up ¦ 45%`.
   Fail line B-o3:586. The page did open on the day tapped (Thursday) at T's time, with no "This visit is over".
3. Cause: test-side (wrong assumption), shows only with the day's data.
4. Evidence: the app has a fourth wording the test does not accept. `src/screens/StopDetailScreen.tsx:259-260` writes
   "no row of yours ahead" when the place has no row of yours still to come (rule 4 in `src/services/openVisit.ts`).
   "T adds it" is not in the app code at all. Database today: your Cunningham Cabin rows on the practice trip are on
   19 and 20 Dec only, both past on the 23rd (row dates as of today; rows last changed 1 Dec). On the last day a place T
   adds can never have a later row of yours, so this fails every time. Sure.
5. User sees a problem? No. The page shows the right day and time.

## 2. wg-cloud-mark
1. Expects: the weather grid shows at least one small cloud mark labelled "Fine in cloud" and no "Fine in cloud" text
   line (`verify_buttons.py:4357-4359`).
2. On screen: `CHECK wg-cloud-mark FAIL 0 cloud marks, 0 "Fine in cloud" text lines` (B-o3:609). The mark is in fact
   drawn: on the by-the-hour view the last row reads `Emily's Pond Levee. Open its stop page ¦ C ¦ [cloud glyph] ¦ Emily's Pond Levee`
   (B-o3:624; the character is U+F25D, the Ionicons "cloud-outline" icon used at `src/screens/WeatherGridScreen.tsx:205`).
3. Cause: test-side (it reads only the first screenful).
4. Evidence: the check reads one capture taken at the top of the grid. That capture holds 13 of the 17 rows
   (B-o3:617 "39 marked cells" = 13 rows × 3 graded thirds; run A: 26 = 13 × 2, A-o3:641). Rows are sorted by tier, so
   Emily's Pond Levee (tier C) is row 17, below the fold. The test's comment says "Teton Live has Swan Lake / Emily's
   Pond marked", but in the database today only Emily's Pond Levee is fine-in-cloud; Swan Lake's setting was last
   changed 7 Dec and now needs the peaks (Swan Lake would be row 13, on screen). Likely (I could not see the raw screen
   dump to confirm the mark's label on the node).
5. User sees a problem? No. The cloud mark is there beside Emily's Pond Levee.

## 3. wg-real-3-days
1. Expects: the real trip's weather grid shows "No forecast" three times, because its first three days are too far
   ahead for a forecast (`verify_buttons.py:4481-4491`).
2. On screen (B-o3:650): `Weather ¦ 5 sources ¦ Mon 28 Dec to Wed 30 Dec · forecast Wed 4:04 PM ¦ Tue: 4 of 5 sources (no France) … Glacier View Turnout Mon morning: 65% …`.
   Fail line B-o3:651.
3. Cause: the day's data.
4. Evidence: the real trip's first day is now Mon 28 Dec (days table today), five days out, so the forecast reaches
   it and the grid shows real numbers. The neighbouring check already knows this: `wg-real-no-key SKIP the real trip
   has a forecast day now` (B-o3:653). This check will keep failing until the trip is over or the test is changed. Sure.
5. User sees a problem? No. The real trip now has a forecast, as it should.

## 4. offo3-tcard-number
1. Expects: with no signal, a photo stop's page shows its chance number from the saved plan, or says why it has none
   (`verify_buttons.py:4189-4192`).
2. On screen: the test opened a hotel row, not a photo stop: `INFO o3 offline stop: 7:04 AM Wister G Townhouse — Check Out`
   (B-off:453), and the page said `Not a photo stop: T gives it no chance.` (B-off:461-462).
3. Cause: test-side (wrong stop picked), shows only with the day's data.
4. Evidence: the picker skips rows whose name has Depart, Arrive, Hotel, Lodge, Dinner, JAC and so on
   (`verify_buttons.py:4104`). On every other day the hotel row is "Wister G Townhouse — Depart"; on the last day it is
   "— Check Out", which is not in the skip list, and it is the first row of the day. The app's answer for a hotel is
   by design (`src/components/planner/StopTCard.tsx:284-285`). Same in run A (A-off:450, 462). Sure.
5. User sees a problem? No.

## 5. proof-NEWER6
1. Expects: wherever two rows on a day overlap in time, the drive line between them says "overlap"
   (`verify_buttons.py:6375-6381`).
2. On screen (B-proof:447, Tue 22 Dec): `This day is over ¦ … 6:30 AM Taggart Lake ¦ 6:30 AM ¦ 1:10 PM ¦ … ¦ 16 min ¦ 7:00 AM Wister G Townhouse — Depart`.
   Fail line B-proof:504: `'16 min' between 6:30 AM Taggart Lake (to 790) and 7:00 AM Wister G Townhouse — Depart: overlap not said`.
3. Cause: test out of date (and the day's data: the overlapping day is now over).
4. Evidence: the app drops the overlap / late words on purpose once a day is over.
   `src/components/planner/DayTimeline.tsx:101-104`: "A drive into a row that is over (a finished day …) is history:
   the minutes only, no amber 'late' / 'overlap' advice (sweep 2, A-3 …)". The test's loop over drive lines
   (`verify_buttons.py:6361`) does not skip finished days. Tue 22 is the practice trip's one day with rows that overlap
   (Taggart Lake 6:30 AM for 400 min over five other rows), and it became a finished day on the 23rd. Sure about the
   mechanism; likely that the test simply was never updated for that app change (history here is too short to date it).
5. User sees a problem? No. The odd Tuesday is practice-trip data only; the real trip's Taggart Lake day is in order
   (Depart 6:00 AM, Taggart Lake 6:30 AM, checked today).

## 6. proof-R3-1 (failed only in run B)
1. Expects: the temperature on each stop card of a day ahead equals a stored forecast reading taken within 50 minutes
   of the card's time (`verify_buttons.py:6649-6688`).
2. On screen (B-proof:452): `7:30 AM Glacier View Turnout, new time in T's plan ¦ … ¦ 4°F · sources unsure about the peaks · T moves it from 1:45 PM`.
   Fail line B-proof:565: `Glacier View Turnout at 7:30 AM: 4°F, readings near that time [(5, 'Chapel of the ')]`.
3. Cause: test-side (wrong assumption), shows only with this plan.
4. Evidence: T moved Glacier View from 1:45 PM to 7:30 AM, so the card borrows a nearby stop's reading for that time
   (`src/services/cardWeather.ts`, within 50 min and 20 km). Two readings are exactly 30 min away: the hotel row's
   7:00 AM and the Chapel's 8:00 AM. From the stored rows of the 23:04 UTC pull (the newest at run time; history rows,
   read today) the middle of T's eight sources is −15.75 °C = 3.65 °F → 4°F for the hotel and −14.9 °C = 5.18 °F → 5°F
   for the Chapel. The app showed the hotel's (4°F; hotel is 14.6 km from Glacier View, inside the 20 km rule). The
   test only loads readings of photo stops (`verify_buttons.py:6650`, `if st['shoot']`), so it never had the hotel's
   reading to compare with. In run A T's times were 8:30 and 9:30 AM, where only photo-stop readings were near, so it
   passed (A-proof:560). Likely (the numbers match exactly; I did not see the phone's own data).
5. User sees a problem? No. One degree, and it is a real reading for 7:00 AM. Small observation, not a fault: on a tie
   the app took the reading from the stop further away (hotel 14.6 km) rather than the nearer one (Chapel 4.8 km).

## 7. proof-R3-7
1. Expects: on the Plans tab, a day that is over shows no "N/10" number and says "Day over"
   (`verify_buttons.py:7308-7316`).
2. On screen (B-proof:605 and 721): `… Wed 23 Dec, over ¦ Wed ¦ 23 Dec ¦ OVER ¦ Thu 24 Dec, forecast ¦ Thu ¦ 24 Dec ¦ 4/10 ¦ FORECAST ¦ Wed 23 Dec ¦ … ¦ Day over  ·  68 min driving ¦ 7:45a, Teton Point Turnout, Day over …`.
   Fail line B-proof:720: `over day 'Wed 23 Dec, over': numbers ['4/10']`.
3. Cause: test-side.
4. Evidence: every saved dump of this screen, in both runs, has exactly one "4/10", and it sits in Thursday's day chip
   at the top (a day still ahead, which should have a number). Wednesday's own plan shows "Day over" on every row and no
   number. The test knows about this trap and tries to take the day chips' texts out before judging
   (`verify_buttons.py:7254-7264`), but one "4/10" got through. Sure that the screen is right. What I could not
   determine: why the chip filter missed it. By my reading of the code it should have removed it; the second of the
   two screen captures it uses is not in the log, nor is the list of tappable items, so I cannot say more.
5. User sees a problem? No.

## 8. proof-LA-strip
1. Expects: on the Snake River Overlook stop page, exactly one day tile is labelled "the day you opened", it is the day
   opened, and no tile says "best day" (`verify_buttons.py:8427-8437`).
2. On screen (B-proof:838): the tile's label is
   `Thursday 24 Dec: 46 percent chance, Toss-up, T goes at 10:45 AM at 45 percent, the day you opened. Show that d…`.
   Fail line B-proof:837: `opened-day tiles []; best-day tiles []`.
3. Cause: test-side.
4. Evidence: the test's screen reader cuts every button label at 90 characters (`e2e/crawl.py:113`, `[:90]`). In this
   label ", the day you opened" starts at character 77 and ends at 97, so the test only sees "…, the day you" and finds
   no opened-day tile. The label is long because T goes at a different time than your row ("T goes at 10:45 AM at 45
   percent"). The test's own comment already notes the 90-character cut losing the label's end. Same in run A
   (A-proof:812-813, starts at character 76). Sure.
5. User sees a problem? No. The tile for the opened day is there and says so.

## 9. robot-tell-next-tab
1. Expects: after a note is sent to T from a day's card, the next day's tab can be opened to find the note
   (`e2e/robot_planner.py:759-761`, `open_day(nxt, 'tell-next')`).
2. On screen: `CHECK robot-tell-tab PASS Dec 24` (B-r1:493), then `CHECK robot-tell-next-tab FAIL no tab Dec 25`
   (B-r1:498), then `CHECK robot-tell-on-card PASS the note is listed on the card` (B-r1:499).
3. Cause: test-side (wrong assumption), shows only with the day's data (last day).
4. Evidence: the card used was Thu 24 Dec, the robot trip's last day (trip row: 18–24 Dec), so there is no 25 Dec tab.
   A few lines earlier the same test already handles the last day when it words the note
   (`robot_planner.py:724-731`, "run 19: the card was the trip's last day"), but the step that opens "the next day"
   does not. The note was then found on the 24th's card, where it belongs. Same in run A (A-r1:487, 492). Sure.
5. User sees a problem? No.

## 10. dr-teton-readonly
1. Expects: on the read-only practice trip a mark and a Save in the day review are tried, nothing reaches the server,
   and after Save the app comes back to the trip page (`e2e/day_review.py:694-772`).
2. On screen: `Save 'Save and plan tomorrow | Save ' back in None` (B-r1:622), yet the very next dump is the trip page:
   `🧪 Teton Live ¦ … ¦ Today is done ¦ 4 stops · none marked yet ¦ Review your day ¦ Review your day` (B-r1:623).
   Fail line B-r1:624: `writes blocked 4 … Save came back in None s; app alive True; server untouched True`.
3. Cause: test-side.
4. Evidence: the app did come back. The test decides "still on the review screen" by looking for the words
   "REVIEW YOUR DAY" (`day_review.py:112-113`), and its text search ignores capitals (`e2e/verify.py:44-46`). The trip
   page's own bar has a button "Review your day", which stays there because the save was blocked, so the test reads the
   trip page as the review screen and never sees a return. The app's Save handler goes back in any case
   (`src/screens/DayReviewScreen.tsx:205-225`), and the log shows it reached its last step (the blocked
   `planner_t_replan_one` call one second after Save, B-r1:621). This only happens when the test uses today (today over,
   an evening run); on an earlier day the button reads "Review this day" and the check works. Same in run A
   (A-r1:612-614). Sure.
5. User sees a problem? No.

---

## Failed in run A, not in run B (one line each)
- spot-done-photo: in run A the first photo's pill still read "Find spot" (the phone had not yet learned of the finished
  job, A-fo:447); the tap opened the result, and Back from it did not land in the photo viewer, so no pill could be read
  (A-fo:451-469). In run B the pill read "Your spot" from the start (B-fo:438). Test-side timing, likely.
- o3-settings-open: the test did not find the "Stop settings:" row in the band of the screen where it looks ("no settings
  summary row", A-o3:518); found in run B. Test-side (scroll position), a guess; no dump of that screen in the log.
- wg-fo-fewer: at run A time every Faroes source covered all three days shown, so no "N of M sources" line was due
  ("3 forecast days", A-o3:681); in run B the window had moved on a day and Saturday lacked two sources (B-o3:657).
  The day's data, sure.
- tell-button-on-card: the test switches to tomorrow only after 5 PM (`verify_buttons.py:297`); run A ran at 3:52 PM,
  when the app already called today done, and a done day has no Tell T button (A-p1:469-470). Run B ran at 5:58 PM and
  used the 24th (B-p1:477). Test-side, time of day, sure.
- proof-N5-7: the test expects the old sentence "N weather sources for this day. The count can change…"; the app says
  "6 weather sources this day (one with no forecast, or a copy of another, is left out)."
  (`src/services/plannerWords.ts:80`). Test out of date, sure. Run B did not pass, it was SKIP: the day's weather line
  happened not to count sources then (B-proof:456, 524), so it will fail again.
- proof-R3-4c: in run A Thursday's Accept bar warned "T's plan ends after sunset: Wed T.A. Moulton Barn to 5:00 PM" while
  no day still ahead had that line, since Wednesday already counted as done (A-proof:521). In run B (after 5 PM) the
  warning was gone and the check was SKIP, not PASS (B-proof:526). The day's data (time of day); whether a warning about
  Wednesday belongs on Thursday's bar I cannot tell.
- proof-X6 and proof-S11: in run A the Feeds page still read "Feeds ¦ Loading…" ten seconds after opening
  (A-proof:690, 696), so no camera cards were read; in run B it loaded. Slow load at that moment; test-side timing or a
  slow server, cannot tell which.

## What I could not determine
- proof-R3-7: why the test's day-chip filter let Thursday's "4/10" through (the screen itself is right).
- wg-cloud-mark: I could not see the raw screen dump, so "the marked row was below the first screenful" is inferred
  from the row count, not read directly.
- o3-settings-open (run A): no screen dump at the moment of failure.
- Database facts are as of today (24 Dec, about 09:30 UTC). The practice trip's rows used here were last changed before
  the runs; the weather rows used for R3-1 are stored history rows from the 23:04 UTC pull on 23 Dec.

## Summary table

| check | cause category | one-line why | sure/likely/guess | user sees a problem? |
|---|---|---|---|---|
| o3-added-opens-day | test-side (only with the day's data) | App says "T goes Thu 9:30 AM · no row of yours ahead", a wording the test does not accept; always the case on the last day | sure | no |
| wg-cloud-mark | test-side | Test reads only the first 13 of 17 grid rows; the only fine-in-cloud place left (Emily's Pond Levee) is row 17 | likely | no |
| wg-real-3-days | the day's data | Test expects "No forecast" on the real trip's first 3 days; the forecast now reaches them | sure | no |
| offo3-tcard-number | test-side (only with the day's data) | Test opened the hotel row "… — Check Out" (last day's name, not in its skip list); the app rightly says "Not a photo stop" | sure | no |
| proof-NEWER6 | test out of date | App on purpose drops "overlap" words on a finished day; the overlapping Tuesday is now finished and the test still checks it | sure (mechanism) | no |
| proof-R3-1 | test-side (only with this plan) | Card borrowed the hotel's 7:00 AM reading (4°F); the test only compares with photo stops' readings (5°F) | likely | no |
| proof-R3-7 | test-side | The only "4/10" on screen is Thursday's day chip, not the over day; why the test's chip filter missed it is not determined | sure (screen right), mechanism unknown | no |
| proof-LA-strip | test-side | Test cuts labels at 90 characters; "the day you opened" sits at characters 77–97 of a long label | sure | no |
| robot-tell-next-tab | test-side (only with the day's data) | Test looks for the day after the card's day; the card was the trip's last day, so no "Dec 25" tab | sure | no |
| dr-teton-readonly | test-side | App did return to the trip page; test mistakes the trip page's "Review your day" button for the review screen | sure | no |
