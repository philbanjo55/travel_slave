# Peaks reading, three ways (#62), 24 Dec 2026: LIVE since 24 Dec 7:50 PM ET, valley cameras only (Phil: "ok switch it on")

- 154 December Teton pictures (15, 16, 17, 19, 21, 23 UTC, six valley cameras; tips-in-cloud days over-sampled), judged blind by three checkers. All three agreed on 145.
- "Out or not out": old reader 133 of 154 right (20 of 64 "out" pictures called hidden). New reader, first wording: 143 of 154; all 44 hidden pictures still hidden. Three-way: 142 of 154.
- Weighted back to all 420 readings in the sample: 29% of the old "hidden" readings were not hidden (20% tips in cloud, 9% out).
- First wording was too generous (9 of 46 tips pictures called out). Final wording, 74 hard pictures only: 62 right, as before, but the slips are even (6 too strict, 5 too generous, 1 tips called hidden). Not re-run on the hidden pictures.
- T, trial undone in the database, after-sunrise look, average chance the peaks are out: 18 Dec 14% -> 74% (first wording; final wording read only 5 of its 10 cameras), 20 Dec 5% -> 31% (tips), 21 Dec 15% -> 15% (hidden), 24 Dec 78% -> 78%. With old pictures the patched rule answers exactly as today.
- Known: the odds tables were learned from the old yes/no; the halfway state is a rule, not learned. Teton cameras only.
- Go live order: SQL first, then the camera reader, then the app's words ("tips in cloud").

## More tests, 24 Dec 6:30 PM ET (Phil: "can we run some more tests")

