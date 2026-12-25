# Fly-call lookups: live proof run, 25 Dec 2026 (Y64)

Phil: "You need to prove to me all 3 pillars of the execution plan you can handle 100 percent. Flight. Rental car via
turo (with snow chains). The lodge booking." Run live from a cloud session, about 3:45 to 4:30 PM ET. Lookups only:
booking stays with Phil.

Test case A: fly Tue 12 Jan 2027, back Sun 17 Jan. Test case B: fly tomorrow (Sat 26 Dec 2026).

## 1. Flights: works
Expedia connector, DCA only (`filter_nearby_airport`), 1 traveller.
- A, round trip: Alaska 10:59 AM -> 6:08 PM via San Diego, $404 (Saver). United 4:10 PM -> 9:00 PM via Denver, $432.
  American 7:00 AM -> 12:14 PM via Phoenix and 11:55 AM -> 5:29 PM via Dallas, $432. Returns shown per option.
- B, one way tomorrow: United 4:01 PM -> 8:57 PM via Denver $324; American 7:10 AM -> 12:31 PM via Dallas $381 (three
  more American options).
- Limits: every fare returned is the lowest class (Saver / Basic Economy, no changes); the changeable fare's price is
  not in the feed. The airlines' own sites cannot be read from a cloud session. No nonstop exists DC to Fresno.

## 2. Car, the Turo host: works for which cars are free and the totals; chains cannot be checked online
`tools/trip_lookup/turo_host.js` (her public page, read in the cloud browser), airport pickup.
- A, pickup 1 PM, return 10 AM: 12 cars free, among them her AWD / 4WD ones: Ram 1500 ($354 total, two of them), Mazda
  CX-9, two Jeep Compass. The Jeep Wrangler is not in the list for these dates.
- Found: her page answers "No cars available" when the HOURS are outside what she accepts, though the cars are free:
  return 5:00 / 6:00 / 6:30 AM and 10:30 PM gave none, 7:00 AM and 10:00 AM gave 12; pickup 6 AM, 1 PM, 6:30 PM, 9:30 PM
  gave 12, 11 PM gave none. Fixed the same day: with no cars the script asks again at 10 AM both ends and says which
  it was. Matters for the early flights home (5:00 to 6:15 AM departures need a return before 7 AM).
- The Turo connector also works (60 AWD cars at the airport for case A, her CX-9, Compasses and Rams among them), but
  it cannot be limited to one host.
- Chains: NOT verifiable from here. Her listing pages sit behind a bot check (not worked around), and neither her host
  page nor the connector carries Extras. What is known is Phil's own word that her cars come with chains.

## 3. The Lodge: partly
- A: Expedia shows Yosemite Valley Lodge, 5 nights, $480 a night, $2,402 with taxes and fees. Booking.com: no rooms.
- B (tomorrow, 4 nights): Expedia returns no Yosemite Valley Lodge row at all.
- Limit: Expedia and Booking.com hold an allotment only. An empty answer does not mean the Lodge is full, and a price
  there is not the Lodge's own price. travelyosemite.com refuses the cloud browser.

## What would close the gaps
- Lodge: reading travelyosemite.com needs a browser on Phil's own computer (no computer is shared with cloud sessions
  today: Claude desktop app, Settings, Claude Code, Remote Control).
- Chains: a one-time answer from the host, written into the notes.

## After the run (Phil, 25 Dec)
"The chains are additional options I had to pay extra." So chains are a paid Extra chosen at booking on her cars. Extras and their prices show only on each car's listing page and at checkout, which a cloud session cannot open (bot check). The email line becomes: "Chains: a paid Extra, add it when you book." Open with the host: whether every AWD / 4WD car of hers offers it and the price; returns before 7 AM; pickups after 10 PM.

