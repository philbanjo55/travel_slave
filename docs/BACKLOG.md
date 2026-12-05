# Backlog

Phil's list of what's open. Current and upcoming only: an item leaves when it's done and Phil has been told.
Updated: Fri 4 Dec 2026, ~9:55 PM ET. The live page: https://claude.ai/artifact/VkQUAzvQkHiBLKsWkonQKH Times are US Eastern.
Saved in the repo (`docs/BACKLOG.md`) and in the database (`backlog_docs`, key `backlog`). Ask Claude "what's on the backlog?" for the latest.

## Now: being tested or worked on

| # | Item | Status |
|---|------|--------|
| 1 | **Look-around fixes** (numbers instead of words in 9 places) + **green box = the day you opened** | On your TEST app since ~9 PM. Emulator double-checking now; anything it breaks gets undone. |
| 2 | **White "T 3:00 PM" tag** on the days T goes (option A) | On your TEST app since ~10 PM. Emulator runs after #1's. |
| 3 | **Before / after page** for tonight's app changes | After the emulator runs. |
| 4 | **Why morning odds run hopeful** (item 9) | Lead: the odds were learned from the high cameras (resort, Idaho side); the valley cameras see the peaks less often in the morning. Next: a fuller check, then three independent checkers, then to you. |

## Next

| # | Item | Status |
|---|------|--------|
| 5 | **Accept never removes a rated stop** (held, off) | Built and tested, turned off at your word. Problem and fix to decide: see "Decision needed" below. Until it's on, don't tap "Use T's plan" on Teton Live. |
| 6 | **Light tie-break: test turning it off on every trip** | You said yes (5 Dec). Bench runs on today's live T, Teton + Faroes, graded per shot (the Bøur double count is fixed in the test tools). |
| 7 | **Camera-look margin** on Teton Live | Compare its plans with T's on mixed mornings, then report. |
| 8 | **Re-plan before dawn**, first real check | Sat 5 Dec ~7:30 AM: a Re-plan before dawn should re-plan today, not "tomorrow on". |
| 9 | **Test tool fix**: the rule audit flags "nailed again" from a rounded number (Fossá) | Test lane only. |
| 10 | **Pre-trip readiness check** | Week of 21 Dec. |
| 10a | **Re-check morning odds after a week of the copy filter** | ~10 Dec. |
| 10b | **Call the park road line 307-739-3682** (you) | Mid-December, then the night before each ski day. |
| 10c | **Backup airport (Driggs) quiet since 2 Dec** | Jackson is reporting fine; Driggs is only the fallback. Find out why. |
| 10d | **Which app you carry on the trip** (you, by 21 Dec) | Everything since 16 Nov is TEST-app only; the main app is 3 weeks behind. |
| 11 | **The real trip** | 29 Dec – 4 Jan. |

## Decision needed (you)

| # | Item |
|---|------|
| 0 | **Take off the 2 shots inside the winter closure**: the park said no (1 Dec) to the Snake River floodplain 15 Dec - 1 Apr. Shots S10 (Snake River 'Grand (your photo)', on the terrace) and B2 (Blacktail 'river foreground'). Blocked by the session's safety check when I tried; needs your yes. Neither is starred, so T's plans don't change. |
| A | **How Accept should treat a rated stop T skips** (item 5). See below. |
| C | Did you make the 23 Nov calls? Ranger 307-739-3399 (Signal Mountain / Colter Bay lots plowed, Taggart trails open for skiing); Teton County Parks 307-733-5056 (Emily Stevens lot plowed, levee groomed). |
| B | Optional: Emily's Pond to Wednesday morning (frees Tuesday sunrise, 87%, for a GOD). One Tell T note does it. |

### Item 5 explained

What happens today: "Use T's plan" applies T's whole week to your itinerary. Any rated stop T's week leaves out is
set aside (taken off its day). That's how Taggart & Bradley disappeared from Teton Live twice.

What the held fix did: leave a skipped rated stop on its day, so T can still use it in a later re-plan. Tested on
Teton Live (rolled back after): Taggart stayed on Tue at 6:30 AM, rated B, nothing lost. Two side effects:

1. **Leave-motel time follows the skipped stop.** Accept sets "Leave motel" from the first stop on the day. Taggart
   (6:30 AM) is first, so it says leave at 6:01 AM, though T's first real stop is Swan Lake at 7:45 AM.
2. **A clash warning.** Taggart runs 6:30 AM to 1:10 PM, over the top of T's Tuesday stops, so Accept lists it as a
   clash, even though T isn't planning it that day.

Ways to fix it:

- **Option 1 (my pick): skipped stops are ignored for times.** Leave-motel and back-at-motel times follow T's
  planned stops only; a skipped stop keeps its own time, shows faded ("T skips this"), and isn't counted as a clash.
  Smallest change, nothing else moves.
- **Option 2: move skipped stops to the end of the day**, after T's stops, keeping their time label. Times stay
  right, but the day list gets out of clock order.
- **Option 3: a "wanted, not today" list.** Skipped stops leave the day but stay rated in a list T plans from.
  Cleanest picture, but a bigger change to the app and to T.

## Later (parked)

- Look-around leftovers: "Not in T's week" lists could show each place's best %; old Planner screens and the main
  app's stop section still show words (left on purpose).
- Stops page "Best: Sat · 72%": every place shares one sky, so "best day" is mostly T's pick for that place. Wording may
  need a rethink.
- App walk-through, next sweep: `docs/tests/app_sense_tour/PARKED.md`.
- Trip note, Moulton barn (park, 1 Dec): most construction fencing gone; reach the viewing area over a bridge near the entrance; stay inside the lowered rope fence.
- Jenny Lake never fits a day after a 9 AM start (sleep-in days only).
- Teton shot questions: Bradley Lake 'east shore' is a map guess; one uncropped 4x5 scan with the lens noted settles the 3D frame size.
- Turn off the old comparison planners (after the trip).
- Faroes Live: stop weather not refreshing on most days (Teton fine).
- Faroes items (Teton only for now): shot review, boat dates, days 8-15 forecast, spring camera reading.
