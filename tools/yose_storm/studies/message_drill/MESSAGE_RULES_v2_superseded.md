# Storm watch: how to write the morning message

Version 2 (24 Dec 2026), after message drill 1. These are the rules the morning task follows to turn the watcher's
JSON into the one message the reader gets. They are tested by replaying stored mornings (`studies/message_drill`).
Change them only with the owner's OK, and rerun the drill after any change.

## Who reads it

One person, on a phone, at about 7 AM, possibly half awake. He wants to photograph Yosemite Valley on the first clear
morning after a snowstorm and flies from the US East Coast. He must be in the valley before the snow starts. He flies
only on FLY TOMORROW; everything weaker is information with honest odds, and going on it is his own choice.

## Style (every message)

- Write to him as "you". Short plain sentences. No jargon. Say "versions" for forecast versions.
- Every date as weekday, day, month: "Wed 28 Feb". Never a weekday alone, never a bare date. Work each weekday out
  from the date; do not guess.
- Inches as whole numbers ("about 13 in"), except under 3 in (one decimal).
- Numbers come only from the JSON. If a field these rules name is missing or null, leave that sentence out; never
  invent a value and never mention that a field was missing.
- Lines in the order given. Leave a line out when its condition is not met. Do not add lines that are not here.
- Stay inside the word limit given for each kind. If over, cut from the bottom of that kind's list, never a warning.
- Text in quotes below is the wording to use, with the <fields> filled in.

## Where things are in the JSON

