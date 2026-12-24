# Drill 2, reader r3: review

How the messages were made: `work/gen.py` applies MESSAGE_RULES.md field by field to each case; `work/verify.py`
re-checks every weekday against the calendar (0 wrong in 25 files) and counts words. Messages as sent are in
`messages/`; the same messages BEFORE the word-limit cut are in `work/uncut/`.

Decisions I had to take that apply to many cases (each is a place the rules did not decide):

- G1. Word limit. 14 of the 17 messages whose kind has a limit come out OVER it when every listed line is written
  (uncut / limit: A 260/190, B 176/170, C 202/170, D 222/170, E 207/150, G 106/90, J 185/170, L 257/170, M 223/190,
  Q 238/190, U 233/190, V 194/150, W 266/190, X 269/190). I applied "If over, cut from the bottom of that kind's list,
  never a warning" literally: whole lines, bottom up; "a warning" = a line that starts "Warning:" (the only thing the
  rules call a warning); the first lines (park, half-read) count toward the limit and are never cut.
- G2. Re-reads (task step 3). B, D, E, X have `reread_advised` true and no note that the re-reads ran. I treated the
  given JSON as the last of the re-reads.
- G3. Closure reason. `closure_risk.reasons` is 28+ words with "ecmwf / gefs"; I put it in plain words myself
  ("3-day snow about 17 in (European forecast); bar 16").
- G4. Email subject. First line already starts "Storm watch:" in most kinds; I did not double it. "Under 10 words"
  applied to the first-line part only.
- G5. Halves round up (22.5 in -> "about 23 in").

## Per case

**A fly** (FLY TOMORROW). (a) All dates and counts match (28/31, bar 28, 37/51, 27/31, 12.8 -> 13, blend 18.4 -> 18).
(b) G1, G3. MARCH BOOKINGS: "only when `read` is 24 Feb 2027 or earlier": 27 Feb 2024 meets it, so the line belongs
by the letter (it names "Wed 24 Feb", a Saturday and already past in 2024); it was cut for length anyway. (c) He knows
what to do. Wrong for this morning: the Closure risk WATCH line (17 in against a bar of 16) was cut to fit, so the
message is silent on closure and he holds no El Portal fallback; "27 of 31" is said twice (warning and COUNTS) while
that was cut. Blend "snow from Fri 1 Mar ... It agrees" one line after "Snow starts Thu 29 Feb". (d) 163/190 (260 uncut;
cut: Highway 140 + afternoon read, March bookings, long spell, Rain risk low, Closure WATCH).

**B possible** (half-read + POSSIBLE). (a) Match. (b) G2. `nbm_own_fly_tomorrow` true ("5 in+", pays ~6 in 10) has no
line in POSSIBLE. (c) Clear enough. "Odds: about 1 in 4" beside a blend that reads 14 in and "agrees": he cannot tell
the blend itself reads fly. (d) 168/170 (176; cut: afternoon read).

**C late, fly today, possible grade.** (a) Match. Blend 4.6 prints "about 5 in ... It reads lower" (the ending tests the
raw 4.6 against 5). (b) G1. No rule gives a warning in LATE kinds, yet this is European alone (American 2 of 31) and
15 of 50 if 1 C warmer. (c) RISK OF A WRONG GO: after the cut the message has no odds line and no "An option, not a
call: your choice." It opens "a flight TODAY still gets you in" and ends on counts. "It reads lower": lower than what
(LATE has no snow line). (d) 160/170 (202; cut: "An option, not a call", risks, Odds + "Expect less").

**D late, fly today, strong.** (a) Dates match. "Strength: 9 in 10 versions agree" is fixed wording; the JSON says 31 of
31. (b) G1, G2. (c) He can act. Lost to the cut: the blend line that starts the snow two days later (Sat 10 Dec), i.e.
the one hint that tomorrow may still be in time; and "An option, not a call". (d) 158/170 (222; cut: option line, risks,
Odds, BLEND).

