# Parity check, reviewer B (2 Dec 2026)

Worked outward from the data sources: the fetchers in services/*.ts, the RPCs (t_day_sky, t_day_forecast, t_day_drives, planner_t_refresh_status), the solver-actions actions (frames, feeds, stop_settings, stop_curve) and the AsyncStorage caches.

18 facts checked. 14 are not fed from one source. 4 use T's 7-source build for nothing, or for only part of what they show (P-01, P-02, P-03 rely on single-model weather). Details are in parity.json.

## Top 5
1. **P-01 (high): the stop weather card mixes three sources.**
   - Temperature and wind come from one model (live: HRRR, the primary model).
   - Cloud, low cloud and rain chance are a median of about 10 Open-Meteo centres, which are not T's 7 sources.
   - The sky words and the hourly strip come from T's build.
   - Example, 3 Dec at Oxbow Bend: HRRR says 100% cloud and the median says 92.5%. T's peaks-out share is a third number again.
2. **P-03 (high): the day weather line under the day bar has the same mix.**
   - Temperature range: the primary model.
   - Gusts and rain: the median of centres.
   - Words: T's build.
3. **P-04 (medium): three different "weather age" sources.**
   - Re-plan bar: planner_t_refresh_status.
   - Day bar: t_day_forecast.
   - Stop card: weather_forecasts.fetched_at.
   - Screenshot: "T's forecast 30 min old" and "stop weather 35m old" were on screen at the same moment.
4. **P-09 (medium): a day's number changes when you open it.**
   - A closed week tile shows dayTen of T's plan.
   - The opened day, when it has no changes, shows cardsTen, which is built from your own rows.
5. **P-07 / P-08 (medium): CHANCE is worked out without T's sky in some places.**
   - Where: the old Planner screens, the 3-day Plans view, and the offline saved week. They use withChance / oneChance with no t_day_sky.
   - Effect: fine-under-cloud stops, visits without a peaks number and stays in the dark show a different number than on the trip page.

## Also
- **P-05:** the card number (visit.peaks from the plan's build) is about 1 point off the chart, best window and words, which use t_day_sky.
  - Live, 3 Dec: card 28, chart 27.
  - Cause: t_day_sky reads one fixed stop, and the app keeps two separate caches of it.
- **P-06:** t_day_sky can pick a lab build.
  - Three earlyf builds share one created_at (15:56:05 UTC, 2 Dec), and the query picks by created_at only.
- **P-10:** the same settings table sits behind three caches.
  - The Stops page cache is not cleared by forgetTiers, so it can lag a tier or mark change.
- Smaller items:
  - P-12: one label still uses the phone's date (DayScoreCard isToday).
  - P-13: the drive line falls back to drive_override_minutes (Google) when T's drive times are missing.
  - P-14: "cameras now" uses all trip cameras on the trip page but the 3 nearest on a stop page.
  - P-16: the source count falls back to a hard-coded 6 or 8.
  - P-18: the change count on the tile differs from the Accept preview's count.
- Same source, no fix needed:
  - P-17: best day for a place.
  - P-15: camera status, mostly.
  - P-10 / P-11: the underlying data is shared.

## Not covered
I did not run the emulator and did not read TChart, MapTab, SetupTab or PlanCheck in depth.