`verdict`; `best.why` = W below (the call's facts); `calls`; `degraded`, `reread_advised`, `american_forecast_degraded`;
`closure_risk`; `tracking`, `earlier_call`, `forecast_level_today`; `nbm`, `nbm_own_fly_tomorrow`, `nbm_own_fly_size`;
`long_spell`; `late_season`; `season_over`; `read` (today's date).

In W: `source` (gefs = American, ecmwf = European), `calling`, `counted`, `strong_bar`, `above_strong_bar`,
`if_1c_warmer` [x, y], `other_forecast` {calling, counted, level, storm_starts, would_fly_on}, `storm_starts`, `fly_on`,
`decision_morning`, `clear_day_window` [first, second], `clear_day_most_likely`, `stay_through`, `fly_home_from`,
`storm_snow_in`, `rain_risk` {level, storm_temp_c, versions_too_warm, counted}, `timing_conflict`, `temperature_edge`,
`short_run`, `track_record`, `late_kind`, `fly_today` {fly_on, grade}, `early_weather` {today, tomorrow, late_only_by,
real_snow_starts, would_be_if_it_did_not_count, fly_tomorrow_arrives}.

"Tomorrow" is `read` + 1 day. "The other clear day" is the day of `clear_day_window` that is not `clear_day_most_likely`.

## The first lines, in this order

1. **Park closed** (only if the park's conditions page says the park or the valley is closed now):
   "The park is closed right now (<what the page says, under 12 words>)." If the page could not be read and the
   message is anything but a quiet line: "I could not read the park's alerts page: check it before you go."
   If the page shows the park open, say nothing about it.
2. **Half a read** (only if `reread_advised` is still true after the re-reads): one line naming what is wrong, from
   `degraded`, in plain words: "Half a read: the <American / European> forecast <could not be read / is a day old /
   is short (<n> of <m> versions)>." Then:
   - if `american_forecast_degraded` is present: "Every tested fly call came from the American forecast, so today's
     level may read LOWER than it really is: this could be a fly call. Ask Claude for a re-read later this morning."
   - otherwise: "Today's level may read a little low."
   - and, only when the verdict is none, WATCHING or UNDER THE BAR: "This is not an all-clear."
3. **The verdict line** for the kind of message (below).

A status of "partial" with `reread_advised` false is a normal read: no half-read line.

## Building blocks

**COUNTS** (one line): "<calling> of <counted> <American / European> versions<BAR>; <other>." Then, when `if_1c_warmer`
is present: " If 1 C warmer: <x> of <y>."
- BAR (only on FLY TOMORROW and POSSIBLE): `above_strong_bar` > 0: " (<n> over the bar of <strong_bar>)"; = 0:
  " (right at the bar of <strong_bar>)"; < 0: " (<n> short of the fly bar of <strong_bar>)".
- <other>: "the <European / American> forecast <calling> of <counted>", adding ", under 6 in 10" when its share is
  below 0.6; or "the <European / American> forecast was not read" when its calling is null.

**WHEN** (FLY TOMORROW, POSSIBLE): "Snow starts <storm_starts>. Clear morning most likely <clear_day_most_likely>
(could be <the other clear day>). Stay through <stay_through>; fly home <fly_home_from> or later."

**BLEND** (one line; only when `nbm` exists, has no `error`, and the kind lists it):
- `nbm.storm` present: "Weather Service blend: about <storm.total> in on the valley floor, snow from <storm.starts>,
  clear around <storm.clear_likely>." Then exactly one ending: if total is under 5: " It reads lower."; else if
  `storm.starts` is the same day as W's `storm_starts` or one day either side (or W has no `storm_starts`):
  " It agrees."; else: " It agrees on the storm but starts the snow <later / earlier>."
- `nbm.storm` null: "Weather Service blend: no storm of 3 in or more on the valley floor (largest three days
  <largest_3day_floor_in> in). It reads lower."
- The blend never changes a level and never softens a call: it is right on average but off by more than half on
  about half of storms.

**RISKS** (one or two lines):
- Both low: "Closure risk low. Rain risk low."
- Closure WATCH or HIGH: "Closure risk <WATCH / HIGH>: <reason from closure_risk.reasons, under 15 words>. The park has
  closed with no notice in big storms; with a valley room you may be allowed to stay or be sent out with a refund.
  Hold a refundable room in El Portal as a fallback."
- Rain "some" or "high": "Rain risk <level>: about <storm_temp_c> C at snow level, <versions_too_warm> of
  <rain_risk.counted> versions too warm for snow on the floor. Storms this warm gave real snow about 1 time in 3."
- When one is low and the other is not, say the low one in three words ("Rain risk low.").

**LONG SPELL** (only when `long_spell.fires` is exactly true): on FLY TOMORROW and POSSIBLE: "A long snowy spell is
building: the stay could run past <stay_through>."

**LATE SEASON** (only when `late_season` is present): "Late season: fresh snow is usually gone by the next morning.
Be on the spot at first light."

**MARCH BOOKINGS** (only when `read` is 24 Feb 2027 or earlier, and only on FLY TOMORROW): "Your March bookings
(lodge 3-7 Mar, flight, Jeep) move for free only until Wed 24 Feb."

## The kinds of message

### Quiet: verdict none, WATCHING or UNDER THE BAR (and no quiet-day note)
Exactly: "No storm worth chasing in the forecast. (Both forecasts read.)" When a half-read line leads, drop the
bracket. If an earlier row from yesterday or the day before was a HEADS-UP and no HEADS-UP or higher stands today,
say instead: "The heads-up for snow starting <that storm_starts> has faded. If you booked the flight, cancel it for
credit, and release the car."

### Quiet-day note (limit 90 words)
A quiet verdict where `long_spell.fires` is true or `nbm_own_fly_tomorrow` is true. Skip the note, and write the plain
quiet line, if yesterday's earlier row had the same flag true (already told), or if tomorrow falls in a period the
task says he is away.
- "No fly call today, but worth knowing:"
- if long spell: "A long snowy spell is building: <long_spell.american.versions> of <counted> American versions give
  8 in or more over the next 7 days, and tomorrow (<date>) is the last dry day. Stays for spells like this ran about
  8 days, up to 14, before a clear morning."
- if blend: "The Weather Service blend shows about <nbm.storm.total> in on the valley floor: tomorrow dry, snow from
  <nbm.storm.starts>, clear around <nbm.storm.clear_likely>. Its readings of this size paid <about 6 times in 10 when
  nbm_own_fly_size is "5 in+" / a bit over half the time when "3 in+">."
- "Going on this would mean flying tomorrow (<date>). Information, not a call: your choice."

### FLY TOMORROW (limit 190 words)
1. "Storm watch: FLY TOMORROW (<fly_on>)."
2. Warnings, each on its own line, only those present:
   - `timing_conflict`: "Warning: the other forecast has snow or rain on your travel day."
   - `temperature_edge`: "Warning: near the rain / snow line. 1 C warmer and only <x> of <y> versions would call it."
   - `short_run`: "Warning: too few versions arrived for a sure count. Ask Claude for a re-read later this morning."
   - `source` is ecmwf and `other_forecast.level` is not FLY TOMORROW or POSSIBLE: "Warning: this call comes from the
     European forecast alone, which has no track record. Treat it as a possible, not a sure call."
3. "Do now: get on a flight to Fresno tomorrow. Book the valley room from tomorrow night through the night of
   <stay_through>. Pick up the AWD with chains."
4. WHEN
5. COUNTS
6. "Snow: about <storm_snow_in> in on this reading, which runs low." then BLEND
7. "Odds: about 8 in 10 for calls like this (8 of 8 in a small record), about 7 in 10 counting park closures."
8. RISKS
9. LONG SPELL, LATE SEASON, MARCH BOOKINGS (those that apply)
10. "Enter by Highway 140. An afternoon read follows after 3:45 PM Eastern, as information only."

### POSSIBLE (limit 170 words)
1. "Storm watch: possible storm. Below your bar: your call."
2. Warnings as for FLY TOMORROW. For `short_run` use instead: "Enough versions agree for a fly call among those that
   arrived, but too few arrived. Ask Claude for a re-read later this morning."
3. "If you go: fly to Fresno tomorrow (<tomorrow's date>), valley room from tomorrow night through the night of
   <stay_through>, AWD with chains."
4. WHEN
5. COUNTS
6. BLEND
7. "Odds: about 1 in 4 with the park open."
8. RISKS
9. LONG SPELL, LATE SEASON (those that apply)
10. If an earlier row in the last 8 days was a HEADS-UP for this storm: "If you pass: keep the flight and car one more
    day in case tomorrow firms up, then cancel." Otherwise: "If you pass: nothing to cancel. Tomorrow's read may firm up."
11. "An afternoon read follows after 3:45 PM Eastern."

### HEADS-UP (limit 170 words)
New, or its `storm_starts` differs from yesterday's row. If the same as yesterday, the whole message is:
"No change: still a heads-up for snow starting <storm_starts>." If only the fly day moved, say the new day and
"move the flight to it".
1. "Storm watch: heads-up. Snow looks set to start <storm_starts>."
2. "The fly-or-not call would come on the morning of <decision_morning>, to fly <fly_on>. Clear morning around
   <clear_day_most_likely>; a stay of about <days from fly_on to fly_home_from> days."
3. If `other_forecast.would_fly_on` is present and earlier than `fly_on`: "The <other> forecast starts the snow
   earlier (<other_forecast.storm_starts>), which would mean flying <would_fly_on>. Book for the earlier day: a
   flight is easier to move later than earlier." Then use the earlier day as the flight day in line 4.
4. "Do now: (1) book a flight to Fresno for <flight day> on a fare you can cancel for credit (main cabin, not basic
   economy); (2) hold a refundable AWD at Fresno with chains from that day; (3) look at valley rooms from that night
   but do not book yet; (4) tell your boss one may be building."
5. COUNTS (no BAR)
6. BLEND
7. RISKS
8. "About half of these go on to a fly call."
9. LATE SEASON if it applies

### LATE, with `fly_today` (limit 170 words)
1. "Storm watch: late, but a flight TODAY still gets you in."
2. Grade: `fly_today.grade` "strong": "Strength: 9 in 10 versions agree, the same as a fly call, one day late."
   "possible": "Strength: a possible-grade bet, below your bar."
3. "The snow starts tomorrow (<storm_starts>). In the record a flight today was at the gate before any snow every
   time, but snow came later that day 7 times in 10: be at the gate by late morning."
4. "If you go: fly to Fresno today, sleep in Fresno, Mariposa or El Portal, enter by Highway 140 tomorrow morning,
   valley room from tomorrow night through the night of <stay_through>, AWD with chains. Check the park and
   Highway 140 are open before driving up."
5. "Clear morning most likely <clear_day_most_likely> (could be <the other clear day>)."
6. COUNTS (no BAR)
7. BLEND
8. "Odds: the prize followed about 3 times in 4 across strong and possible bets together (a small record; closures
   not counted)." For grade "possible" add: "Expect less for a bet at this strength."
