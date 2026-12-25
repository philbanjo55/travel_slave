#!/bin/bash
# The Turo host's free cars for a trip, 4WD first then AWD, into a file. The host id is private: it is read from private
# storage (the network adds the key) and never printed. Usage: bash car.sh OUT-DATE HOME-DATE OUTFILE
# Pickup 1 PM on the out date, return 10 AM on the home date (hours her page accepts; she takes any hour).
here="$(cd "$(dirname "$0")" && pwd)"
H=$(curl -sS -m 30 -H 'apikey: placeholder' -H 'Authorization: Bearer placeholder' \
  "https://ohshrzlvvxyovcjmdajc.supabase.co/storage/v1/object/uploads/private/trip_lookup.json" \
  | python3 -I -c "import sys,json; print(json.load(sys.stdin)['turo_host_id'])" 2>/dev/null)
if [ -z "$H" ]; then echo '{"error": "the host id could not be read from private storage"}' > "$3"; echo "car: host id not read"; exit 1; fi
if timeout 280 node "$here/turo_host.js" "$H" "$1T13:00" "$2T10:00" > "$3" 2>/dev/null && python3 -I -c "import sys,json; d=json.load(open(sys.argv[1])); print('car: %d free, %d listed' % (len(d.get('vehicles') or (d.get('daytime_check') or {}).get('vehicles') or []), len(d.get('snow_list') or [])))" "$3"; then exit 0; fi
echo '{"error": "her page could not be read"}' > "$3"; echo "car: page not read"; exit 1