**E late only by a dusting.** (a) Match. (b) G1, G2. (c) RISK OF A WRONG GO: the cut removed "Rain risk some: about 1.2 C
... 10 of 31 versions too warm ... real snow about 1 time in 3" AND "thin record ... Information, not a call: your
choice". What is left reads: "Without that light weather this would be a fly call ... If you go: fly to Fresno
tomorrow". "Today's level may read a little low" pushes the same way. (d) 140/150 (207; cut: thin-record line, risks).

**F storm under way.** (a) Match. (b) "<calling> of <counted> versions" does not say which forecast: 47 of 50 is the
European; the American has 3 of 31. Task step 5 skips the park page here while rules line 1 asks for "I could not
read the park's alerts page" when it was not read: I wrote nothing. (c) Fine: nothing to do. Emailed although it says
nothing to do. (d) 36/45.

**G quiet-day note, both flags.** (a) Match; 4.8 prints "about 5 in" for a reading filed as "3 in+". (b) G1. (c) After
the cut the note no longer says "Going on this would mean flying tomorrow (Tue 4 Mar). Information, not a call: your
choice", so it lists two facts and no action. "Stays ... ran about 8 days, up to 14" next to "clear around Fri 7 Mar"
(3 days) reads as a contradiction. The European long-spell reading has tomorrow wet; not shown. (d) 90/90 (106).

**H quiet-day note, blend only.** (a) Match. (b) None. (c) Clear; he will likely pass on "about 4 in". (d) 59/90.

**I quiet.** (a) No numbers. (b) None. (c) Fine. The blend shows 14 in from Thu 29 Feb, six days out; by design not
said. (d) 10, no limit. No email.

**J heads-up.** (a) Match. (b) "a stay of about <days from fly_on to fly_home_from> days": 11 -> 16 Mar is 5 nights or 6
days; I wrote 5. `calls` holds a second HEADS-UP (American, decision Sat 8 Mar, fly Sun 9 Mar); the rules use only
`best.why`. (c) LIKELY MISREAD: line 2 says the call comes "on the morning of Mon 10 Mar, to fly Tue 11 Mar", line 3-4
say book Sun 9 Mar. The decision for the Sun 9 Mar flight is TOMORROW (Sat 8 Mar), which the message never says; he
may expect nothing before Monday, after the flight he holds. "About 5 days" is also for the later flight. Cut for
length: "About half of these go on to a fly call" and the risks. (d) 169/170 (185).

