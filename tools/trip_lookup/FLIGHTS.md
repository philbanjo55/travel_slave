# Flight list for a fly call: the recipe (settled with Phil 25 Dec 2026)

A Claude session runs this with the Expedia connector (`search_flights`). It cannot run from a script: the connector is
only callable from a session. Worked examples and the proof: `docs/tests/flight_examples_2026-12-25.md`.

## Phil's rules
- ALL flights, proven per list, never assumed.
- "All" = one connection, lands the same calendar day, layover 4 hours or less (Phil, 25 Dec: "Sounds good").
- Sorted by ARRIVAL time (in Fresno outbound, at the home airport on the way back), ties by departure.
- DCA list first, then Dulles. No nonstop exists DC to Fresno.
- The changeable fare's price is not needed. Show the lowest price and whether that fare can be changed.
- Booking stays with Phil.

## Privacy on every call
`query_text` a short generic phrase ("flights from DCA to Fresno"); `user_location` {"country": "US"}; `user_locale`
"en-US"; `adult_count` 1. Nothing about a person, a plan or a storm.

## Steps, per list (airport x direction x date)
1. One search per airline code AA, UA, AS, DL, WN: one-way, `filter_nearby_airport` true, `number_of_stops` 1, `limit` 50.
   The tool never returns more than 20 whatever the limit.
2. For each airline that returned n > 0, ask again at `offset` n until the tool says all results were returned. A short
   first page is NOT proof: United has returned 13, then 7 more.
3. Second run: one all-airline `number_of_stops` 1 search with `sort_type` DURATION; per-airline DURATION searches for
   any airline not fully confirmed by it. The sets (airline, departure, arrival) must match.
4. Cross-check: one unfiltered search; every one-stop same-day option in it must already be in the merged list.
5. Keep rows with exactly two legs, same-day arrival, layover <= 4 h. Drop three-leg through-flights (the tool calls
   them "1 stop", or even "Nonstop" with one flight number). Where a row has two prices keep the lower.
6. Sort by arrival, then departure. DCA first.
7. Verdict per list: "proven complete" only when every airline is under 20 with the all-returned text and both runs
   match. Otherwise "not proven: <airline>, why", and say what the extra pages held.

About 50 searches and 3 to 5 minutes for a round trip (four lists); run the per-airline searches in parallel.

## Known limits (say them, do not paper over them)
- United home from Fresno to Dulles sits at the 20 cap: that list was not provable on either test date; the overflow
  was $587+ long-layover fares. `price_min`, `filter_basic_economy` and `number_of_stops` 0 give no way to split it.
- One fare per flight, always the lowest class. Nothing is ever marked refundable; credit on cancel is not stated.
- `seats_left` is not a real count (0 on every United flight on sale): leave it out.
- No booking link or offer id per flight; times are strings with a narrow no-break space; legs carry no times.
- Short notice (next day): Alaska had no one-stop outbound, prices 1.5 to 5 times the January ones, and about half the
  rows were only sold as a changeable fare.