- Final wording on the first set (146 of 154 read, 8 stopped by the test's own spending cap): three-way 134 of 146, "out or not" 135 of 146. All 41 hidden pictures read as hidden. Slips: 6 out called tips, 5 tips called out, 1 tips called hidden.
- 60 pictures it had never seen (random draw, 14, 18, 20, 22 UTC, 1 to 24 Dec), three blind checkers, all agreeing on all 60: three-way 57 of 60, "out or not" 59 of 60 (old reader 57). No hidden picture called out.
- T, undone trials on 20 Dec: Re-plan now and the look before leaving go 5% -> 31% like the after-sunrise look; Yosemite unchanged (99.2%); Phil's own "hidden" beats the cameras; an hour of unreadable pictures counts no camera.
- Not tested: a full plan made with it (which stops T picks), and the app's words. One very dark picture was called hidden instead of can't-judge.
- Test spend in all: $10.46.

## Full range of tests, 24 Dec evening ET (Phil: "Full range"): nothing switched on

`index_new.ts.txt` now holds the FINAL wording: two lines added since the tests above (a camera turned away from the high peaks = can't judge; from the Idaho side a clear front ridge with the high peaks missing = hidden). `peaks_three_way_UNDO.sql` puts T's two functions back.

1. Every voting camera, ten December mornings (100 pictures; the 87 not judged before were judged blind by three checkers). Per hour, the cameras' vote against the vote made from the by-eye codes: final wording 9 of 10 right, old reader 2 of 10 (8 of the 10 are tips mornings, an answer the old reader cannot give). Miss: 23 Dec 9:37 AM, by eye out, new says tips.
2. Per picture on those 80 judgeable dawn pictures, "out or not": 62 of 80 for both. Main slip: 12 tips pictures read as out (summit just touching the cloud base). One of 17 hidden pictures read as out.
3. Final wording on pictures it was not tuned on: the 60 valley ones, 58 of 59 read (old 56 of 59); 36 back-side and ski-resort ones, 33 of 36 codes right, out-or-not 26 of 29 (old 25), and all 7 look-away pictures left out (the old reader let them vote).
4. Same picture twice: 24 of 24 the same (wording before the last two lines).
5. T's after-sunrise chance, old -> new (undone trials): 1 Dec 70 -> 40, 7 Dec 30 -> 30, 17 Dec 39 -> 60, 18 Dec 14 -> 44, 20 Dec 5 -> 31, 23 Dec 51 -> 69 (9:45 AM look), 24 Dec 78 -> 78. 17 and 18 Dec went up although the summit never came out (17 Dec cap cloud on the crest, 18 Dec grey deck at the tips).
6. Whole day plans with T's planner run on this machine (exact live code, database writes blocked), real-trip stops: 1, 7, 18, 24 Dec same plan. 20 Dec: two afternoon stops swapped, T's own score 16.5 -> 17.2. 23 Dec: one stop more (North of Kelly), 8.0 -> 9.5. 17 Dec: Cunningham Cabin dropped, order changed, 5.5 -> 4.3. The old plan run twice gave the same plan each time. T's score still counts a tips day as a miss.
7. Code test on the final file: 17 pass, 0 fail (black, blank, junk answer, failed read; Faroes and Yosemite wording unchanged). Undo: both functions return to their exact text.

Limits: seven mornings, first planned day only; 17 and 23 Dec had few dawn pictures, so their 9:37 AM pictures stood in. The app's words are not made yet. Test spend in all: $15.82. The test function is deleted.

## Phil's own eye, 30 pictures, 24 Dec evening ET (rule fixed first: phil_30_pictures_rule.txt)

- 24 pictures where the readings disagree, one marked "can't tell", 23 scored: average distance to Phil, old 0.52, new 0.26. New closer on 16, old on 6, 1 tie.
- All 29: same answer as Phil, old 11, new 18. Phil out but read hidden: old 7, new 1. Phil hidden but read out: old 0, new 1.
- Only the 13 disagreements Phil calls out or hidden: close. New nearer on 7, old on 6; exact match old 6, new 4. The three he calls hidden all went to the old reading. The gain is mostly the "tips" answer.
- Split afterwards (small, not planned): 20 valley pictures, same answer as Phil: old 6, new 14. 9 from the Idaho side, Hatchet, Targhee and the ski resort: old 5, new 4. Phil calls a clear front ridge from Idaho "out" (2 of 2); the last wording calls it hidden.
- The three AI checkers' majority matched Phil on 20 of 29, so the "right" answers in the tests above are only roughly his.

## Live, 24 Dec 2026 7:50 PM ET (Phil: "ok switch it on")

- T's rules: migration 20261225005000_peaks_three_way.sql. 100 past hours (15 to 24 Dec) answer the same before and after.
- Camera job webcam-archive v37 = round2/webcam_archive_valley_only.ts.txt, for GT-DORNANS, GT-EGVB, GT-GOLF, GT-KELLY, GT-LOSTCREEK, GT-MOOSE, GT-BERINGIA. Side cameras, Yosemite and the Faroes keep the old question.
- Tried live on two stored pictures (Moose: new answer saved; Idaho: old question, no peaks answer), then both rows put back exactly.
- Not seen yet: a new hour saved and read. First one 25 Dec 9:37 AM ET.
- GOING BACK: redeploy webcam-archive from commit 8dcf284, then run peaks_three_way_UNDO.sql. The column webcam_frames.peaks can stay.

## Morning 1 of 3, 25 Dec 2026 (checked 12:20 PM ET)

- 14, 15 and 16 UTC (7:37, 8:37, 9:37 AM Mountain): all seven valley cameras saved and read each hour, no read errors, nothing stale. Side cameras: 39 pictures, none with a peaks answer (as intended).
- Answers: 14 UTC seven "tips in cloud"; 15 UTC four tips, three hidden; 16 UTC seven hidden. The cloud base came down through the morning.
- By eye on all 21 pictures: the answers fit. No hidden picture was called out. Two soft spots: Beringia's 14 UTC picture is a dark pre-dawn exposure and was still read (tips, like the others); Kelly's 15 UTC picture is murky and could as well be hidden.
- T's vote: 14 UTC "tips in cloud" (11 cameras not out, 7 of them tips, airport hidden); 15 and 16 UTC hidden. The practice week's after-sunrise look planned on that.
- The extra tries (#64) brought in Beringia, Cody Bowl and Spring Creek at :43 in the 14 UTC hour.
- Nothing that calls for going back.

## Morning 2 of 3, 26 Dec 2026 (checked 12:20 PM ET)

- A clear morning. 14, 15 and 16 UTC: all seven valley cameras saved and read each hour, no read errors, nothing stale. Side cameras: 39 pictures, none with a peaks answer.
- Answers: 14 and 15 UTC seven "out" each; 16 UTC five out, two tips (East Gros Ventre Butte, Lost Creek) as a cloud band and a deck on the crest moved in.
- By eye on all 21 pictures: the answers fit. No hidden picture was called out. One generous call: Kelly at 16 UTC is "out" with most of the range behind a cloud band and the Grand's summit standing above it (the rule's "summits above a band" case).
- T's vote: out in all three hours. The practice week's after-sunrise look (8:56 AM Mountain) read 100%; the looks ran on time again (yesterday's were held up by #67).
- Claude spend: the cameras now cost about $5.00 a day (270 reads; 220 and $4.00 before the extra tries of #64).
- Nothing that calls for going back.

## Morning 3 of 3, 27 Dec 2026 (checked 12:20 PM ET)

- A snowy morning. 14, 15 and 16 UTC: every valley picture that was read says "hidden" (6, 6 and 7), no read errors.
- By eye on all 20 pictures: snow and overcast, no range in any of them. The answers fit; nothing was called out or tips.
- Two gaps, neither from the reading: Kelly's 14 UTC picture was an old repeat from the camera (a clear view); it was flagged as a repeat, not read, and did not vote. Lost Creek has no 15 UTC picture (not saved in that hour, the extra tries included); it was back at 16 UTC.
- T's vote: hidden in all three hours (10, 12 and 13 cameras). The practice week's looks ran on time.
- The three mornings together: a tips morning (25 Dec), a clear one (26 Dec) and a snowy one (27 Dec), 62 valley pictures looked at by eye, none of the hidden kind called out, no saving trouble caused by the reading. Nothing that calls for going back.

## Kept, 27 Dec 2026 6:30 PM ET

The rule Phil was given: go back if it calls hidden mornings out, or if the cameras stop saving properly. Neither happened, so it stays and leaves the watch list. All daylight hours of 25 to 27 Dec, seven valley cameras: 200 pictures saved, 194 read (69 hidden-or-tips on the 25th with no "out", 67 out and 2 tips on the 26th, 39 hidden and 17 tips on the 27th). The 6 not read are Kelly's repeated picture on the 27th (the camera itself is stuck on and off); they do not vote. Only the three morning hours were checked by eye.
