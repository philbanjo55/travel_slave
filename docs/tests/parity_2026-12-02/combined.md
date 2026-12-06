# Parity audit, fact-check (2 Dec 2026)

Two reviewers' findings (A 20, B 18) checked against the app code (branch ccr-dba965ff-afy6cz), live RPC definitions / data (SELECT only) and run 19 screens, merged into one list. Read-only: nothing changed.

| id | fact | from | verdict | severity | Phil sees | fix where |
|---|---|---|---|---|---|---|
| Q-01 | A stop's weather (temperature, wind, cloud, low cloud, rain chance, gusts, words, hourly strip) on the stop page card and the day's DAY WEATHER line | A P-02, A P-03, B P-01, B P-03 | CONFIRMED | high | yes | server + app (display only, T untouched) |
| Q-02 | CHANCE (and the day number built from it) for visits with no peaks number of their own (fine-under-cloud stops, your rows T did not score) and stays in the dark | A P-01, A P-12 (part), B P-07, B P-08 | CONFIRMED | medium | yes | app only |
| Q-03 | The day number (N/10): a week tile when closed vs the same day opened (tile + day bar) | A P-17, B P-09 | CONFIRMED | medium | yes | app only |
| Q-04 | How old the weather / plan is, and the update times on Feeds | A P-04, B P-04 | CONFIRMED | medium | yes | server (solver-actions feeds) + app |
| Q-05 | Drive minutes between two stops (timeline drive line vs T's legs / day bar total) | A P-09, B P-13 | CONFIRMED | medium | yes | app only |
| Q-06 | A stop's tier and shot mark (Nailed / Go back / Missed) on the trip page, stop page and Stops page | A P-11, B P-10 | CONFIRMED | medium | yes | app only |
| Q-07 | The stop chart's dotted 'typical light' curve on days T has no forecast build for | A P-06 | CONFIRMED | medium | no | app (or server: solver_stop_curve light-only) |
| Q-08 | What the phone's saved (offline) copy shows across screens | A P-12 | UNPROVEN | medium | yes | app only |
| Q-09 | A visit's CHANCE on the card vs the stop chart / best window / sky words at the same time | A P-07, B P-05 | CONFIRMED | low | yes | server (t_day_sky, display RPC; T untouched) |
| Q-10 | Which T build feeds the sky words / chart (t_day_sky) vs the plan on screen | A P-08, A P-16, B P-06 | CONFIRMED | low | no | server (t_day_sky) |
| Q-11 | 'Cameras now: peaks hidden / clear' on the trip page vs a stop page (and what T counts) | A P-05 (part), B P-14 | CONFIRMED | low | yes | app (or server: one 'peaks now' RPC from t_truth) |
| Q-12 | The words under a camera picture (its reading) | A P-05 (part) | CONFIRMED | low | yes | app only |
| Q-13 | Temperature on a trip-page stop card vs the same stop's page | B P-02 | CONFIRMED | low | yes | app (with Q-01) |
| Q-14 | Today's week tile: its mini curve vs its number | A P-15 | CONFIRMED | low | yes | app only |
| Q-15 | Good-shots number in the stop chip popover | A P-10 | CONFIRMED | low | no | app only |
| Q-16 | Best time for a stop: 'Try 10:00' chip vs the stop page's best window | A P-13 | CONFIRMED | low | no | app only |
| Q-17 | Today / time zone on the trip page and stop page | A P-14, B P-12 | UNPROVEN | low | no | app only |
| Q-18 | A place's mark across repeat visits (Stops page vs stop page) | B P-11 | UNPROVEN | low | no | app only |
| Q-19 | Sunrise / sunset on the stop weather card vs the day bar's 'sunset 4:45 PM' | A P-19 | WRONG | low | yes | app (wording) |
| Q-20 | How many sources a count is out of ('N of M say') | B P-16 | WRONG | low | yes | app (tidy only) |
| Q-21 | Change counts: week tile vs day bar vs Accept bar | A P-20, B P-18 | WRONG | low | yes | none |
| Q-22 | A stop's CHANCE on the card, the stop page and Plans 1-day | A P-18 | PASS | low | yes | - |
| Q-23 | Best day for a place | B P-17 | PASS | low | yes | - |
| Q-24 | Camera status / picture age (Feeds vs stop hero) | B P-15 | PASS | low | yes | - |

Counts: CONFIRMED 15, UNPROVEN 3, WRONG 3, PASS 3

## The two disagreements

- **Day number, tile vs opened day (A P-17 'same' vs B P-09 'not'): B is right (Q-03).** The closed tile is dayTen(T's plan) (Option3.tsx:157); an opened day with no changes shows cardsTen(your rows) (TripScreen.tsx:325-332) and writes it over its own tile. They differ today (T's visits that ended since the last re-plan) and with repeat entries of a place. A's check used Wed and Thu, which both had changes, where cardsTen is not used.
- **Change counts (A P-20 'same' vs B P-18 'not'): A is right for tile vs day bar** (one changeCount; run 19 Wed 3 = 3, Thu 6 = 6). B compared the tile with the Accept bar, which counts a different thing (the whole week's stop rows) under different words: not a parity gap.

## Corrections to the reviewers

- B P-16 (count falls back to 6 / 8): forecastCount has no caller; every count reads the sky.
- B P-04 (third age on the day bar): the day bar no longer shows an age; t_day_forecast only feeds 'Too far out for a forecast'.
- A P-19 (sunset): same engine, two different stops.
- A P-10, A P-13 and B's isToday are on the old look only (not on the TEST app's cards).
- A P-01 is real but mostly off the main screens: online the trip page, week tiles and stop page all use the sky; the 97% shows on the old Planner (behind the menu) and in the saved copy (offline / first moment on open).
