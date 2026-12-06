# Parity fixes: Phil's decisions (one at a time)

| id | decision | date | note |
|---|---|---|---|
| Q-01 | FIX | 2 Dec 2026 | Weather card + day line: every number = middle value of T's own models for the trip (Teton: ECMWF, GFS, ICON, GEM, UKMO, Meteo-France, JMA, + HRRR on the near days), from the display weather pull. Correction to the review: HRRR IS one of T's Teton sources (near days); the problem is one model shown alone next to a 10-centre median that includes models T does not use (MET Norway, ECMWF AIFS, CMA, NBM). |
| Q-02 | FIX | 2 Dec 2026 | One shared chance helper that always uses the day's sky (+ stop positions for the dark rule): old Planner 3-day view, Overview brief, fetchPlans, and the phone's saved week (save each day's sky with it; until saved, offline shows what it does today). App only. |
| Q-03 | FIX | 2 Dec 2026 | One day-number rule for week tile and day bar = the opened day's (stops still ahead, each place once, Nailed left out), applied to T's plan with the clock. App only. |
| Q-04 | FIX | 2 Dec 2026 | Feeds shows T's own times (T's forecast download, T's newest plan, camera reading); old-planner 'Planner scores' and ensemble rows go. Trip-page 'T's forecast' and stop card 'stop weather' ages stay, clearly named (two real pulls). Server (solver-actions feeds) + app. |
| Q-05 | FIX | 2 Dec 2026 | Drive line uses only T's drive matrix (or its saved copy); never stops.drive_override_minutes on the new look; no minutes shown until the matrix is there. App only. |

Phil, 2 Dec 2026 (after Q-05): "if the risk is low or medium then fix for all of these. Only don't fix if it might break something." So the rest is decided by risk:

| id | decision | why |
|---|---|---|
| Q-06 | FIX | one ratings / marks store for trip page, stop page, Stops page (low-medium) |
| Q-07 | FIX | stop chart's typical-light curve from T's light-only scores, never the old ECMWF build (low) |
| Q-08 | LEAVE | one offline snapshot per plan = rewrite of how the phone saves everything; could break offline use on the trip. Q-02 already saves the sky with the copy. |
| Q-09 | FIX | card number and chart from the same stop's curve (display RPC, low-medium) |
| Q-10 | FIX | t_day_sky reads the live run's build with a fixed tie-break, never a lab build (low) |
| Q-11 | FIX | 'cameras now' says which cameras; trip page = T's own camera vote (low-medium) |
| Q-12 | FIX | one wording for camera readings (= parked N8-3 wording) (low) |
| Q-13 | FIX | with Q-01 (same weather row and rule on card and stop page) (low) |
| Q-14 | FIX | today's tile curve greys / drops the visits that are over, like its number (low) |
| Q-15 | FIX | drop the good-shots number from the old-look chip popover (low; not on the new look) |
| Q-16 | LEAVE | the 'Try' chip is not on the new look; nothing on screen to change |
| Q-17 | FIX | trip time zone everywhere (low) |
| Q-18 | FIX | Stops page joins repeat visits by name, as the server does (low) |
| Q-19..Q-21 | none | claims were wrong |
| Q-22..Q-24 | none | already one source |
