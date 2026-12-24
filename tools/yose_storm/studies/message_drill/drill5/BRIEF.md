# Drill 5: confirm the blockers are cleared

You are one of three independent reviewers; you do not see the others' work. Dry test: nothing is sent anywhere; no
network, database or git. Read only the files named here; write only into YOUR folder (given at the top of your task).
If you import message.py, copy it into your folder first and set PYTHONDONTWRITEBYTECODE=1.

Background. A watcher reads two ensemble forecasts each morning (American, 31 versions; European, 50) and decides one
of FLY TOMORROW (9 in 10 versions agree on 5 in+ of snow then a clear day; tomorrow is the last dry day), POSSIBLE
(6 to 9 in 10), HEADS-UP (5 in 10+, snow 3+ days off), LATE (called, but the storm starts today or tomorrow), the quiet
levels (none / WATCHING / UNDER THE BAR), or TRACKING (the mornings after a call). One person gets ONE message on his
phone at about 7 AM US Eastern. He photographs Yosemite Valley on the first clear morning after a snowstorm, flies from
the East Coast, must be in the valley before the snow starts, and flies only on FLY TOMORROW; anything weaker is
information and his own choice. He cannot travel 27 Dec 2026 - 4 Jan 2027 (being home ON 27 Dec is fine). The message
is built by code (message.py) from the watcher's JSON, the earlier mornings' logged rows, and what the park's page showed.

Files (under /tmp/claude-0/s/812067163339/scratchpad/drill5/):
- message.py : the builder. cases/<case>.json : 59 mornings (`out`, `earlier_rows` newest first, `park`, `park_text`,
  `away`). messages/<case>.txt : the message built, then its kind, email flag, subject, word count.
  Ignore any note like "ecmwf: only 0 of the 51 versions read reach <date>": an artefact of stored files.

Four earlier rounds found no wrong fact and a list of mornings where the words could lead to a wrong decision. Those
were reworked. Round 4 blocked these kinds, each for one reason; your first job is to say, for each, CLEARED or NOT
(quote the line that shows it):
 1. fly, warm storm (case AA): the head and odds must not read as a plain 8-in-10 call.
 2. fly on an unreliable read (W short run, AV day-old run, X / AH suspect read): bookings must be cancellable until a re-read.
 3. possible with the park closed (AM): must stay a choice, with its odds and pass line.
 4. heads-up faded (AN): must not say cancel on a morning the American forecast was not read; unknown verdict (AP) must not read as quiet.
 5. late, storm under way (AS, F2): a traveller on a late option must be followed for the whole storm.
 6. tracking (K, ZC, AK, AU): head and subject must carry an extra night; the travel day must say if the snow moved onto it.
 7. away (AC, R, R2): a trip whose only clash is flying home on 27 Dec is a real fly call; a held flight must be cancelled.
 8. quiet (ZB, AO, AY, I, Y): a short or missing American read is not an all-clear; a kept flight after a possible gets a cancel line.
 9. late fly-today (C, D, AX, AJ, AI): odds as the record has them; the park-closed version must still give the travel plan.
10. possible (Z, AQ, L, B): the pass line; the other forecast starting the snow tomorrow; American missing.

Then: rebuild all 59 with message.py and check facts and weekdays by code (report only what is wrong); read every
message and report ONLY a morning where a tired reader would do the wrong thing or cannot tell what to do; and run up
to 30 altered JSONs of your own through message.build() hunting for a wrong day to fly or book, a missed or wrong
cancel, contradictory lines, or a crash that does not end in the "could not be built ... not an all-clear" text.

Write <your folder>/REVIEW.md. Report back, plain text, at most 60 lines: the ten blockers (CLEARED / NOT), then real
problems worst first (case, the line at fault, the fix), then bugs with exact output, then one sentence: is this safe
to put live, yes or no, and the one thing you would fix first.
