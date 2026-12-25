# Fly-call email with lookups: DRAFT for Phil's review (24 Dec 2026, Y64)

Not live. The storm watch's message is unchanged until Phil says yes. This shows what would be ADDED under a FLY TOMORROW
(or fly-today) message. Sample values are real lookups made 24 Dec for a made-up call "fly Tue 12 Jan, stay to Sun 17 Jan".

---
LOOKUPS (read 7:12 AM ET; prices move; you book)

Flights tomorrow, National first (all one stop; no nonstop exists):
- American  DCA 7:00 AM  -> Fresno 12:14 PM  (Phoenix, 59 min)   $228 basic economy
- American  DCA 11:55 AM -> 5:29 PM          (Dallas, 1 h 2 min)  $228
- Alaska    DCA 10:59 AM -> 6:08 PM          (San Diego, 2 h 44)  $189 saver
- United    DCA 4:10 PM  -> 9:00 PM          (Denver, 1 h)        $228
Dulles: United 6:00 AM -> 11:28 AM (San Francisco); 8:15 AM -> 1:06 PM (Denver); $228
Not shown: the main-cabin (changeable) price. Expedia's feed gave basic economy only.

Yosemite Valley Lodge, tomorrow night through Sat night (5 nights):
- Rooms showing on Expedia / Booking.com: from $228 a night, free to cancel until 7 days before
  [or] None showing on Expedia / Booking.com. That is their allotment only: check travelyosemite.com.

Car, your Turo host (airport pickup tomorrow to Sun):
- Your Jeep Wrangler: taken   [or: free, $___ total]
- Free: Mazda CX-9 $237 · Jeep Compass $241 (two) · Ram 1500 $350 / $358
- Order of the car list: 4WD first, then AWD, cheapest first inside each (you, 25 Dec 2026). Two-wheel-drive cars are not listed.
- Chains: every one of her cars can be rented with chains (her answer, 25 Dec 2026); a paid Extra, $25 when you last paid. Add it when you book.
- Hours: she said pickup and return work at any hour (car parked at the airport, lockbox). If Turo will not take your hour, book the nearest hour it accepts and message her the real time.
- Her 4Runner has left the fleet (the listing is still up): never book it, it would be cancelled.
---

## What each line rests on
| Line | Source | Known limit |
|---|---|---|
| Flights | Expedia connector | basic-economy prices only (its no-basic filter returned basic fares); airline sites refuse the cloud browser, so no direct-price check |
| Lodge | Expedia + Booking.com connectors | allotment only: for 3-7 Mar 2027 both show nothing while Phil holds a direct booking; the Lodge's own engine refuses the cloud browser |
| Car | her public Turo page read in the cloud browser (`tools/trip_lookup/turo_host.js`) | totals as her page shows them (before trip fees); chains are an Extra, not a filter |

## To switch it on (needs Phil's OK: it changes the morning task)
The scheduled storm task gets the three connectors and one extra step after the message is built, only on fly kinds:
run the lookups, append the block. If any lookup fails the message still goes out, with "(lookups could not be read)".
