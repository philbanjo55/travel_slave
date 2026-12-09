// Pure test of src/services/terrain.ts: snow looks (color_alts) and the region / fine-box lists asked again on a miss
// (9 Dec 2026). The phone, the server and the saved files are stand-ins (nothing leaves this machine):
//   node tools/sun3d/snow_look_test.js       (needs esbuild: ESBUILD=<its package dir> when it is not in node_modules,
//                                             e.g. after `npx esbuild --version`: ESBUILD=$(ls -d ~/.npm/_npx/*/node_modules/esbuild | head -1))
const esbuild = require(process.env.ESBUILD || 'esbuild'), path = require('path'), fs = require('fs'), os = require('os');
const STUBS = `
  globalThis.__fs = {}; globalThis.__store = {}; globalThis.__srv = { terrain_regions: [], terrain_near_regions: [], terrain_detail_regions: [], terrain_detail_regions_v4: [], terrain_tree_tiles: [], terrain_range_regions: [], terrain_house_tiles: [] };
  globalThis.__calls = []; globalThis.__offline = false;`;
const stub = {
  'expo-file-system/legacy': `export const documentDirectory = '/doc/';
    export async function getInfoAsync(f) { const d = globalThis.__fs[f]; return d == null ? { exists: false } : { exists: true, size: d.length }; }
    export async function makeDirectoryAsync() {}
    export async function readAsStringAsync(f) { if (globalThis.__fs[f] == null) throw new Error('no file'); return globalThis.__fs[f]; }
    export async function writeAsStringAsync(f, s) { globalThis.__fs[f] = s; }
    export async function deleteAsync(f) { delete globalThis.__fs[f]; }
    export async function moveAsync({ from, to }) { globalThis.__fs[to] = globalThis.__fs[from]; delete globalThis.__fs[from]; }
    export function createDownloadResumable(url, to) { return { downloadAsync: async () => { globalThis.__calls.push('dl ' + url.split('/').pop()); if (globalThis.__offline) throw new Error('offline'); globalThis.__fs[to] = 'x'.repeat(10); return { status: 200 }; } }; }`,
  '@react-native-async-storage/async-storage': `export default { getItem: async k => globalThis.__store[k] ?? null, setItem: async (k, v) => { globalThis.__store[k] = v; } };`,
  './supabase': `export const supabase = { from: t => ({ select: () => { globalThis.__calls.push('ask ' + t); return globalThis.__offline ? new Promise(() => {}) : Promise.resolve({ data: JSON.parse(JSON.stringify(globalThis.__srv[t])), error: null }); } }) };`,
  '../utils/variant': `export const PLANNER_ON = true;`,
  react: `export const useState = v => [v, () => {}]; export const useEffect = () => {};`,
};
(async () => {
  const out = path.join(os.tmpdir(), `snow_look_${process.pid}.js`);
  await esbuild.build({
    stdin: { contents: `${STUBS}\nexport * from './src/services/terrain';`, resolveDir: path.join(__dirname, '../..'), loader: 'ts' },
    bundle: true, platform: 'node', format: 'cjs', outfile: out, logLevel: 'error',
    plugins: [{ name: 'stubs', setup(b) {
      b.onResolve({ filter: /^(react|expo-file-system\/legacy|@react-native-async-storage\/async-storage|\.\/supabase|\.\.\/utils\/variant)$/ }, a => ({ path: a.path, namespace: 'stub' }));
      b.onLoad({ filter: /.*/, namespace: 'stub' }, a => ({ contents: stub[a.path], loader: 'js' }));
    } }],
  });
  const T = require(out); fs.unlinkSync(out);
  let fails = 0; const ok = (c, m) => { console.log(`${c ? 'PASS' : 'FAIL'} ${m}`); if (!c) fails++; };
  const box = (id, extra) => Object.assign({ id, north: 37.97, south: 37.5, west: -119.99, east: -119.23, n: 2048, width_m: 66908, depth_m: 52232, base_m: 0, step_m: 0.5, path: `${id}.png`, bytes: 100, ground: 'snow' }, extra);
  const alts = p => [{ key: 'deep', label: 'Deep snow', when: '7 Mar 2023', path: `${p}_snow.jpg`, bytes: 11 }, { key: 'none', label: 'No snow', when: '6 Mar 2026', path: `${p}.jpg`, bytes: 22 }];
  const yo = box('yosemite', { color_path: 'yo_snow.jpg', color_bytes: 11, color_alts: alts('yo') });
  const gt = box('grand_teton', { north: 44, south: 43.4, west: -111, east: -110.4, color_path: 'gt_winter.jpg', color_bytes: 33 });
  const near = { id: 'yo_vv', parent: 'yosemite', north: 37.742, south: 37.6875, west: -119.7005, east: -119.6115, n: 1152, base_m: 0, step_m: 0.5, path: 'yo_vv.png', bytes: 5, color_path: 'yo_vv_snow.jpg', color_bytes: 11, color_alts: alts('yo_vv') };
  __srv.terrain_regions = [gt];
  const tunnel = { lat: 37.71565, lng: -119.67675 }, elcap = { lat: 37.73385, lng: -119.6377 }, teton = { lat: 43.75, lng: -110.62 };

  // 1. regionFor: a region added on the server after the list was in memory is found without a restart
  ok((await T.regionFor(teton))?.id === 'grand_teton', 'Tetons found from the server list');
  ok((await T.regionFor(tunnel)) === null, 'Yosemite not there yet: null');
  __srv.terrain_regions = [gt, yo];
  const asks0 = __calls.filter(c => c === 'ask terrain_regions').length;
  ok((await T.regionFor(tunnel)) === null, 'asked a moment ago: no new server call within a minute');
  ok(__calls.filter(c => c === 'ask terrain_regions').length === asks0, '(no call made)');
  const realNow = Date.now; Date.now = () => realNow() + 61000;
  ok((await T.regionFor(tunnel))?.id === 'yosemite', 'a minute on: the server is asked again and the new region is found (the bug)');
  ok((await T.regionFor(teton))?.id === 'grand_teton', 'a hit needs no call');
  // offline: a miss does not hang past the call timeout (12 s) - checked by the timeout path, not waited here

  // 2. fine boxes: one added after the list was in memory
  __srv.terrain_near_regions = [];
  ok((await T.nearFor(yo, tunnel, elcap)) === null, 'no fine box yet');
  __srv.terrain_near_regions = [near];
  Date.now = () => realNow() + 200000;
  ok((await T.nearFor(yo, tunnel, elcap))?.id === 'yo_vv', 'a fine box added since is found on the next miss');
  ok((await T.nearForStop(yo, tunnel, elcap, [{ stand: tunnel, subject: elcap }, { stand: tunnel, subject: elcap }]))?.id === 'yo_vv', 'nearForStop finds it too');
  Date.now = realNow;

  // 3. snow looks
  await T.snowLooksReady();
  ok(JSON.stringify(T.regionColor(gt)) === JSON.stringify({ id: 'grand_teton_color', path: 'gt_winter.jpg', bytes: 33 }), 'a row without color_alts: color_path as before');
  ok(T.regionColor(yo).path === 'yo_snow.jpg' && T.regionColor(yo).id === 'yosemite_color', 'default look = the first (= color_path), old file name kept');
  const list = T.snowLooksOf([yo, near, null]);
  ok(list.map(a => a.key).join() === 'deep,none', 'looks merged by key in order');
  ok(T.snowLookOf('yosemite', list).key === 'deep', 'nothing chosen: the first look');
  let heard = null; const off = T.onSnowLook((id, k) => { heard = `${id}:${k}`; });
  T.setSnowLook('yosemite', 'none'); off();
  ok(heard === 'yosemite:none', 'the other panel hears the change');
  ok(JSON.stringify(__store) === JSON.stringify({ pf_snow_look: JSON.stringify({ yosemite: 'none' }) }), 'kept on the phone');
  ok(T.regionColor(yo).path === 'yo.jpg' && T.regionColor(yo).id === 'yosemite_color_none' && T.regionColor(yo).bytes === 22, 'chosen look: its own file');
  ok(T.nearColor(near).path === 'yo_vv.jpg', 'the boxes follow their parent region');
  ok(T.regionColor(gt).path === 'gt_winter.jpg', 'another region is unchanged');
  T.setSnowLook('yosemite', 'typ');
  ok(T.regionColor(yo).path === 'yo_snow.jpg', 'a key a row lacks: its first look');
  ok(T.snowLookShort(list[0]) === 'Deep' && T.snowLookShort(list[1]) === 'None' && T.snowLookShort({ key: 'typ', label: 'Typical early March', path: 'x' }) === 'Typical' && T.snowLookShort({ key: 'x1', label: 'Spring melt', path: 'x' }) === 'Spring', 'short words');
  ok(T.colorAlts({ color_alts: [{ key: 'a' }, null, { key: 'b', path: 'b.jpg' }] }).length === 1, 'bad entries left out');

  // 4. saved ahead: every look of a box is downloaded and counted (region + fine box + one area per extra look = 4)
  __calls.length = 0;
  T.saveTripTerrain('trip1', [{ v: tunnel, s: elcap }]);
  for (let i = 0; i < 200 && !(T.tripTerrainNow('trip1') && !T.tripTerrainNow('trip1').busy); i++) await new Promise(r => setTimeout(r, 5));
  const dls = __calls.filter(c => c.startsWith('dl ')).map(c => c.slice(3)).sort();
  ok(JSON.stringify(dls) === JSON.stringify(['yo.jpg', 'yo_snow.jpg', 'yo_vv.jpg', 'yo_vv.png', 'yo_vv_snow.jpg', 'yosemite.png'].sort()), `every look downloaded (${dls.join(', ')})`);
  const st = T.tripTerrainNow('trip1');
  ok(st && st.areas === 4 && st.saved === 4, `counted: ${T.tripTerrainLine(st)}`);
  // a Teton-only trip: exactly as before (region with its colour = 1 area)
  T.saveTripTerrain('trip2', [{ v: teton, s: teton }]);
  for (let i = 0; i < 200 && !(T.tripTerrainNow('trip2') && !T.tripTerrainNow('trip2').busy); i++) await new Promise(r => setTimeout(r, 5));
  ok(T.tripTerrainNow('trip2').areas === 1, `no looks: as before (${T.tripTerrainLine(T.tripTerrainNow('trip2'))})`);
  if (fails) { console.log(`${fails} FAILED`); process.exit(1); } console.log('all passed');
})();