**K tracking.** (a) Match (19/31, 47/51, blend 35.8 -> 36). (b) "Closure risk, in the RISKS form" tells a man who may
already be in the valley to "Hold a refundable room in El Portal". (c) "On track" overstates: only 19 of 31 American
versions (61%) have Mon 4 Mar dry (27 of 31 on the day of the call, per case A's JSON). POSSIBLE MISSED PRIZE: today's own read gives a
window of Mon 4 - Tue 5 Mar and `stay_through` Tue 5 Mar, but rule 3 uses only the old call, so he is told "Stay
through Mon 4 Mar, as planned" and flies home on the second possible clear morning. (d) 101/120.

**L American missing** (half-read + POSSIBLE). (a) Match. (b) G1. `long_spell.fires` is null (European fires true), so
no line. "Warning: ... Treat it as a possible" under a "possible storm" headline is circular. (c) He is told to ask
for a re-read, which is right, but the action is left to him at 7 AM after the task already re-read twice. If he does
not, he stays home on a morning the American forecast called FLY (case A is the same morning). Cut for length:
Closure WATCH, odds, blend, if-you-pass. (d) 155/170 (257).

**M fly, late season.** (a) Match. (b) G1, G5. (c) He can act, but the LATE SEASON line ("fresh snow is usually gone by
the next morning. Be on the spot at first light") was cut for length while "A long snowy spell is building" stayed,
because the list puts LATE SEASON below LONG SPELL. That line is the whole point of a late-March call. (d) 190/190 (223).

**N quiet, note told yesterday.** (a) No numbers. (b) "the same flag": with two flags I took either. Row values are
the strings "true". (c) LIKELY MISREAD: yesterday he read "flying tomorrow (Mon 3 Mar)"; today the same spell has
slipped a day (tomorrow, Tue 4 Mar, is now the last dry day) and he gets "No storm worth chasing in the forecast."
If he flew on the note he is told mid-trip there is no storm; if he did not, he is not told he can still go
tomorrow. (d) 10. No email.

**O heads-up, no change.** (a) Match. (b) Yesterday's row carries only source, storm_starts, fly_on, so I cannot tell
whether yesterday's message already said "book Sun 9 Mar". (c) If it did not, "No change" hides that the American
forecast would have him fly Sun 9 Mar with the decision tomorrow. No email either. (d) 11.

**P heads-up faded.** (a) Mon 26 Feb from the earlier row. (b) None. (c) Clear and right. (d) 23. Emailed.

**Q fly, park closed.** (a) Match; "Fri 12 Feb" is my reading of the page's "Friday". (b) "<what the page says, under 12
words>" against the style rule "Never a weekday alone": I turned Friday into a date. G1: after four cuts the message
sat 2 words over and the next line to go was "Closure risk HIGH"; I shortened my own park wording by 2 words
instead. Another reader's count drops that line. (c) WRONG DECISION LIKELY: line 1 says the park is closed until at
least noon Fri 12 Feb; lines 2-3 say FLY TOMORROW (Thu 11 Feb), "Do now: get on a flight", snow starts Fri 12 Feb.
He cannot be inside before the snow. The rules give no change of action, and "8 in 10" stands. The email subject is
"Storm watch: The park is closed right now", with no call in it. (d) 190/190 (238).

**R fly while away.** (a) Fri 1 Jan correct. (b) None. (c) Clear. Emailed while he is away. (d) 24.

**S season over.** (a) No numbers. (b) Email rule: the message is no longer "the plain quiet line", so by the letter
it is emailed, every day until the watch is switched off; subject "No storm worth chasing in the forecast" hides the
reason. (c) Clear. (d) 21.

**T run failed.** (a) No numbers. (b) "<what failed, in a few plain words>": mine. `park_page` is empty: task step 2
says "your whole message is", rules line 1 would add the could-not-read-the-page line; I followed step 2. (c) Clear.
(d) 24.

**U fly, timing conflict.** (a) Match. (b) G1, G5. (c) WRONG TIMING LIKELY: the warning says only "the other forecast
has snow or rain on your travel day". The JSON says more: the European forecast (45 of 50, 90% wet tomorrow) starts
the storm tomorrow, Wed 20 Jan, and would have him fly TODAY. The message says "Snow starts Thu 21 Jan" and "fly
tomorrow". If the European is right he lands in the storm. Nothing tells him to fly today if he can. (d) 188/190 (233).

**V late only by rain.** (a) Match. (b) G1. (c) RISK OF A WRONG GO: cut for length were "Closure risk WATCH" (23 and
18 in forecast) and "thin record ... two misses in four ... Information, not a call: your choice". Left: "Without
that light weather this would be a fly call ... If you go: fly to Fresno tomorrow". (d) 107/150 (194; the 51-word
closure line was the last cut, taking it from 158 to 107).

**W short run** (half-read + FLY TOMORROW). (a) Match (25 of 26, bar 25). (b) The JSON has no `short_run` field, so
the rules' short-run warning never fires; only the half-read lines speak of it. (c) Contradiction on screen: "today's
level may read LOWER than it really is: this could be a fly call" two lines above "FLY TOMORROW". He will fly, which
the data supports, but with the Closure WATCH line cut. Subject: "Half a read: the American forecast is short", no
call in it. (d) 167/190 (266).

**X fly, European only.** (a) Match. (b) The half-read rule offers three wordings; `degraded` here is "the American
forecast reads 0 mm of water ... against 90 mm in the other: one of the two may be misread", which fits none; my
wording. `american_forecast_degraded` is absent, so the rule gives "Today's level may read a little low". (c) WRONG
DECISION LIKELY (fly when he should not): the level may be too HIGH here, not low. The message then says "Treat it
as a possible", then "Do now: get on a flight", then "Odds: about 8 in 10 for calls like this (8 of 8 ...)", which is
false for this call (the JSON's own `track_record`: "NO track record"; American 12 of 31). Headline FLY TOMORROW, and
the rules say he flies on FLY TOMORROW. Closure WATCH (23 in) cut. (d) 186/190 (269).

**Y quiet.** (a) No numbers. (b) None (file name says under-bar, verdict WATCHING: same kind). (c) Fine. (d) 10. No email.

## Overall

**Could a message lead to a wrong decision? Yes, in these:**
- X (fly when he should not): European-only call with the American forecast possibly misread gets the full
  FLY TOMORROW form, "Do now", and "8 in 10 (8 of 8)" odds that belong to American-led calls only.
- Q (fly when he cannot get in): park closed past the fly day, message still says "Do now: get on a flight".
- U (fly a day late): the other forecast starts the storm on the travel day and would fly today; never said.
- C, E, V (go on a weak bet): the word limit removes "not a call: your choice", the odds and, in E, "Rain risk some
  ... real snow about 1 time in 3", leaving "this would be a fly call" / "a flight TODAY still gets you in".
- K (leave before the prize): told to stay through the old date while today's read moved the window a day later.
- J, O (miss the decision): a flight is booked for Sun 9 Mar but the message says the call comes Mon 10 Mar.
- N (stay home / false all-clear): a still-open quiet-day note is replaced by "No storm worth chasing".
- L (stay home): mitigated by "this could be a fly call. Ask Claude for a re-read".

**Rule lines that caused trouble, in order of harm**
1. "Stay inside the word limit given for each kind. If over, cut from the bottom of that kind's list, never a
   warning." The lists do not fit their limits (14 of 17 over, by up to 87 words; the closure line alone is about 50
   words, 37 of them fixed). The bottom of every list holds the disclaimers and risks, so obeying the rule deletes exactly those. "A
   warning" is undefined: by the rules' own wording it is a "Warning:" line; a reader who also protects risk lines
   keeps closure but loses odds, blend, and in L even WHEN and COUNTS.
2. "Odds: about 8 in 10 for calls like this (8 of 8 in a small record)" has no condition; next to "Warning: this call
   comes from the European forecast alone, which has no track record."
3. "Park closed ... 'The park is closed right now (...)'" is only a line; nothing changes the call or the Do-now.
4. "`timing_conflict`: 'Warning: the other forecast has snow or rain on your travel day.'" No forecast name, no date,
   no action; `other_forecast.would_fly_on` = today is never used on a fly call.
5. "otherwise: 'Today's level may read a little low.'" Wrong direction when the fault is a possible misread (X); and
   "this could be a fly call" is printed on a FLY TOMORROW (W).
6. HEADS-UP 2-4: the decision morning and stay length stay on `fly_on` after "use the earlier day as the flight day".
   "If the same as yesterday ... 'No change'" compares `storm_starts` only.
7. "Skip the note ... if yesterday's earlier row had the same flag true (already told)": a flag is not the content;
   the fly date moved.
8. TRACKING 3: "the later of `earlier_call.stay_through` and the aim day" ignores today's `stay_through` and window.
9. "<reason from closure_risk.reasons, under 15 words>", "<what the page says, under 12 words>", "one line naming
   what is wrong, from `degraded`": free text where the source is long, in jargon, or fits no offered wording.
10. LATE kinds carry no "European alone" or "1 C warmer" warning (C: 32 of 50 European, 2 of 31 American, 15 of 50
    if 1 C warmer).
11. MARCH BOOKINGS: no year, no lower bound, no action; "Wed 24 Feb" is fixed text.
12. BLEND ending tests the raw total, the text prints the rounded one ("about 5 in ... It reads lower").

**Contradictions between the task prompt and the rules file**
- Task step 2 "your whole message is ..." (failure) against rules line 1 (add the park line when the page could not
  be read and the message is not a quiet line) and "End of season" (add a last line).
- Task step 5 does not read the park page for "No change" and storm-under-way messages; rules line 1 exempts only "a
  quiet line" from "I could not read the park's alerts page". And the away one-liner and the faded-heads-up line are
  "the whole message" in the rules, yet step 5 has the page read for them and line 1 would add a park line.
- Task step 6 "Do not add advice, lines or numbers that it does not give" against the rules' free-text slots (park
  page, closure reason, half-read wording, TRACKING 7 "one sentence on what it shows instead").