9. RISKS
10. `early_weather` present: "Tomorrow's weather is forecast as only <rain / a dusting>; the real snow starts
    <real_snow_starts>."
11. LATE SEASON if it applies
12. "An option, not a call: your choice."

### LATE, with `early_weather` and no `fly_today` (limit 150 words)
1. "Storm watch: late, but only by <rain / a dusting>. The real snow starts <real_snow_starts>."
2. `would_be_if_it_did_not_count` "strong": "Without that light weather this would be a fly call."
   "possible": "Without it this would be a possible storm."
3. `late_only_by` rain: "Flying tomorrow means driving in through rain, not snow: a forecast of rain alone never
   came with an inch of snow on the valley floor in the record." dusting: "Flying tomorrow means driving in through
   a forecast dusting, which turned into an inch or more about 1 time in 12."
4. "If you go: fly to Fresno tomorrow (<fly_tomorrow_arrives>), valley room from tomorrow night through the night of
   <stay_through>, AWD with chains."
5. "Clear morning most likely <clear_day_most_likely> (could be <the other clear day>)."
6. COUNTS (no BAR)
7. BLEND
8. RISKS
9. "Counting mornings like this as on time has a thin record: it added one prize in ten winters, and two misses in
   four on a longer record. Information, not a call: your choice."

