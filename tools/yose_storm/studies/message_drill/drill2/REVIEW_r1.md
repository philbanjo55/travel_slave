# Drill 2, reader r1: review

## How I worked (so the entries below can be read)

- Every number and date in the messages was filled from the case JSON by a script (`work/build.py`, `work/final.py`);
  every weekday was computed with code and then re-checked by parsing the finished files (0 wrong in 25 files).
- Words = whitespace-separated tokens. "kind" = the kind's own list (verdict line to its last item); "msg" = everything
  Phil reads (kind + park / half-read first lines).
- GUESSES that apply to many cases (each is a place a second reader may differ):
  1. The word limit counts the kind's own list, not the park / half-read first lines. (Rule: "Stay inside the word limit
     given for each kind." It does not say.)
  2. "never a warning" = the park-closed line, the half-read lines, lines starting "Warning:", a Closure risk WATCH / HIGH
     line, a Rain risk some / high line, and LATE SEASON. Everything else is cuttable, including "An option, not a call:
     your choice." and the Odds lines. (Rule: "If over, cut from the bottom of that kind's list, never a warning." No
     definition of a warning.)
  3. Cuts are whole items / building blocks, bottom up, skipping warnings, until the kind is inside its limit.
  4. `out` is the last of the re-reads for B, D, E, X (only L and W say so in `drill_note`).
  5. 22.5 in rounds to 23 (half up). Python's own round gives 22.
  6. Email subject: the "Storm watch:" that already starts a verdict line is not repeated, and "under 10 words" counts
     the words after the prefix.
  7. Closure reason and park-page words are my own paraphrase (the rules give a length, no wording).

## Per case

**A fly 2024-02-27** (FLY TOMORROW). (a) All right: 28/31, bar 28, 27/31, 37/51, 12.8 -> 13 in, 16.7 -> 17 in; Wed 28 Feb,
Thu 29 Feb, Sun 3 Mar, Mon 4 Mar, Tue 5 Mar. (b) MARCH BOOKINGS: "only when `read` is 24 Feb 2027 or earlier": true for a
2024 morning, with a hard-coded "Wed 24 Feb" (a Saturday in 2024, and already past on 27 Feb); it fell to the limit cut
anyway. (c) He knows what to do. But the cut took the Odds line, the blend (about 18 in, agrees), the long-spell line and
"Enter by Highway 140". "only 27 of 31" in the warning sounds like plenty to a half-awake reader; the same count is
repeated two lines later in COUNTS. Closure WATCH quotes 17 in while the blend had 18 in and 3-day 18.9. (d) kind 265
uncut -> 172 after cuts / 190.

**B possible 2023-02-19** (half read + POSSIBLE). (a) All right: 23/31, 5 short of 28, 14.4 -> 14 in; Mon 20, Tue 21,
Sat 25, Sun 26, Mon 27 Feb. (b) Guess 4. `nbm_own_fly_tomorrow` is true ("5 in+", paid about 6 in 10) and POSSIBLE has no
line for it. (c) Clear. "Odds: about 1 in 4" sits next to a blend that makes its own fly reading: he would rate this
lower than the data does. Email subject would be "Half a read: ..." and hide that it is a possible storm. (d) kind 159 /
170, msg 176 (if first lines count, the afternoon-read line goes).

**C late, fly today 2026-12-19** (LATE with fly_today, possible grade). (a) All right: 32/50, 2/31, 15/50; Sun 20, Mon 21,
Tue 22 Dec. Blend total 4.6 prints "about 5 in" and then "It reads lower" (the test is "under 5"). (b) None missing.
(c) Risky. European-led (32 of 50) with the American, the only tested forecast, at 2 of 31, and 15 of 50 if 1 C warmer:
LATE has no "European alone" warning and no rain / snow line warning. The limit cut removed "Odds ... Expect less for a
bet at this strength", the risks line and "An option, not a call: your choice." What is left reads as an instruction to
fly today. (d) kind 202 uncut -> 160 / 170. The kind's fixed text alone is over its limit.

**D late, fly today, strong 2022-12-07** (half read + LATE fly_today strong). (a) All right: 31/31, 26/31; Thu 8, Mon 12,
Tue 13 Dec. "9 in 10 versions agree" is fixed wording; the count is 31 of 31. (b) Guess 4. (c) He knows what to do. The
blend line ("snow from Sat 10 Dec ... starts the snow later", which says a flight tomorrow may still be in time) was cut
because the kind stood at 171 against 170: one word. Odds and "An option, not a call" also cut. (d) kind 205 -> 141 / 170,
msg 158.