## Flights, looked at closely (Phil, 25 Dec: "Are you getting all avail flights for a day ... the refundable/credit back flight price? ... sorting them by time? ... All airlines? Dca and IAD right")
About 46 read-only searches, one-way DCA / IAD to Fresno, Tue 12 Jan 2027 (and 26 Dec). My first verdict ("works") was too generous.
- **All flights of the day: NO.** Every search is capped at 20 options (limit 50 returns 20; the next page says all results were returned). The 20 are not a stable set (two identical calls differed in 4 of 20) and not the cheapest 20 (the unfiltered Dulles list left out three United one-stops at the lowest price). Slicing by airline and stops surfaced 97 distinct DCA itineraries and 64 from Dulles.
- **Way round it for the flights that matter:** search each airline code separately with one stop, from each airport. United and Delta came back under the cap that way; the Dulles one-stop search returned 19 (under the cap, so probably complete).
- **Airlines:** American, United, Alaska, Delta and Southwest all exist in the feed, but Delta from DCA and some United from Dulles only appear when searched by airline code. Southwest: two-stop only from DCA, none from Dulles. Frontier: none. No mixed-airline itineraries.
- **Changeable / credit fare: NOT AVAILABLE.** One fare per itinerary, always the lowest (Basic Economy, Saver, Basic, Delta Main Basic). `filter_basic_economy` did nothing in 9 paired searches; `price_min` was ignored. Nothing is ever marked refundable. Change rules the feed does give: American / United Basic, Alaska Saver, Southwest Basic = no changes; Delta Main Basic = change for a $99 fee. Whether a cancellation gives a credit is not stated.
- **Sorting:** the tool sorts by price or duration only; every option carries exact departure and arrival times, so the caller sorts by time.
- **Next day (26 Dec):** same behaviour.
- **Odd fields:** seats_left is 0 on every United option (not a real count); one Alaska flight appeared twice at two prices; United "1 stop" through-flights have three legs; no booking link or offer id per option.
- One-stop options seen for 12 Jan, lowest fare: from DCA 05:00, 07:00, 10:01, 10:25, 10:59 (Alaska), 11:55, 13:45, 15:30 (American) and 16:10 (United), mostly $228; from Dulles 06:00, 08:15, 09:27, 09:49, 12:35 (two), 12:43, 12:45, 14:11, 16:15 (two) on United, 07:00 American, 07:05 Delta, mostly $228.

## The host's answers (Turo message, 25 Dec 2026, 4:34 PM her time, sent by Phil)
- Chains: all her vehicles have chains that can be rented with them.
- The 4Runner has left the fleet; the listing is still up; a booking would be cancelled. The lookup now leaves it out.
- Return: any time that suits (lockboxes). Pickup: the car is parked at the airport, take it when you land.
- So the "No cars available" her page shows for a return before 7 AM or a pickup after 10 PM is the page, not her. Not yet tested: whether Turo's checkout accepts those hours. The lookup re-checks at daytime hours and says to book the nearest accepted hour and tell her the real time.
- Still not visible from here: the chains price.

## Car list, settled (Phil, 25 Dec: "25 for chains. Just sort 4dw, then awd, by price. Whoever works best in snow you know")
Test 12 Jan 1 PM to 17 Jan 10 AM, airport pickup, totals as her page shows them:

| Drive | Car | Total | Trips |
|---|---|---|---|
| 4WD | 2023 Ram 1500 | $354 | 156 |
| 4WD | 2023 Ram 1500 | $361 | 143 |
| AWD | 2022 Mazda CX-9 | $237 | 73 |
| AWD | 2022 Jeep Compass | $241 | 199 |
| AWD | 2022 Jeep Compass | $241 | 180 |

Seven two-wheel-drive cars left out; the Wrangler was not free those dates; the 4Runner is never listed. Chains $25, added at booking. All five carry Turo's all-wheel-drive badge (same trip counts in the Turo search filtered to all-wheel drive). Turo has one badge for 4WD and AWD: the split is by model.

