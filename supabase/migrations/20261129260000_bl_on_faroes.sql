-- BL (GOD first + strict ladder + 7 days of forecast) on both Faroes trips (Phil, 29 Nov 2026: "why wouldn't we use it
-- for faroes? The BL? If it's the same"): the 33-period Faroes bench tied (GOD + S shot 0.00 +/- 0.18), so one model
-- everywhere but the real Teton trip and the robot trip. Revert per trip: planner_t_model(<trip>, 'old').
select planner_t_model('7e57bed0-0000-4000-8000-000000000002', 'new');
select planner_t_model('e04fbc9d-86b1-42b2-bf08-fc65a18e665d', 'new');