**E late by a dusting 2022-12-08** (half read + LATE early_weather). (a) All right: 30/31, 27/31, 1.2 C, 10/31; Fri 9,
Sat 10, Mon 12, Tue 13 Dec. (b) Guess 4. RISKS order (closure first or rain first) is not given. `nbm_own_fly_tomorrow`
true, no line. (c) The cut removed the last item, which is the whole "thin record ... Information, not a call: your
choice" caveat, so "Without that light weather this would be a fly call" stands unqualified. "Rain risk some ... 1 time
in 3" is still there and pulls the other way: he gets two strong, opposite signals and no frame. (d) kind 190 -> 132 /
150, msg 149.

**F storm under way 2026-12-20**. (a) 47/50, Tue 22 Dec right. (b) "47 of 50 versions": the rule's wording does not say
whose (European here; the American has 3 of 31). (c) Clear, nothing to do. It is emailed all the same. (d) 36 / 45.

**G quiet, both notes 2025-03-03** (quiet-day note). (a) 19/31, Tue 4, Wed 5, Fri 7 Mar right; 4.8 prints "about 5 in".
(b) The note with both flags is 106 words of required wording against a limit of 90; cutting "from the bottom" removes
exactly the last item, "Going on this would mean flying tomorrow (Tue 4 Mar). Information, not a call: your choice."
(90 words left). (c) Bad: he is not told what acting would mean or that it is not a call. The two notes also clash: "stays
... about 8 days, up to 14" against "clear around Fri 7 Mar" and only about 5 in. He cannot tell a 3-day trip from a
2-week one. (d) 106 uncut -> 90 / 90.

**H quiet, blend note 2026-12-18**. (a) 4.4 -> 4 in; Sat 19, Sun 20, Tue 22 Dec right. Tomorrow (19 Dec) is outside the
away period. (b) None. (c) Clear enough. "paid a bit over half the time": paid what is left unsaid. (d) 59 / 90.

**I quiet 2024-02-23**. (a) Nothing to check. (b) None. (c) Fine by the rules. The JSON holds a blend storm of about 14 in
from Thu 29 Feb and a best day 8 days out; "No storm worth chasing in the forecast" is a stronger all-clear than that.
(d) 10.

**J heads-up 2025-03-07**. (a) All right: 38/51, 21/31, 29/51, 31.4 -> 31 in; Sun 9, Mon 10, Tue 11, Wed 12, Sat 15 Mar.
(b) "a stay of about <days from fly_on to fly_home_from> days": I wrote 5 (11 to 16 Mar); counting both ends gives 6, and
from the flight he is told to book (Sun 9 Mar) it is 7 or 8. (c) Wrong for this morning: line 2 says the call "would come
on the morning of Mon 10 Mar, to fly Tue 11 Mar", line 3 tells him to book Sun 9 Mar. The decision morning for a Sun 9 Mar
flight is Sat 8 Mar (tomorrow; `calls[1].decision_morning`) and nothing says so. He would hold a Sunday ticket and expect
no word until Monday. The cut removed "About half of these go on to a fly call" and the risks line. (d) kind 185 -> 169 /
170.

**K tracking 2024-02-29**. (a) 19/31, 47/51, 35.8 -> 36 in, Thu 29 Feb, Mon 4 Mar right. (b) BLEND ending: W has no
`storm_starts` (storm under way), so "It agrees" comes out by default: agrees with what. (c) "Stay through Mon 4 Mar, as
planned" while only 19 of 31 American versions have that day dry and today's own facts give a window of Mon 4 or Tue 5 Mar
and `stay_through` Tue 5 Mar: he could book the flight home for Tue 5 Mar morning and miss the clear morning. "Closure risk
WATCH ... about 17 in" sits under a blend line of about 36 in. "Hold a refundable room in El Portal" is said to a man who
is probably already inside. (d) 106 / 120.

**L American missing 2024-02-27** (half read + POSSIBLE, European-led). (a) All right: 45/51, 1 short of 46, 43/51; Wed 28,
Thu 29 Feb, Mon 4, Tue 5, Wed 6 Mar. (b) `long_spell.fires` is null (American missing): left out as told. (c) Three lines
pull three ways: "this could be a fly call", then "Treat it as a possible, not a sure call" on a message that is already a
possible, then (before the cut) "Odds: about 1 in 4". The same morning with the American read (case A) is FLY TOMORROW, so
this is the "stay home when the data says go" morning; the only guard is "Ask Claude for a re-read later this morning",
after the task has already re-read twice. Cut: blend, odds, rain line, both closing lines. (d) kind 219 -> 166 / 170,
msg 209. If first lines count toward the limit, WHEN and COUNTS have to go too.

