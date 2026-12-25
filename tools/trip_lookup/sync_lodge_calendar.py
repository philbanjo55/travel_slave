#!/usr/bin/env python3
"""Copies the Lodge's own calendar from Phil's availability page (a Claude Doc made by a Claude with a browser on his
side) into private storage, where the lookups task reads it (site.sh). Scheduled tasks cannot use the Claude Docs
connector, so a session that CAN read the doc runs this after each refresh of the page.

How: in a session with the Claude Docs connector, read the doc's content node (the page id is in CLAUDE.md), then:
  python3 sync_lodge_calendar.py --transcript "$(ls -t ~/.claude/projects/*/*.jsonl | head -1)" \
      --checked "Fri 25 Dec, 6:20 PM ET" --checked-date 2026-12-25 [--dry]
It finds the doc text in the session's own transcript (so nothing is retyped), reads the "Night by night" table
(columns Night, Valley Lodge, Ahwahnee, Curry Village; a row "Every night, <day> to <day>" covers each night in it),
prints the counts and uploads {"checked", "checked_date", "nights": {date: {lodge, ahwahnee, curry}}}."""
import sys, json, re, html, datetime as dt, urllib.request
a = sys.argv[1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
def find(o):
    if isinstance(o, str):          # the doc read's own answer: a JSON text whose data.xml holds the doc (not a command that merely mentions it)
        return o if (o.lstrip().startswith('{') and '"xml"' in o[:300] and 'Night by night' in o and '<row id=' in o) else None
    for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else ()):
        r = find(v)
        if r: return r
def doc_xml(path):
    last = None
    for line in open(path, errors='ignore'):
        if 'Night by night' not in line or 'row id=' not in line: continue       # ('<' may be escaped in the raw line)
        try: s = find(json.loads(line))
        except Exception: continue
        if not s: continue
        try: last = json.loads(s[:s.rindex('}') + 1])['data']['xml']
        except Exception:
            i = s.find('<doc node='); last = s[i:s.find('</doc>', i) + 6].replace('\\"', '"')
    return last                                              # the newest read in the transcript
MON = dict(Jan=1, Feb=2, Mar=3, Apr=4, May=5, Jun=6, Jul=7, Aug=8, Sep=9, Oct=10, Nov=11, Dec=12)
def main():
    cd = dt.date.fromisoformat(opt('--checked-date'))
    def D(s):
        m = re.search(r'(' + '|'.join(MON) + r') (\d+)', s); mo = MON[m.group(1)]; y = cd.year + (1 if mo < cd.month - 1 else 0)
        return dt.date(y, mo, int(m.group(2)))
    xml = doc_xml(opt('--transcript'))
    if not xml: sys.exit('the doc text was not found in the transcript: read its content node first')
    cells = lambda r: [html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<cell .*?</cell>', r, flags=re.S)]
    tabs = [[cells(r) for r in re.findall(r'<row .*?</row>', t, flags=re.S)] for t in re.findall(r'<table .*?</table>', xml, flags=re.S)]
    night = [t for t in tabs if t and t[0][:4] == ['Night', 'Valley Lodge', 'Ahwahnee', 'Curry Village']]
    if not night: sys.exit('no "Night by night" table with the columns Night / Valley Lodge / Ahwahnee / Curry Village')
    nights = {}
    for r in night[0][1:]:
        v = dict(lodge=r[1], ahwahnee=r[2], curry=r[3])
        if any(x not in ('Open', 'Limited', 'No') for x in v.values()): sys.exit(f'unexpected word in row {r}')
        if r[0].startswith('Every night'):
            x, y = re.findall(r'(?:' + '|'.join(MON) + r') \d+', r[0]); d = D(x)
            while d <= D(y): nights[str(d)] = v; d += dt.timedelta(days=1)
        else: nights[str(D(r[0]))] = v
    out = dict(source="the Lodge's own reservations site, read through a browser on Phil's side", checked=opt('--checked'), checked_date=str(cd), nights=nights)
    print(len(nights), 'nights', min(nights), 'to', max(nights), {k: sum(1 for v in nights.values() if v[k] != 'No') for k in ('lodge', 'ahwahnee', 'curry')}, 'open')
    if '--dry' in a: return
    req = urllib.request.Request('https://ohshrzlvvxyovcjmdajc.supabase.co/storage/v1/object/uploads/private/lodge_calendar.json', data=json.dumps(out).encode(), method='POST',
                                 headers={'apikey': 'placeholder', 'Authorization': 'Bearer placeholder', 'x-upsert': 'true', 'Content-Type': 'application/json'})
    print('uploaded:', urllib.request.urlopen(req, timeout=40).status)
main()
