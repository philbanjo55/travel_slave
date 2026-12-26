# What the Teton trip will realistically give (26 Dec 2026, noon ET forecast)

Phil: "Go thru all past winters and give a realistic outcome from what we have right in front of us."

Good day = peaks out 2+ hours in a row in the hours he can shoot. Method: past days whose forecast, made the same number of days ahead, looked like each trip day's, and what the sky then did (`tools/trip_odds/`, data read from `replay_wx` and `replay_hidden_vote`, cameras for this December). Forecasts are saved for two past winters (2024-25, 2025-26, 124 days) and this December; airport-only sky record for older winters.

Three independent checkers (one own mix of two methods, one regression, one reviewer of the scripts). Middle of all: 0 good days ~8%, 1 ~22%, 2 ~27%, 3+ ~43%. Tuesday 29 Dec good ~73% (65-80); peaks out at both 8 and 9 AM ~40%, at both 10 and 11 AM ~50%; if Tuesday fails, another good day ~70%.

- Past days like Tuesday: 15 of 19 good in the two winters, 2 of 3 this December.
- Leave one winter out: well calibrated (days called over 60%: said 86%, got 87%).
- This December came in below its forecasts (7 or 8 good days of 25, about 11 expected). The "like this December" run in `sim.py` overcorrects (reviewer); a middle shift is used above.
- 3 and 4 Jan are 8 and 9 days out: no past record at that range, discounted by judgement.
- Past winters were judged by high cameras, which see over valley cloud: slightly generous. Novembers run clearer: not used.