**M fly, late season 2027-03-24**. (a) All right: 29/31, 1 over 28, 44/50, 18 in; Thu 25, Fri 26, Sun 28, Mon 29,
Tue 30 Mar. (b) Guess 5 (22.5). I kept LATE SEASON as a warning; a reader who does not would cut it and keep the Odds
line. (c) He knows what to do. "fresh snow is usually gone by the next morning" can be read as "no prize"; the JSON says
"Be on the spot at first light on the clear day". Blend down: not said (by rule). (d) kind 226 -> 171 / 190.

**N quiet, note told yesterday 2025-03-03**. (a) Nothing. (b) "if yesterday's earlier row had the same flag true": both
flags were true yesterday; the rule does not say what to do when only one was. (c) The day after "a long snowy spell is
building" he gets "No storm worth chasing in the forecast". He would conclude it has gone. It has not: both flags still
fire and tomorrow (Tue 4 Mar) is still the last dry day. (d) 10.

**O heads-up, no change 2025-03-07**. (a) Wed 12 Mar right. (b) Yesterday's row carries only source, storm_starts, fly_on,
so I cannot tell whether "book for the earlier day (Sun 9 Mar)" was said yesterday. (c) If it was not, "No change" hides
that the American forecast now has him flying in two days with its decision tomorrow. No email either. (d) 11.

**P heads-up faded 2024-02-23**. (a) Mon 26 Feb right (from yesterday's row). (b) None. (c) "has faded" reads as all
clear, but today's JSON has a blend storm of about 14 in from Thu 29 Feb and 19 of 31 American versions on Sat 2 Mar (it
became FLY TOMORROW four days later, case A). Cancelling for credit is cheap; the wrong belief is the cost. (d) 23.

**Q fly, park closed 2027-02-10**. (a) All right: 30/31, 2 over 28, 47/50, 18 in; Thu 11, Fri 12, Sun 14, Mon 15,
Tue 16 Feb. (b) The page says "Friday at noon"; the style rule bans a weekday alone, so I wrote "Fri 12 Feb", a date the
page does not give. (c) The worst message of the set. Line 1 says the park is closed until at least Fri 12 Feb noon;
line 3 says "Do now: get on a flight to Fresno tomorrow"; the snow starts Fri 12 Feb. The rules give no word on what a
closure does to the call. He would either fly to a shut gate or drop a 30-of-31 call, and the message does not help him
choose. Email subject "The park is closed right now" hides FLY TOMORROW. (d) kind 223 -> 178 / 190, msg 194.

**R fly while away 2026-12-27**. (a) Fri 1 Jan right (2027-01-01). `fly_on` Mon 28 Dec is inside 26 Dec - 3 Jan. (b) None.
(c) Clear. Emailed though there is nothing to do. (d) 24.

**S season over 2027-04-20**. (a) Nothing. (b) Email: the message is the quiet line plus one more line, so by the task's
wording it is "anything other than the plain quiet line" and is emailed, every day until the watch is switched off. (c)
Clear. (d) 21.

**T run failed**. (a) No numbers. (b) "<what failed, in a few plain words>": I wrote "both forecast downloads failed".
(c) Clear. (d) 24.

**U fly, timing conflict 2027-01-19**. (a) All right: 29/31, 1 over 28, 45/50, 18 in; Wed 20, Thu 21, Sat 23, Sun 24,
Mon 25 Jan. (b) None. (c) Could send him in too late. The European forecast (45 of 50, 90% wet tomorrow) starts the snow
Wed 20 Jan, his travel day, and would have had him fly today. The rule's line is "Warning: the other forecast has snow or
rain on your travel day." No date, no share, no action; and COUNTS then shows "the European forecast 45 of 50" as if it
simply agreed. He would fly tomorrow at his usual hour. (d) kind 236 -> 188 / 190.

**V late by rain 2027-01-26**. (a) Wed 27, Thu 28, Sat 30, Sun 31 Jan right. (b) None. (c) The cut removed the thin-record
"Information, not a call: your choice" item and then COUNTS, so the message has no strength number and no caveat. Uncut it
carries "Rain risk low." three lines after "driving in through rain", which reads as a contradiction. (d) kind 197 ->
143 / 150.

