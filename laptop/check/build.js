// Bundles laptop/check/page.tsx with the same swaps as the laptop build, into the folder given.
// node laptop/check/build.js <out dir>
const path = require('path'); const fs = require('fs');
const Metro = require('metro');
(async () => {
  const root = path.resolve(__dirname, '..', '..');
  const out = path.resolve(process.argv[2] || path.join(__dirname, 'out'));
  fs.mkdirSync(path.join(out, 'vendor'), { recursive: true });
  const config = await Metro.loadConfig({ config: path.join(root, 'laptop', 'metro.config.js'), cwd: root });
  await Metro.runBuild(config, { entry: path.join(root, 'laptop', 'check', 'page.tsx'), platform: 'web', dev: false, minify: false, out: path.join(out, 'check.js') });
  for (const f of ['maplibre-gl.js', 'maplibre-gl.css']) fs.copyFileSync(path.join(root, 'node_modules', 'maplibre-gl', 'dist', f), path.join(out, 'vendor', f));
  fs.copyFileSync(path.join(root, 'laptop', 'public', 'pf-sw.js'), path.join(out, 'pf-sw.js'));
  fs.writeFileSync(path.join(out, 'index.html'), '<!doctype html><html><head><meta charset="utf-8"><style>html,body,#root{height:100%;margin:0}#root{display:flex}</style></head><body><div id="root"></div><script src="/check.js"></script></body></html>');
  console.log('check page built in', out);
})().catch(e => { console.error(e); process.exit(1); });
