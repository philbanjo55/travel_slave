#!/usr/bin/env python3
"""Formats the storm watch message for email: the SAME words, laid out (Phil, 25 Dec 2026: "formatted nicely, right now
it's just barf of text"). It never adds, drops or changes a word of the message: the text of the HTML, read top to
bottom, is the message (test_email_html.py checks every stored case).

  python3 email_html.py MSG.json        MSG.json = what message.py printed: {"message", "email", "subject", "kind"}
Prints {"subject", "body", "html", "email"}; "body" is the plain message, sent beside the HTML for mail apps without it.
If anything goes wrong it prints the plain message with "html": null, so the email still goes out as plain text."""
import sys, json, re, html as H

# banner colour and short tag per kind of message; the tag is decoration above the headline, not part of the message
LOOK = {'fly': ('#1b7a43', 'Go'), 'late_fly_today': ('#b25a00', 'Your choice'), 'possible': ('#b07a00', 'Possible'),
        'fly_european_only': ('#b07a00', 'Not a call'), 'heads_up': ('#1f5fa8', 'Heads-up'), 'heads_up_moved': ('#1f5fa8', 'Heads-up'),
        'heads_up_no_change': ('#1f5fa8', 'Heads-up'), 'heads_up_faded': ('#5f6670', 'Stand down'), 'away': ('#5f6670', 'Away'),
        'in_valley': ('#1b7a43', 'In the valley'), 'drill': ('#7a3fb0', 'Drill')}
GREY = ('#5f6670', 'Storm watch'); RED = ('#a8261f', 'Check')
LABEL = re.compile(r"^([A-Z][A-Za-z0-9' \-]{1,34}?):\s")          # "Odds: ", "Closure risk WATCH: ", "Do now: " ...

def esc(s): return H.escape(s, quote=False)

def line_html(s):
    m = LABEL.match(s)
    if m and len(m.group(1).split()) <= 5:
        return f"<b>{esc(m.group(1))}:</b> {esc(s[m.end():])}"
    return esc(s)

def render(message, kind=None, subject=''):
    lines = message.split('\n')
    colour, tag = LOOK.get(kind or '', GREY)
    low = (subject + ' ' + lines[0]).lower()
    if kind is None or 'could not' in low or 'not an all-clear' in low: colour, tag = RED if ('could not' in low or 'not an all-clear' in low) else GREY
    head, rest = lines[0], lines[1:]
    P = "margin:0 0 10px 0;"
    out = [f'<div style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;font-size:16px;line-height:1.45;color:#1a1d21;max-width:600px;">',
           f'<div style="background:{colour};color:#ffffff;border-radius:10px;padding:14px 16px;margin:0 0 14px 0;">'
           f'<div style="font-size:12px;letter-spacing:1px;text-transform:uppercase;opacity:0.85;margin:0 0 4px 0;" aria-hidden="true">{esc(tag)}</div>'
           f'<div style="font-size:19px;font-weight:700;line-height:1.3;">{esc(head)}</div></div>']
    block = []                                    # lines of the current paragraph group
    def flush():
        if not block: return
        for s in block:
            if s.startswith('Do now:') or s.startswith('If you go:') or s.startswith('Warning:'):
                bg, bd = ('#fff4e0', '#e0a030') if s.startswith('Warning:') else ('#e9f5ee', '#1b7a43')
                out.append(f'<div style="background:{bg};border-left:4px solid {bd};border-radius:6px;padding:10px 12px;margin:0 0 12px 0;color:#1a1d21;">{line_html(s)}</div>')
            else:
                out.append(f'<p style="{P}">{line_html(s)}</p>')
        block.clear()
    for s in rest:
        if s.strip() == '':
            flush(); out.append('<div style="border-top:1px solid #d9dde2;margin:6px 0 14px 0;"></div>')
        else: block.append(s)
    flush()
    out.append('</div>')
    return '\n'.join(out)

def words(html_text):
    """the text of the HTML as a reader gets it: tags out, the decoration tag line out, whitespace folded"""
    t = re.sub(r'<div[^>]*aria-hidden="true"[^>]*>.*?</div>', ' ', html_text, flags=re.S)
    t = H.unescape(re.sub(r'<[^>]+>', ' ', t))
    return ' '.join(t.split())

def main():
    try:
        m = json.load(open(sys.argv[1]))
        msg = m['message']
        try:
            h = render(msg, m.get('kind'), m.get('subject') or '')
            if words(h) != ' '.join(msg.split()): h = None          # never send HTML whose words differ from the message
        except Exception:
            h = None
        print(json.dumps(dict(subject=m.get('subject'), body=msg, html=h, email=bool(m.get('email'))), indent=1))
    except Exception as e:
        print(json.dumps(dict(subject=None, body=None, html=None, email=False, error=f"{type(e).__name__}: {str(e)[:80]}"))); sys.exit(1)

if __name__ == '__main__':
    main()