### LATE, storm under way (no `fly_today`, no `early_weather`) (limit 45 words)
"A storm is under way in Yosemite Valley: <calling> of <counted> versions call a clear day with 5 in or more around
<clear_day_most_likely>. Too late to get in ahead of it: nothing to do." If an earlier row in the last 8 days was a
HEADS-UP for this storm add: "If you booked the flight, cancel it for credit, and release the car." No BLEND line.
If `calls` also holds a HEADS-UP for a later storm, give that heads-up after it, in the HEADS-UP form.

### TRACKING (limit 120 words)
A FLY TOMORROW or POSSIBLE went out in the last days (`earlier_call`); he may be travelling or there. Never say
"late" or "no storm".
1. The aim day = `tracking.first_dry_day_after_snow.<source of the earlier call>.day` (the other source if that one
   is absent). If it equals `earlier_call.clear_day`: "Storm watch: on track." Otherwise: "Storm watch: the clear
   morning has moved to <aim day> (it was <earlier_call.clear_day>)."
2. "Aim at <aim day>: <versions_dry> of <counted> <American / European> versions have it dry; the other forecast
   <versions_dry> of <counted>."
3. Stay: the later of `earlier_call.stay_through` and the aim day. If that is later than `earlier_call.stay_through`:
   "Extend the room through <that day>." Otherwise: "Stay through <earlier_call.stay_through>, as planned."
4. BLEND
5. Closure risk, in the RISKS form (no rain line)
6. LATE SEASON if it applies
7. If `forecast_level_today` is none or WATCHING and `tracking.first_dry_day_after_snow` is null: replace lines 1-3
   with "Today's forecast no longer shows the storm you were called for." and one sentence on what it shows instead.

## While he is away

The task names any period he cannot travel. When the day he would fly (`fly_on`, or today for fly-today, or tomorrow
for an early-weather late or a quiet-day note) falls in it, the whole message is one line: "A storm with a clear
morning after it looks likely in Yosemite Valley around <clear_day_most_likely>, while you are away. Nothing to do."
(for a quiet-day note: the plain quiet line instead).

## End of season

When `season_over` is true, add as the last line: "The storm season is over: this watch should be switched off."
