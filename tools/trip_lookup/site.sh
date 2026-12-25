#!/bin/bash
# The Lodge's OWN calendar (night by night: Open / Limited / No for Valley Lodge, the Ahwahnee, Curry Village), as last
# copied into private storage from the page a Claude with a browser on Phil's side makes (cloud machines cannot read the
# Lodge's reservations site). Usage: bash site.sh OUTFILE     Prints when it was read; never fails the run.
if curl -sS -m 30 -f -H 'apikey: placeholder' -H 'Authorization: Bearer placeholder' \
  "https://ohshrzlvvxyovcjmdajc.supabase.co/storage/v1/object/uploads/private/lodge_calendar.json" -o "$1" \
  && python3 -I -c "import sys,json; d=json.load(open(sys.argv[1])); print('lodge calendar: read', d.get('checked'), '-', len(d['nights']), 'nights')" "$1"; then exit 0; fi
rm -f "$1"; echo "lodge calendar: not read"; exit 0
