# Fresh look at the TEST app: reviewer brief (read all of it first)

Phil is a landscape photographer (large-format film), not a programmer. His TEST app (React Native, `src/` in
/home/user/travel_slave) plans photo trips. A planner called "T" picks which place to shoot when, from 7 weather
sources and webcams. Phil reads the app on his phone during the trip. You are an independent reviewer: read the app
screen by screen as Phil would, and list everything that is wrong, confusing, contradictory or that would make him
distrust it.

## What you have
- Screenshots (JPG, open them with the Read tool) of an emulator walking every screen of the practice trip
  "Teton Live" (trip days Fri 27 Nov - Thu 3 Dec 2026; taken Thu 3 Dec ~5 PM Jackson time = the trip's LAST day,
  evening). Your folder is named in your task.
- The text the test read off each screen: the job logs named in your task (lines `TEXT [tour-...]`, and `CHECK` lines).
- The app code (read only) to understand what a screen means: /home/user/travel_slave/src.
- Live data, read only, if you need to check a number: `/tmp/claude-0/-home-user-travel-slave/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/speed/q.sh "<one select>"`
  (JSON out; avoid the words `drop` and `delete from`). Trip id 7e57bed0-0000-4000-8000-000000000003.

## Rules
1. Do NOT open anything under /home/user/travel_slave/docs/tests/app_sense_tour/, nor any `review_after*`, `verify_after*`,
   `ROUND*`, `TRIAGE*` or `PARKED*` file anywhere. You must not know earlier findings: this pass is independent.
2. Change nothing: no edits, no commits, no database writes.
3. Emulator artefacts are not app problems: the phone clock / time zone of the emulator, test taps, screens caught
   mid-load (say so if unsure), the test robot trip. A blank 3D view on the emulator's software graphics is not a finding.
4. Every finding needs: the screenshot file name(s), the exact words on screen (quote), and why it is wrong for Phil
   (two numbers that disagree, words that mean nothing to him, a time that cannot be right, a button that does nothing...).
   If you checked it against code or data, say what you found. If unsure, say "unsure" and why.
5. Phil's own rules for screens: no long text; plain words (no codes or internal names); every time in the TRIP's
   time zone; the same thing (chance, weather, times, counts) must read the same everywhere it shows.

## Output
Write your findings to the file named in your task as a JSON list:
[{"id": "<your letter>-1", "title": "<one plain line>", "screens": ["<file>", ...], "quote": "<exact words>",
  "why": "<why it is wrong for Phil>", "checked": "<what you checked in code/data, or 'not checked'>",
  "sure": "sure|unsure", "weight": "high|medium|low"}]
Then end with a short summary (count by weight). Also list in one line what you checked and found fine.