- Task email rule exempts only the exact plain quiet line and "No change" lines: so "nothing to do" messages are
  emailed (storm under way every day it lasts, the away line, season over every day). Subject = "Storm watch: <first
  line>": doubles "Storm watch:" on most kinds, and carries no verdict when the first line is the park or half-read
  line (B, D, E, L, Q, W, X).
- Rules "He flies only on FLY TOMORROW" against a FLY TOMORROW that says "Treat it as a possible".
- Rules "Numbers come only from the JSON" against fixed-wording numbers that differ from the JSON that morning
  ("9 in 10 versions agree" on 31 of 31; "8 of 8" on a European call).
- Task step 4 returns 8 rows; rules speak of "an earlier row in the last 8 days" and "yesterday's row". If the
  afternoon read logs under the same prefix there are two rows a day and the window is 4 days. Not checkable here.
- Task step 3 says re-read up to twice; the rules then tell HIM to "Ask Claude for a re-read later this morning".

**Places two readers would write different messages**
The word-limit cut (whether to cut at all, what counts as a warning, whether the first lines count, lines or
sentences): this alone changes 14 messages. The closure reason and park wording. X's half-read line. The email
subject and whether S is emailed. 22.5 -> 22 or 23. "Closure risk low. Rain risk some ..." as one line or two. Stay
of 5 or 6 days in J. Whether MARCH BOOKINGS belongs on a replayed 2024 date. Whether W gets the short-run warning
(the case is named for it; the field is absent). "The same flag" with two flags. Whether B, D, E, X count as re-read.