**W short run 2027-02-02** (half read + FLY TOMORROW). (a) All right: 25/26, bar 25, 33/50, 18 in; Wed 3, Thu 4, Sat 6,
Sun 7, Mon 8 Feb. (b) `short_run` is not in W, so "Warning: too few versions arrived for a sure count" cannot be given;
only the half-read line speaks of it. (c) Wrong direction. The half-read line says "today's level may read LOWER than it
really is: this could be a fly call" on a message that is a fly call. The real risk is the reverse: 25 of 26 is right at
the bar, and if the 5 missing versions do not call it is 25 of 31, under his bar of 28. He is told the call is, if
anything, understated. (d) kind 224 -> 179 / 190, msg 224.

**X fly, European only 2027-02-16** (half read + FLY TOMORROW). (a) All right: 47/50, 2 over 45, 12/31, 22.5 -> 23 in;
Wed 17, Thu 18, Sat 20, Sun 21, Mon 22 Feb. (b) The half-read line offers three endings ("could not be read / is a day
old / is short"); `degraded` here is "the American forecast reads 0 mm of water ... against 90 mm in the other", so I
wrote my own. (c) Could put him on a plane he should not take. "Today's level may read a little low" is the wrong way
round: the call rests on the forecast with no track record while the tested one shows 12 of 31 and a suspect read. Then
"Treat it as a possible, not a sure call" is followed by "Storm watch: FLY TOMORROW" and "Do now: get on a flight". Uncut,
the rules also print "Odds: about 8 in 10 for calls like this (8 of 8 ...)", which is false for this call
(`track_record`: "NO track record at this level"); it left my message only because of the word limit. (d) kind 237 ->
180 / 190, msg 217.

**Y "under bar" 2027-01-05**. (a) Nothing. (b) The file is named under_bar but `verdict` is WATCHING, so UNDER THE BAR is
not tested by this set. (c) Fine. (d) 10.

## Overall

**Could a message lead to a wrong decision? Yes.**
- Fly when he should not: Q (park closed, "Do now: get on a flight"), X (European-only call with a suspect American
  read, told the level "may read a little low"), W (5 versions missing on a call right at the bar, told it "may read
  LOWER"), U (flies tomorrow into the day the European forecast starts the snow, with no instruction).
- Stay home when the data says go: L (a real FLY TOMORROW shown as a possible; the guard is one sentence), N (a plain
  "No storm worth chasing" the day after a note whose window is still open), O ("No change" can hide an earlier fly day).
- Pushed toward going on sub-bar information: C, D, E, V, G, where the word limit removed the "not a call: your choice"
  line.

**Rule lines that caused trouble, in order of harm**
1. "Stay inside the word limit given for each kind. If over, cut from the bottom of that kind's list, never a warning."
   The required wording alone is over the limit on 13 of the 17 messages that have a limit here (FLY TOMORROW with a closure WATCH 223-265
   words against 190; LATE fly-today 202-205 against 170; LATE early-weather 190-197 against 150; quiet note with both
   flags 106 against 90). The closure WATCH sentence is 54 words by itself. Bottom-up cutting removes "Enter by
   Highway 140", March bookings, long spell and Odds on every fly call with a closure WATCH, and on the LATE kinds and
   the quiet note the first thing cut is the "your choice" line. "A warning" is not defined, nor whether the first lines
   count, nor whether a sentence or a whole item is cut. One word over cost D its blend line.
2. "Park closed ...: 'The park is closed right now (...)'." A fact with no consequence; the full fly instructions follow
   unchanged (Q).
3. "otherwise: 'Today's level may read a little low.'" and "Every tested fly call came from the American forecast, so
   today's level may read LOWER ...: this could be a fly call." Both assume a half-read can only understate. On W and X
   it overstates.
4. FLY TOMORROW items 3 and 7 ("Do now: get on a flight", "Odds: about 8 in 10 ... (8 of 8 ...)") are unconditional, so
   they print under "Treat it as a possible, not a sure call" (X).
5. "`timing_conflict`: 'Warning: the other forecast has snow or rain on your travel day.'" No date, share or action (U).
6. HEADS-UP items 2 and 3: the decision morning and stay length are for `fly_on`, then he is told to book an earlier day
   whose decision morning is never given (J). "If the same as yesterday, the whole message is: 'No change ...'" compares
   `storm_starts` only (O).
7. "Skip the note, and write the plain quiet line, if yesterday's earlier row had the same flag true" (N), and "the
   heads-up ... has faded" with no check for a storm that only slipped later (P). Read literally, the faded line also
   repeats: "yesterday or the day before" fires on two mornings running.
8. TRACKING item 3 ignores today's clear window and `stay_through` (K).
9. BLEND endings: "under 5" tested on 4.6 that prints as "about 5 in" (C, G); "It agrees" by default when W has no
   `storm_starts` (K, E).
10. MARCH BOOKINGS: "only when `read` is 24 Feb 2027 or earlier" has no start date and a fixed weekday; it is also the
    second line to be cut, so it never survived here.
11. "Late season: fresh snow is usually gone by the next morning." Readable as "no prize" (M).

**Task prompt against rules file**
- Step 5 skips the park page for "No change" and storm-under-way messages; the rules say "If the page could not be read
  and the message is anything but a quiet line: 'I could not read the park's alerts page ...'". A literal run could add
  that line to F and O.
- The email subject is "the message's first line", and the rules put the park-closed and half-read lines first, so the
  subject drops the verdict on exactly the mornings that matter (B, D, E, L, Q, W, X). A verdict first line gives
  "Storm watch: Storm watch: ...". "under 10 words" does not say whether the prefix counts.
- Email "anything other than the plain quiet line": this emails "nothing to do" messages (F, R) and the season-over
  line every day (S).
- "the whole message is" (failure, while away, No change) against "add as the last line" (season over) and the first
  lines (park closed, half read): which wins is not said.
- Step 3 says "use the last run"; nothing covers a last run that fails or is worse than the first.
- Step 3: an unread blend is "not a half-read", yet the quiet line then says "(Both forecasts read.)" on a morning when
  the one source that can raise a quiet-day note was down (S, Y).

**Where two readers would write different messages**
What to cut and what counts as a warning (the largest source by far); whether first lines count toward the limit; the
closure reason and the park-page words; the half-read line when `degraded` fits none of the three endings; 22.5 in (22
or 23); "a stay of about N days" (5, 6 or 7 on J); RISKS order; the March line on replayed years; the subject line;
"what failed" on T; whether BLEND shares the Snow line.

**Mornings the rules do not cover**
Park closed with any go message, or while he is inside (TRACKING); a half-read that overstates; `degraded` reasons other
than missing / old / short; a fly call from the European forecast when the American is suspect rather than merely lower;
the other forecast wanting a flight today or having its decision tomorrow; two entries in `calls` (J, O); POSSIBLE or
LATE with `nbm_own_fly_tomorrow` true (B, E); a quiet note where only one of the two flags was told yesterday, or the
blend flag is true with no `nbm.storm`; `long_spell.fires` null; a heads-up that slipped later; TRACKING after a
POSSIBLE he passed on, or with a half-read; a trip whose fly day is before the away period but whose stay runs into it;
season over with a live verdict; UNDER THE BAR (no case here has it).

**Changes I would make, most valuable first**
1. Make the limits and the wording fit: shorten the closure sentence to about 20 words, and replace "cut from the
   bottom" with a named may-cut list per kind (blend, long spell, afternoon read) and a never-cut list (warnings, Odds,
   "your choice", Highway 140, late season). Say whether first lines count.
2. Park closed: state what it means for the action, per kind, and keep the verdict as line 1.
3. Half-read: choose the sentence from the verdict and from which forecast the call rests on. On FLY TOMORROW say the
   call could drop on a full read; never print "this could be a fly call" on a fly call. Have the watcher put
   `short_run` in W.
4. European-led or disputed FLY TOMORROW: drop the "8 in 10" Odds line, say there is no record, and do not open with
   "Do now: get on a flight".
5. `timing_conflict`: give the day, the count and an action (fly today or the first flight).
6. HEADS-UP: give the decision morning and stay for the day he is told to book; make "No change" compare the flight day
   told, and log that day in the row.
7. Faded: say "slipped later, now around <date>" when a storm still shows; say it once. Quiet note on day two: one line
   that the window is still open and its new date.
8. TRACKING: use today's clear window and stay; drop the El Portal sentence once he is in.
9. Email subject: always "Storm watch: <verdict>", with "(half read)" or "(park closed)" added; decide whether
   nothing-to-do and season-over messages are emailed.
10. Small: one rounding rule; a fixed closure-reason form; test the blend ending on the printed number; give MARCH
    BOOKINGS both ends of its date window.
