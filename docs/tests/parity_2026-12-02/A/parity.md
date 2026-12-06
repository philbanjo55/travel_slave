# Parity check, reviewer A (TEST app, trip page outward)

20 facts checked; 16 are not fed by one source, 2 of them single-model (HRRR display weather, old raw-ECMWF stop curve). Same-source: day number (tile / bar / Details / brief), stop CHANCE for peaks-needing stops (card / stop page / Plans 1 day), change counts, settings table (but three caches).

Top mismatches
1. P-01 (high) Fine-under-cloud CHANCE: live page uses T's sky, saved week / 3-day Plans / Overview brief use calib. Emily's Pond Tue 1 Dec (robot): 76% vs 97%.
2. P-02 (high) Temperature, wind, weather code, visibility from one model (weather_forecasts primary ncep_hrrr_conus), not T's 7 sources, beside T's CHANCE.
3. P-03 (medium) Cloud / low / rain / gust = display pull's ~10-centre median; same card's strip and words = T's sky. Cunningham 4:30 PM HRRR 74 vs median 45.5; Moulton rain 14 (HRRR) vs 81% shown.
4. P-04 / P-08 (medium) Weather age and build: Re-plan bar "T's forecast 30 min old" vs stop card "35m old"; Feeds reports the old solver_score_builds + ensemble pull; t_day_sky takes the newest build, not the plan's build (Wed 22:00 UTC moved 44->38->52->31->30 across builds).
5. P-05 (medium) "Peaks out now": trip page = all trip cameras, stop page = nearest 3, Feeds = hills_visible words, Planner strip = label words, T = cameras + airport.

Also: P-06 stop chart falls back to solver_stop_curve (raw ECMWF, single model); P-09 drives: matrix vs stored legs (Thu Glacier View 3 vs 8 min) and the day bar total from T's own legs; P-12 offline copies saved per date/family at different times.

Method: code on /home/user/travel_slave/src (TEST app as shipped), SELECTs only, emulator run 19 screens (scratchpad/sense/after19). Guesses are marked "Guess" in parity.json.
