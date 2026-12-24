# Drill 4: read the storm-watch messages as their reader would

You are one of three independent reviewers. You do not see the others' work. Dry test: nothing is sent anywhere; no
network, no database, no git. Read only the files named here; write only into YOUR folder (given at the top of your task).

Background. A watcher reads two ensemble forecasts each morning (American, 31 versions; European, 50) and decides one
of: FLY TOMORROW (9 in 10 versions agree on 5 in+ of snow then a clear day; tomorrow is the last dry day), POSSIBLE
(6 to 9 in 10), HEADS-UP (5 in 10+, snow 3+ days off), LATE (called, but the storm starts today or tomorrow), quiet
levels (none / WATCHING / UNDER THE BAR), TRACKING (the mornings after a call). One person gets ONE message on his
phone at about 7 AM US Eastern. He photographs Yosemite Valley on the first clear morning after a snowstorm, flies from
the East Coast, must be in the valley before the snow starts, and flies only on FLY TOMORROW; anything weaker is
information and his own choice. He cannot travel 27 Dec 2026 - 4 Jan 2027. The message is now BUILT BY CODE from the
watcher's JSON, so the same JSON always gives the same words. Your job is to judge the words.

Files (under /tmp/claude-0/s/812067163339/scratchpad/drill4/):
- message.py : the code that builds the message (read it: it is the specification).
- cases/<case>.json : 46 mornings. `out` = the watcher's JSON that morning (replays of real stored forecasts for
  dates up to Dec 2026; built runs for 2027 dates), `earlier_rows` = what was logged on earlier mornings (newest
  first), `park` / `park_text` = what the park's conditions page showed, `today`, `away`.
  Ignore any note like "ecmwf: only 0 of the 51 versions read reach <date>": an artefact of the stored files.
- messages/<case>.txt : the message built for that morning; after "---" its kind, whether it is also emailed, the
  email subject and the word count.

Do, for every case:
1. FACTS: check every number, date, weekday, count and forecast name in the message against the JSON (compute
   weekdays with code). List anything wrong. Also check the message is the right KIND for the JSON and the earlier rows.
2. DECISION: say in one line what a tired person would DO after reading it. Then say whether that is what the data
   supports. Flag any message that could lead to a wrong decision: flying when he should not, staying home when the
   data says go, flying a day late, booking the wrong day, leaving before the clear morning, cancelling something he
   should keep, or relaxing when he should not.
3. WORDS: any sentence that is unclear, contradicts another, uses jargon, could be misread at 7 AM, or is missing
   (something he needs to act and is not told). Is the first thing he must do in the first three lines?
4. Anything the email flag or subject gets wrong (a message he must not miss that is not emailed; a subject that
   hides the verdict; a nothing-to-do message that is emailed).

Then overall, in <your folder>/REVIEW.md:
- The messages that could cause a wrong decision, worst first, each with the exact sentence at fault and the fix.
- Bugs in message.py you can point to (line or function, and the case that shows it).
- Wording changes, most valuable first (quote the current text, give the replacement).
- Kinds of morning that are not among the 33 and that message.py would handle badly (reason from the code; say what
  it would print).
- A verdict per kind: ready / ready with small fixes / not ready.

Report back, plain text and compact: one line per case ("<case>: ok" or "<case>: <problem in under 30 words>"), then
your overall section in full.

Round 4 note. This is the fourth round; three earlier reviewers found no wrong fact and a list of wording and
decision faults, which have been reworked. Spend your effort on (2) DECISION and on contradictions inside a message:
find any morning where a tired reader would do the wrong thing, or cannot tell what to do. Do not list polish.
Check facts by rebuilding with message.py and computing weekdays, but report only what is wrong. Also run your own
altered JSONs through message.build() to look for mornings that break it (crashes, contradictory lines, a wrong day
to fly or to book, a missed cancel, a traveller left without instructions), and report each with the exact output.
Keep the report to: the cases with a real problem (one line each, worst first), bugs with the line and the output,
and a verdict per kind (ready / not ready, with the one thing that blocks it).
