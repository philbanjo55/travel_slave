#!/usr/bin/env python3
"""email_html.py never changes the message: for every stored message case, the words of the HTML are the message.
  python3 test_email_html.py DIR      DIR = a folder made by `python3 test_message.py --dump DIR`  (exit 1 on failure)"""
import sys, os, glob, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import email_html as E, message as M
import datetime as dt
D = dt.date.fromisoformat
n = bad = 0
for f in sorted(glob.glob(os.path.join(sys.argv[1], 'cases', '*.json'))):
    c = json.load(open(f)); aw = c.get('away'); away = (D(aw[0]), D(aw[1])) if aw else None
    try: m = M.build(c['out'], c['earlier_rows'], c['park'], c.get('park_text') or '', away)
    except Exception: continue
    n += 1
    h = E.render(m['message'], m.get('kind'), m.get('subject') or '')
    same = E.words(h) == ' '.join(m['message'].split())
    tags = len(re.findall(r'<div', h)) == len(re.findall(r'</div>', h)) and len(re.findall(r'<p ', h)) == len(re.findall(r'</p>', h))
    if not (same and tags and '<script' not in h and 'http' not in h.replace(m['message'], '')):
        bad += 1; print('FAIL', os.path.basename(f), 'words same' if same else 'WORDS DIFFER', 'tags ok' if tags else 'TAGS UNBALANCED')
for msg in ("Storm watch could not read the forecast today (the forecast files were late). This is not an all-clear. Ask Claude to run the storm watch.",
            "A & B < C > D: odd characters \"quoted\"\n\nSecond part: x\nDo now: y & z"):
    n += 1; h = E.render(msg, None, 'Storm watch: could not read the forecast today')
    if E.words(h) != ' '.join(msg.split()): bad += 1; print('FAIL plain case', msg[:40])
print(f"{n} messages, {bad} failed")
sys.exit(1 if bad else 0)
