#!/usr/bin/env python3
"""A fire drill for the storm watch: a practice FLY TOMORROW, built for today's date from a made-up strong storm
(29 of 31 American and 44 of 50 European versions, snow from the day after tomorrow), run through the real watcher
code and the real message builder. It reads no forecast, writes nothing, and every message it makes says it is a drill.
  python3 drill.py      -> one JSON object {message, email, subject, kind}, like message.py"""
import json, datetime as dt
import test_synth_lib as H
from test_synth_lib import rows, host
import message as M

def main():
    today = str((dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).date())
    S = dict(snow_days=(2, 3, 4), mm=30.0)
    o, v, c = H.run(today, gefs=host({today: rows('gefs', [(29, S), (2, {})])}), ecmwf=host({today: rows('ecmwf', [(44, S), (6, {})], first=1)}))
    m = M.build(o, [], 'open', '', None)
    text = ("DRILL, NOT A REAL CALL. This is a practice message: there is no storm, and nothing to book.\n\n" + m['message']
            + "\n\nEnd of drill. Book nothing. If you got this on your phone and by email, the alert path works.")
    print(json.dumps(dict(message=text, email=True, subject='Storm watch DRILL (not real): ' + m['subject'].split(': ', 1)[1], kind='drill'), indent=1))

if __name__ == '__main__':
    main()