**Kinds of morning the rules do not cover**
- Any go-message with the park closed, or the page showing a Highway 140 closure, chain control or a closure warning
  short of "closed".
- A fly call where the other forecast would fly today.
- A fly call from the European forecast alone; a `degraded` entry that is not missing / old / short.
- Two calls in `calls` other than "under way + later heads-up" (J has two heads-ups).
- A stay that runs into the away period when the fly day is before it; TRACKING or a heads-up during it.
- TRACKING for a call he passed on; TRACKING when today's window moved; when tracking ends; a new call while tracking.
- A heads-up that turns into LATE fly-today (use the held flight?); a heads-up that faded three or more days ago.
- A quiet-day note whose dates changed since yesterday; a half-read on a quiet-day note.
- A message that cannot be brought under its limit without cutting a warning.
- What "for this storm" means for an earlier HEADS-UP row.

**Changes I would make, most valuable first**
1. European-alone FLY TOMORROW: write it in the POSSIBLE form ("If you go"), drop the 8-in-10 line, say "no track
   record". Tie the odds line to `source` = gefs.
2. Park closed now: put it in the verdict line and replace "Do now" with "Do not book until the park reopens
   (<date>)"; say what a 140 closure or closure warning does.
3. Word limits: set them from the longest real message or shorten the blocks (closure sentence to about 15 words),
   and replace "cut from the bottom" with a named order: first the afternoon read, Highway 140, March bookings, the
   repeated "If 1 C warmer"; never "not a call: your choice", a non-low risk line, LATE SEASON, the odds. Say
   whether the first lines count.
4. Timing conflict: "The European forecast starts the snow tomorrow (<date>), your travel day: fly today if you can."
5. HEADS-UP: when the earlier day is used, give its decision morning and stay length; log the flight day told and
   compare that for "No change"; never "No change" when the other forecast's earlier day is new.
6. Quiet-day note already told: compare the fly date; if it moved, say "Yesterday's note still stands: it now means
   flying <date>", not "No storm worth chasing".
7. Half-read: wording per `degraded` type and per verdict; no "this could be a fly call" on a fly call; for a
   possible misread say the level may be wrong either way; have the task schedule the later re-read itself.
8. TRACKING: stay through the later of the old date, the aim day and today's `stay_through`; give the share, not
   "on track", when under about 7 in 10; no El Portal advice once he is inside.
9. LATE kinds: add the European-alone and 1-C-warmer warnings.
10. Email subject from the verdict, not the first line; no doubled prefix; no daily email for "nothing to do" and
    season-over lines after the first.
11. Fixed wording with fields for the closure reason; a rounding rule for halves; BLEND ending on the printed number.
12. March bookings: year, start date, and the action. Storm under way: name the forecast.
