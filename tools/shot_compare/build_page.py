import json, os
D = json.load(open('data.json'))
HAVE = sorted(f[2:-4] for f in os.listdir('site') if f.startswith('r_') and f.endswith('.jpg'))
D['renders'] = HAVE
html = open('page.src.html').read().replace('/*DATA*/', 'const DATA = ' + json.dumps(D, separators=(',', ':')) + ';')
open('site/index.html', 'w').write(html)
print('index.html', len(html), 'renders', HAVE)
