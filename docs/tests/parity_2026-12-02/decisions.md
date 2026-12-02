# Parity fixes: Phil's decisions (one at a time)

| id | decision | date | note |
|---|---|---|---|
| Q-01 | FIX | 2 Dec 2026 | Weather card + day line: every number = middle value of T's own models for the trip (Teton: ECMWF, GFS, ICON, GEM, UKMO, Meteo-France, JMA, + HRRR on the near days), from the display weather pull. Correction to the review: HRRR IS one of T's Teton sources (near days); the problem is one model shown alone next to a 10-centre median that includes models T does not use (MET Norway, ECMWF AIFS, CMA, NBM). |
| Q-02 | FIX | 2 Dec 2026 | One shared chance helper that always uses the day's sky (+ stop positions for the dark rule): old Planner 3-day view, Overview brief, fetchPlans, and the phone's saved week (save each day's sky with it; until saved, offline shows what it does today). App only. |
| Q-03 | FIX | 2 Dec 2026 | One day-number rule for week tile and day bar = the opened day's (stops still ahead, each place once, Nailed left out), applied to T's plan with the clock. App only. |
| Q-04 | FIX | 2 Dec 2026 | Feeds shows T's own times (T's forecast download, T's newest plan, camera reading); old-planner 'Planner scores' and ensemble rows go. Trip-page 'T's forecast' and stop card 'stop weather' ages stay, clearly named (two real pulls). Server (solver-actions feeds) + app. |
| Q-05 | FIX | 2 Dec 2026 | Drive line uses only T's drive matrix (or its saved copy); never stops.drive_override_minutes on the new look; no minutes shown until the matrix is there. App only. |
