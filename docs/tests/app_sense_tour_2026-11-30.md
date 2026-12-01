# App sense tour, 30 Nov 2026 (first pass)

Phil: "These silly things are things you should have caught in app testing, not T testing. You never did app testing or
even running through the app to see if it even makes sense." The emulator walked Teton Live read-only (e2e section
`sense_tour`, run 46558152040, app = work branch 4327fc5, Monday 7:17 PM Jackson time) and saved every screen to
`e2e_shots`. Each screen was then read as Phil would read it. No pass / fail: this is the list of what does not add up.

Limits of this pass: the test build blocked the new read `t_day_sky` (and `planner_t_refresh_status`, `t_day_forecast`,
`t_week_audit`, `sun_vantage_framings`), so the cards showed no "N of M say peaks hidden" words, the fine-in-cloud stop
kept its old number (46%), and the Re-plan bar had no weather age. The guard now lets those reads through; rerun to see
the real cards. The stop-page weather fix (a325a79) was not in this build either. Screens after the Wednesday stop page
(T's plan preview, Stops tile, menu, feeds) had not arrived when this was written.

## What does not add up

1. **A day's stops are out of time order, and overlap.** Monday reads 6:25 AM, 3:30 PM, 4:45 PM, then 10:59 AM,
   11:48 AM, 12:18 PM, 3:08 PM. Swan Lake 3:08-5:13 PM sits on top of Shane Cabins 3:30-4:30 PM and North of Kelly
   4:45-5:15 PM.
2. **Day titles describe a plan that is gone.** Tuesday is titled "Taggart Lake / Taggart Lake sunrise · rest of the day
   open" and holds Cunningham Cabin, Teton Point, Snake River Overlook and Jenny Lake. Wednesday is "Oxbow Sunrise + Open
   Afternoon / ... Teton Pines ski" with no Oxbow and no Teton Pines. Monday's subtitle names Colter Bay.
3. **"On T's plan ✓" beside "112 min less than yours" and "your order 3".** If the day is T's plan there is no "yours"
   left to compare; the card still compares with the itinerary as it was before the Accept.
4. **Two scores that disagree on one card.** Details says "Week from today: T 3.6 · yours 4.1 good shots of big
   subjects" (yours better) under "T's day 4/10 · your order 3" (T better).
5. **Day number against its own cards.** Tuesday: "4/10 Toss-up day" above four cards that each say Long shot (33-38%).
   The day number is built from the older calibrated chance, the cards from the peaks-out chance.
6. **Hints that point nowhere.** "Day 3: Toss-up" under Monday's Shane Cabins: Day 3 was Sunday, already over; nothing
   else on the page numbers the days (tiles say SUN 29, MON 30); and the hint shows on a day that is itself over.
7. **Three verdicts on one stop page.** Shane Cabins, Wed 2:45 PM: stars "GOOD · Haze / low visibility · 10 of 10
   shootable", T's pill "Toss-up", and "At your 2:45 PM: long shot". Cunningham Cabin, Tue 7:15 AM: "Mainly clear",
   "POOR · After dark · 0 of 10 shootable", T "Long shot". (Stars and word already replaced in a325a79, not yet seen on
   the emulator.)
8. **"At your 7:15 AM: not scored yet"** on the stop page, while the trip page gives the same stop at the same time 33%.
9. **Day weather in Details is one source and reads against the cards.** Tuesday "Partly cloudy · 42% cloud",
   Wednesday "Overcast · 91% cloud · 6 fog stops", yet both days' stops are 33-39%. Badges VERIFIED / LIVE · Dec 1 /
   PREVIEW · Dec 2 / HIGH · 1d explain nothing.
10. **Garbled or cut text.** Stop chart labels drawn on top of each other ("BYOU 7:15"); the stop page's day strip opens
    on four past days of dashes and cuts the current day off at the edge ("Long sh"); 3D buttons cover the top third of
    the picture and sit on its labels ("HD" over "C5 · 21"); "2 s…", "10 of 10 shoot…".
11. **Words that mean nothing to a reader.** "your order 1", "same" on the week tiles, "no clock", "best light, 0 of 6
    models", "T (BL)", "T covers ~3 of 6 left".
12. **A finished day still sells a plan.** Monday at 7:17 PM: "1 h 49 driving · 59 min less than yours" next to "This
    day is over: nothing to change."
13. **Cunningham Cabin's shot is called "cabin" and aims at Mount Moran** ("First sun on Mount Moran (summit)").
14. **"Forecast today / 1 day out"** on Tuesday's and Wednesday's stop pages while it was Monday evening in Jackson: the
    count uses the phone's date (the emulator's clock is UTC), not the trip's.
15. **"T's day is lower than yours because it saves big subjects for better days"** in Thursday's Details, under a card
    that says T's day 5/10, your order 5, and "On T's plan ✓".
16. **Stops page: "Best: Mon · Skip"** for Teton Park Road. Monday is over, and the best day on offer is a Skip.
17. **Trip menu: "Daily plan alert: daily at 20:15 your time (13:15 trip time), when T's plans are in."** The alert is
    fixed to a UTC hour chosen for the Faroes: in the Tetons it fires at 1:15 PM trip time, 7.5 hours before T's evening
    plan exists. The line also uses a 24-hour clock where the rest of the app uses AM / PM.
18. **Every day's subtitle is stale, not only two.** Thursday: "SRO reshoot · Teton Point · Glacier View · JAC 4:19 PM"
    above Oxbow Bend, Willow Flats and Snake River Overlook. Thursday's day weather shows a snowflake with "0% max rain"
    and the badge "3 UNVERIFIED".
19. **The month's Claude spend flips at 7 PM Eastern.** The menu read "$0.00 of $200" at 9:26 PM ET on 30 Nov: real, not
    a glitch (November ended at $154.67), but the counter's month is UTC, so December began at 7:00 PM ET.

## What on the emulator is real, and what is not (Phil: "make sure you're running a real instance and that the data isn't skewed")

Real: the app code of the work branch, the live database (Teton Live's own stops, T's own plans, the real weather pulls,
cameras, spend), the real clock.

Not like his phone, found in the first pass: (1) the read-only test build refused five reads the app makes
(`t_day_sky`, `planner_t_refresh_status`, `t_day_forecast`, `t_week_audit`, `sun_vantage_framings`), so cards had no
"N of M say" words, the fine-in-cloud stop kept 46%, and the Re-plan bar had no weather age; (2) the machine's time zone
was UTC, his phone is US Eastern: "20:15 your time", "Forecast today / 1 day out" and the spend month were read against
the wrong day (findings 14, 17 and 19 are partly or wholly from that; recheck on the deeper run); (3) a fresh install:
nothing saved on the phone yet, "APP CODE: ?"; (4) writes are refused (by design), the maps have no Google key, 3D is
drawn in software.

Deeper run (46562077945): the five reads let through, the emulator set to US Eastern before the app starts
(`tour_like_phone`, check `tour-timezone-eastern`), and every request the test build refused listed at the end
(`INFO tour blocked: ...`) so no screen is judged on missing data without it being known.