## The Lodge: other routes looked at (Phil, 25 Dec: "Find other ways to see open rooms there, like what about via Google search API or something?")
- **The Lodge's own booking engine** (the address its page links to, on ahlsmsworld.com): a plain request gets an empty reply and the cloud browser gets 502 "upstream request failed". It does not answer cloud machines. Not worked around. The marketing page on travelyosemite.com itself loads but holds no availability.
- **Google:** no public Google Hotels lookup API exists (Google's hotel API is for hotels to send their prices in). Third-party services (SerpApi and others) sell Google Hotels results, including a per-property price calendar: paid, needs a key, and they work by scraping Google. Not tried.
- **Booking.com connector:** the Lodge is listed there, but the room search returned no rooms for 12-17 Jan and for 26-30 Dec.
- **Expedia, valley-only search** (destination Yosemite Valley, 5 mile radius, nearest first): for 26-30 Dec it returned only Curry Village ($120 a night, $545 for 4 nights), no Lodge. A clean way to list every in-valley place Expedia can sell (Lodge, Curry Village, the Ahwahnee) in one call.
- **Connectors not yet connected** that might add the Lodge's direct rate: DirectBooker (a "lowest direct rate" lookup) and Tripadvisor (compares booking sites). Whether either covers the Lodge is unknown until tried.
- **A browser on Phil's own computer**: the only route sure to reach the Lodge's own engine.

## The Lodge: the two new connectors, tested (Phil connected DirectBooker and Tripadvisor, 25 Dec evening)
- **DirectBooker:** finds the Lodge, Curry Village and the Ahwahnee by name (exact match), but returns "no rate found" for all three on every date tried (12-17 Jan, 26-30 Dec, 8-10 Mar). The park's operator does not give it prices. Dead end.
- **Tripadvisor:** finds the Lodge (id 119523). 12-17 Jan: lowest price $1,831 for the 5 nights before taxes (range to $2,378), from its partner booking sites; it does not name which site. 26-30 Dec (tomorrow): no price at all, same as Expedia. One of three calls timed out and needed a retry.
- So for the January test, Tripadvisor ($1,831 before taxes) and Expedia ($2,402 with taxes and fees) both show rooms; for tomorrow neither does. Both are booking-site allotments. Nothing reachable from a cloud session reads the Lodge's own inventory.

## The Lodge: pushed further (Phil, 25 Dec: "There's absolutely no way or other site there has to be")
- The Lodge's booking engine was tried three honest ways the same evening: a plain request (TLS completes with the operator's own certificate, then the server closes with no reply), the cloud browser (502), and the platform's web fetcher from another network (503 twice, no bot-check page). Either the engine was down that evening or it does not answer machines; not told apart yet. To tell: Phil opens the Lodge's booking page on his phone; retry from here another day.
- No alert or tracker service exists for Yosemite lodging (extended search): the trackers found (CamperWatch, Camp Alert Pro, Campsite Notifier) watch campgrounds on Recreation.gov only. nationalparkreservations.com is a request form, not an availability check.
- The Lodge's rooms live in one system (the operator's engine). Expedia, Booking.com and Tripadvisor's partners resell an allotment.

Phil, same evening: the Lodge's booking page loads on his phone. So the engine refuses machines; it is not an outage. Not worked around. Next idea: a one-tap link in the email that opens the Lodge's own search for the trip dates on his phone (needs the address of one results page from him to learn the format).

## nationalparkreservations.com (Phil sent the link, 25 Dec; host allowed the same evening)
The booking page loads from here. It is a five-step reservation REQUEST form run by a third-party company, not the Lodge. Its own words on step 1: "This form is a reservation request. It should not be used to check availability. To check availability call ...". No availability calendar, no rates by date, no data address behind it. Not a source of open rooms.

## The one-tap link idea: not possible (25 Dec)
Phil pasted the address his phone lands on after a date search: `.../Yosemite/Plan-Your-Trip/Accommodation-Search/Results`, with no dates in it. The Lodge site's own booking script (`travelyosemite.com/blocks/booking/booking.js`, readable from here) says why: the dates go to the booking engine in a hidden POST form (fields `ArrivalDate`, `DepartureDate` as YYYY-MM-DD, `Adults`, `Children`) together with a Google reCAPTCHA Enterprise token. So no plain link can carry dates, and the engine's refusal of machines is a deliberate bot check (not worked around). Best link: the Lodge's own page with its booking box (`https://www.travelyosemite.com/stay/yosemite-valley-lodge`), with the dates to pick written beside it.
