import { useEffect, useState } from 'react';
import * as FileSystem from 'expo-file-system/legacy';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from './supabase';
import { PLANNER_ON } from '../utils/variant';

// Elevation files for the 3D sun view (TEST app). One file per area, listed in
// public.terrain_regions and kept in the public Storage bucket `terrain`. The
// file is downloaded once and saved on the phone, so the view works with no
// signal afterwards. Nothing here touches the trip or weather caches.
//
// Two levels: a region is the wide grid (about 30 m a point). Where shots are
// close to their subject (the Faroes), public.terrain_near_regions lists small
// fine boxes (4-7 m a point) inside a region; a shot whose stand spot sits in
// one gets that file too, and the page draws both.
//
// Third level (Grand Teton): public.terrain_detail_regions lists small boxes
// (about 500 m, 0.5-1 m a point) around a stand spot, made from a public laser
// survey: the highest return per cell, so trees and buildings are real shapes,
// plus a class mask (tree / building / water) for their colours. Two files a
// box. The page draws it inside the fine box, or the wide grid without one.
//
// Park-wide trees (Grand Teton, 13 Nov 2026): public.terrain_tree_tiles lists a coarse canopy layer from the same
// survey (7 m cells, tiles of ~5.5 km, one small file each): the page draws trees from it beyond the detail box and
// where there is none. A shot gets the tiles within TREE_RANGE_M of its stand spot. Sent with the foreground (after
// the plain view); none (no table yet, nothing saved) just means no trees farther off.
//
// Sharp range (Grand Teton, 14 Nov 2026): public.terrain_range_regions lists 2048 x 2048 grids at 5 m (10 km boxes,
// USGS 1 m lidar DEM) over the part of the mountains the shots look at; a shot gets the one around its subject
// (pickRange), sent first with the foreground; the page draws it between the wide grid and the fine box and reads the
// sun times from it. Park-wide buildings: public.terrain_house_tiles lists one small JSON file per ~5.5 km tile (walls
// and roofs from the same 2022 laser survey); a shot gets the tiles within HOUSE_RANGE_M. Drawn only, never in a sun
// time. None of either (no table yet, nothing saved) just means the view draws as before.
//
// Saved ahead (TEST app): whenever a trip's sun plan loads, saveTripTerrain
// fetches every file that trip's stand spots need, one at a time in the
// background, so a stop never opened at home still has its 3D view in the field.
//
// Snow looks (9 Dec 2026, Yosemite): a colour row (terrain_regions, terrain_near_regions, terrain_detail_regions_v4) may
// carry color_alts = [{key, label, when, path, bytes}, ...], other ground colours of the same box (a deep-snow day, a
// no-snow day...); the first is the default and equals color_path. The look is chosen per region (its id, the boxes'
// parent) and kept on the phone; a box without that key takes its first look, a row without color_alts its color_path,
// exactly as before. The range boxes have no colour.

// One ground colour of a box (color_alts)
export type ColorAlt = { key: string; label: string; when?: string | null; path: string; bytes?: number | null };
type Colored = { color_path?: string | null; color_bytes?: number | null; color_alts?: ColorAlt[] | null };

export type TerrainRegion = {
  id: string;
  north: number; south: number; west: number; east: number;
  n: number; width_m: number; depth_m: number; base_m: number; step_m: number;
  path: string; bytes: number | null; ground: 'snow' | 'green';
  // Grand Teton (13 Nov 2026, absent until its migration is applied): a winter colour file of the whole grid (JPEG,
  // a foreground file: sent after the plain view) and the credit line to show with it
  color_path?: string | null; color_bytes?: number | null; color_credit?: string | null;
  color_alts?: ColorAlt[] | null;   // other looks of the same colour (9 Dec 2026)
  // Waterfall ribbons (Yosemite, 10 Dec 2026, absent until its migration is applied): every named fall of the region as a
  // small JSON file (tools/sun3d/yosemite/falls_yo.py), drawn white in every view at any distance; never in a sun time
  falls_path?: string | null; falls_bytes?: number | null;
};

export type TerrainNear = {
  id: string; parent: string;
  north: number; south: number; west: number; east: number;
  n: number; base_m: number; step_m: number;
  path: string; bytes: number | null;
  // Faroes (absent until its migration is applied): an aerial photo of the box, for colour beyond the detail box
  color_path?: string | null; color_bytes?: number | null;
  color_alts?: ColorAlt[] | null;
};
export type TerrainDetail = {
  id: string; parent: string;
  north: number; south: number; west: number; east: number;
  n: number; base_m: number; step_m: number;
  path: string; bytes: number | null;
  mask_path: string | null; mask_bytes: number | null;
  // round 3 (absent until its migration is applied): the trees' own laser returns, and where the water is in the 6 km around
  trees_path?: string | null; trees_bytes?: number | null; trees_bins?: number | null; trees_bin_m?: number | null;
  water_path?: string | null; water_bytes?: number | null; water_n?: number | null;
  water_north?: number | null; water_south?: number | null; water_west?: number | null; water_east?: number | null;
  // Faroes (13 Nov 2026): an aerial photo of the box (JPEG) and its building outlines (JSON, heights guessed: drawn,
  // never in the sun times); width_m / depth_m = the box's size in the files' own metres
  color_path?: string | null; color_bytes?: number | null;
  color_alts?: ColorAlt[] | null;
  buildings_path?: string | null; buildings_bytes?: number | null;
  width_m?: number | null; depth_m?: number | null;
  // 1.5 km boxes (terrain_detail_regions_v4, 14 Nov 2026): buildings left out of the heights (drawn from terrain_house_tiles)
  bare?: boolean | null;
  // trees review (15 Nov 2026, absent until its migration is applied): the mask again with each tree cell's bare-in-winter
  // bit (8 + 2 x height / 0.4 m + 1 if bare), read by the tree styles A / B (TREE_STYLE)
  leaf_mask_path?: string | null; leaf_mask_bytes?: number | null;
  // low brush (Yosemite, Dec 2026, absent until its migration is applied): plants 0.5-2 m tall, one byte a cell
  // (tools/sun3d/yosemite/brush_yo.py), drawn with the trees, never in the sun times
  brush_path?: string | null; brush_bytes?: number | null; brush_count?: number | null;
};
export type TerrainTreeTile = {
  id: string; parent: string;
  north: number; south: number; west: number; east: number;
  n: number; step_m: number;          // n x n cells; a cell's value x step_m = the canopy's height over the ground (0 = no tree)
  lod?: number | null;                 // 0 every cell (~7 m); 1 two by two cells in one (~14 m: value = (trees - 1) x 64 + height / step_m)
  path: string; bytes: number | null;
  // trees review (15 Nov 2026, absent until its migration is applied): the same tile with 128 = bare in winter (lod 1:
  // 128 bare + (trees - 1) x 32 + height / step_m), read by the tree styles A / B
  leaf_path?: string | null; leaf_bytes?: number | null;
};
export type TerrainRange = {
  id: string; parent: string;
  north: number; south: number; west: number; east: number;
  n: number; base_m: number; step_m: number; cell_m?: number | null;
  path: string; bytes: number | null;
};
export type TerrainHouseTile = {
  id: string; parent: string;
  north: number; south: number; west: number; east: number;
  path: string; bytes: number | null; count?: number | null;
};
type Point = { lat: number; lng: number };
type Box = { north: number; south: number; west: number; east: number };

// How the 3D view draws the Teton trees (tools/sun3d/app_view.js 'Trees as trees'): 'dots' = the laser returns as points
// within 260 m (as on 14 Nov), 'shapes' = A (one solid tree outline per surveyed tree), 'cloud' = B (the same trees
// filled with soft dots). A and B read the bare-in-winter files (leaf_mask_path, leaf_path) and need no tree-returns file.
// Phil picks (trees review, 15 Nov 2026); until then the view stays as it was.
export const TREE_STYLE: 'dots' | 'shapes' | 'cloud' = 'shapes';
const PER_TREE = (TREE_STYLE as string) !== 'dots';

const FILES_URL = 'https://ohshrzlvvxyovcjmdajc.supabase.co/storage/v1/object/public/terrain/';
const DIR = `${FileSystem.documentDirectory}pf_cache/`;
const LIST_FILE = `${DIR}terrain_regions.json`;
const NEAR_FILE = `${DIR}terrain_near_regions.json`;
const DETAIL_FILE = `${DIR}terrain_detail_regions.json`;
const TREES_FILE = `${DIR}terrain_tree_tiles.json`;
const RANGE_FILE = `${DIR}terrain_range_regions.json`;
const RANGE_STOP_FILE = `${DIR}terrain_range_regions_stop.json`;
const HOUSES_FILE = `${DIR}terrain_house_tiles.json`;
// Park-wide buildings reach this far from the stand spot (the page's own HOUSE_RANGE): at 8 km a barn is a pixel or two at 135 mm
export const HOUSE_RANGE_M = 8000;
// How far the park-wide trees reach from the stand spot: the page's own range (tools/sun3d/app_view.js WIDE_RANGE).
// Within TREE_NEAR_M a tile comes at every cell (lod 0), farther off at two by two cells in one (lod 1): the page draws
// one tree for many cells out there anyway, and it is a third of the bytes to carry into the web view.
export const TREE_RANGE_M = 12000;
const TREE_NEAR_M = 3000;
const CALL_TIMEOUT_MS = 12000;
// A spot no saved list covers: the server is asked again (a box or region added since the list was saved, 9 Dec 2026),
// at most once a minute per list, so a spot with no terrain at all does not wait for the server every time.
const MISS_RETRY_MS = 60 * 1000;
const NEAR_MISS_WAIT_MS = 2500;   // a fine box is an extra: no longer than this for the server's answer

let regions: TerrainRegion[] | null = null;
let nears: TerrainNear[] | null = null;
let details: TerrainDetail[] | null = null;
let detailsAt = 0;   // when the server last answered the detail list (22 Nov 2026: a box added while the app ran never showed)
let treeTiles: TerrainTreeTile[] | null = null;
let rangeList: TerrainRange[] | null = null;
let houseList: TerrainHouseTile[] | null = null;
const data: Record<string, string> = {};
const inflight: Record<string, Promise<string | null> | undefined> = {};

async function ensureDir(): Promise<void> {
  const info = await FileSystem.getInfoAsync(DIR);
  if (!info.exists) await FileSystem.makeDirectoryAsync(DIR, { intermediates: true });
}

// The lists of areas (12 Nov 2026: saved copy first). With no signal the 3D view used to wait for the server to
// time out, once for each list (up to 24 s), before it looked at what the phone already had. Now a saved list is
// used at once and the server is asked behind it; its answer replaces the list in memory and on the phone for the
// next use. Only a phone with nothing saved waits for the server.
async function readList<T>(file: string): Promise<T[] | null> {
  try {
    const saved = JSON.parse(await FileSystem.readAsStringAsync(file));
    return Array.isArray(saved) && saved.length ? (saved as T[]) : null;
  } catch {
    return null;
  }
}

async function askList<T>(table: string, columns: string, file: string): Promise<T[] | null> {
  try {
    const call = supabase.from(table).select(columns);
    const timeout = new Promise<never>((_, reject) => setTimeout(() => reject(new Error('terrain list timed out')), CALL_TIMEOUT_MS));
    const { data: rows, error } = (await Promise.race([call, timeout])) as any;
    if (error || !Array.isArray(rows)) return null;
    try { await ensureDir(); await FileSystem.writeAsStringAsync(file, JSON.stringify(rows)); } catch { /* the list is still usable */ }
    return rows as T[];
  } catch {
    return null;
  }
}

const REGION_COLS = '*';   // every column there is: naming one the table does not have yet (color_path) would fail the whole list
const NEAR_COLS = '*';   // every column there is: naming one the table does not have yet (color_path) would fail the whole list
let regionsAsk: Promise<TerrainRegion[] | null> | null = null;
let nearsAsk: Promise<TerrainNear[] | null> | null = null;
let regionsTried = 0, nearsTried = 0;   // when the server was last asked for each list (answered or not)

// The server's own list: one call at a time, kept in memory once it has answered.
function askRegions(): Promise<TerrainRegion[] | null> {
  if (!regionsAsk) {
    regionsTried = Date.now();
    regionsAsk = askList<TerrainRegion>('terrain_regions', REGION_COLS, LIST_FILE)
      .then(rows => { if (rows) regions = rows; regionsAsk = null; return rows; });
  }
  return regionsAsk;
}
function freshRegions(): Promise<TerrainRegion[] | null> {
  return regions ? Promise.resolve(regions) : askRegions();
}

async function loadRegions(): Promise<TerrainRegion[]> {
  if (regions) return regions;
  const saved = await readList<TerrainRegion>(LIST_FILE);
  if (saved) { freshRegions().catch(() => undefined); return saved; }
  return (await freshRegions()) ?? [];
}

// The fine boxes. None (no table yet, no signal and nothing saved) just means every shot draws from the wide grid.
function askNear(): Promise<TerrainNear[] | null> {
  if (!nearsAsk) {
    nearsTried = Date.now();
    nearsAsk = askList<TerrainNear>('terrain_near_regions', NEAR_COLS, NEAR_FILE)
      .then(rows => { if (rows) nears = rows; nearsAsk = null; return rows; });
  }
  return nearsAsk;
}
async function loadNear(): Promise<TerrainNear[]> {
  if (nears) return nears;
  const saved = await readList<TerrainNear>(NEAR_FILE);
  if (saved) { askNear().catch(() => undefined); return saved; }
  return (await askNear()) ?? [];
}
// No fine box in the list we have: the server's list once more (a box added since), waiting NEAR_MISS_WAIT_MS at most;
// null = asked a moment ago, or no answer in time (no signal): the shot then simply has no fine box.
async function nearsOnMiss(): Promise<TerrainNear[] | null> {
  if (nearsAsk == null && Date.now() - nearsTried < MISS_RETRY_MS) return null;
  return Promise.race([askNear(), new Promise<null>(res => setTimeout(() => res(null), NEAR_MISS_WAIT_MS))]);
}

// The detail boxes. None (no table yet, no signal and nothing saved) just means no real foreground is drawn.
// Saved copy first, the server behind it: the list must never hold a first picture up (it is asked once per app run,
// and the answer replaces the saved copy for the next call).
let detailAsk: Promise<TerrainDetail[] | null> | null = null;
function askDetail(): Promise<TerrainDetail[] | null> {
  if (detailAsk) return detailAsk;
  detailAsk = (async () => {
    try {
      const call = supabase.from('terrain_detail_regions')
        .select('*');   // every column there is: naming one the table does not have yet would fail the whole list
      // the 1.5 km boxes (14 Nov 2026, buildings drawn from terrain_house_tiles) live in a table of their own, so an
      // older app keeps its 500 m boxes with the buildings in them; no such table yet just means the old boxes alone
      const call4 = supabase.from('terrain_detail_regions_v4').select('*');
      const timeout = new Promise<never>((_, reject) => setTimeout(() => reject(new Error('terrain list timed out')), CALL_TIMEOUT_MS));
      const [{ data: rows0, error }, r4] = (await Promise.race([Promise.all([call, call4]), timeout])) as any;
      if (error || !Array.isArray(rows0)) throw error ?? new Error('no detail list');
      const rows = [...rows0, ...(r4 && !r4.error && Array.isArray(r4.data) ? r4.data : [])];
      details = rows as TerrainDetail[]; detailsAt = Date.now(); detailAsk = null;
      try { await ensureDir(); await FileSystem.writeAsStringAsync(DETAIL_FILE, JSON.stringify(rows)); } catch { /* the list is still usable */ }
      return details;
    } catch {
      detailAsk = null;   // no signal: asked again next time
      return null;
    }
  })();
  return detailAsk;
}
// Asked again after DETAIL_FRESH_MS, and a saved copy is used only when the server has not answered within
// DETAIL_WAIT_MS (22 Nov 2026: a new box, Emily's Pond, never showed: the saved list was used and the app kept the
// first answer of the run for good). With no signal the wait costs DETAIL_WAIT_MS once.
const DETAIL_FRESH_MS = 10 * 60 * 1000;
const DETAIL_WAIT_MS = 2500;
async function loadDetail(): Promise<TerrainDetail[]> {
  if (details && Date.now() - detailsAt < DETAIL_FRESH_MS) return details;
  const ask = askDetail();
  const wait = new Promise<null>(res => setTimeout(() => res(null), DETAIL_WAIT_MS));
  const quick = await Promise.race([ask, wait]);
  if (quick) return quick;
  if (details) return details;
  try {
    const saved = JSON.parse(await FileSystem.readAsStringAsync(DETAIL_FILE));
    if (Array.isArray(saved)) return saved as TerrainDetail[];
  } catch { /* nothing saved yet: wait for the server */ }
  return (await ask) ?? [];
}

// The park-wide tree tiles. Saved copy first, the server behind it, as the other lists.
let treesAsk: Promise<TerrainTreeTile[] | null> | null = null;
async function loadTreeTiles(): Promise<TerrainTreeTile[]> {
  if (treeTiles) return treeTiles;
  const ask = () => {
    if (!treesAsk) treesAsk = askList<TerrainTreeTile>('terrain_tree_tiles', '*', TREES_FILE)
      .then(rows => { if (rows) treeTiles = rows; treesAsk = null; return rows; });
    return treesAsk;
  };
  const saved = await readList<TerrainTreeTile>(TREES_FILE);
  if (saved) { ask().catch(() => undefined); return saved; }
  return (await ask()) ?? [];
}

// The range boxes and the building tiles. Saved copy first, the server behind it, as the other lists.
let rangeAsk: Promise<TerrainRange[] | null> | null = null;
// Every range box: the shared ones, then the whole-stop boxes (public.terrain_range_regions_stop, Yosemite's 12 km valley
// box, 14 Dec 2026) with parent '<region>:stop', so only pickRangeForStop takes them. They live in a table of their own
// so every older app, which reads terrain_range_regions only, picks exactly as before.
async function loadRanges(): Promise<TerrainRange[]> {
  return [...await loadRangesMain(), ...(await loadStopRanges()).map(r => ({ ...r, parent: `${r.parent}:stop` }))];
}
let stopRangeList: TerrainRange[] | null = null, stopRangeAsk: Promise<TerrainRange[] | null> | null = null;
async function loadStopRanges(): Promise<TerrainRange[]> {
  if (stopRangeList) return stopRangeList;
  const ask = () => {
    if (!stopRangeAsk) stopRangeAsk = askList<TerrainRange>('terrain_range_regions_stop', '*', RANGE_STOP_FILE)
      .then(rows => { if (rows) stopRangeList = rows; stopRangeAsk = null; return rows; });
    return stopRangeAsk;
  };
  const saved = await readList<TerrainRange>(RANGE_STOP_FILE);
  if (saved) { ask().catch(() => undefined); return saved; }
  return (await ask()) ?? [];
}
async function loadRangesMain(): Promise<TerrainRange[]> {
  if (rangeList) return rangeList;
  const ask = () => {
    if (!rangeAsk) rangeAsk = askList<TerrainRange>('terrain_range_regions', '*', RANGE_FILE)
      .then(rows => { if (rows) rangeList = rows; rangeAsk = null; return rows; });
    return rangeAsk;
  };
  const saved = await readList<TerrainRange>(RANGE_FILE);
  if (saved) { ask().catch(() => undefined); return saved; }
  return (await ask()) ?? [];
}
let houseAsk: Promise<TerrainHouseTile[] | null> | null = null;
async function loadHouseTiles(): Promise<TerrainHouseTile[]> {
  if (houseList) return houseList;
  const ask = () => {
    if (!houseAsk) houseAsk = askList<TerrainHouseTile>('terrain_house_tiles', '*', HOUSES_FILE)
      .then(rows => { if (rows) houseList = rows; houseAsk = null; return rows; });
    return houseAsk;
  };
  const saved = await readList<TerrainHouseTile>(HOUSES_FILE);
  if (saved) { ask().catch(() => undefined); return saved; }
  return (await ask()) ?? [];
}

export function inRegion(r: Box, p: Point): boolean {
  return p.lat <= r.north && p.lat >= r.south && p.lng >= r.west && p.lng <= r.east;
}

// The area that holds this spot, or null when no elevation file covers it.
export async function regionFor(p: { lat: number; lng: number }): Promise<TerrainRegion | null> {
  const all = await loadRegions();
  const hit = all.find(r => inRegion(r, p));
  if (hit) return hit;
  // Not in the list we have (saved, or the server's from earlier in this run): a new area may have been added since,
  // so wait for the server (CALL_TIMEOUT_MS at most). 9 Dec 2026: once a list was in memory it was never asked again,
  // and a region added while the app ran said "no 3D terrain for this area yet" until a restart. A list the server
  // gave (or failed to give: no signal) less than a minute ago is taken as it is.
  if (!regionsAsk && Date.now() - regionsTried < MISS_RETRY_MS) return null;
  return ((await askRegions()) ?? []).find(r => inRegion(r, p)) ?? null;
}

// The fine box for a shot: the smallest one inside this region that holds the stand spot, taking first the ones
// that hold the subject too (Faroes close-ups: both on the fine grid; Tetons: a sharp foreground, the peak far off).
// A box whose edge is right by the stand spot is no use (the page draws the wide grid along the edge), so it is skipped.
export async function nearFor(region: TerrainRegion, stand: Point, subject: Point): Promise<TerrainNear | null> {
  const hit = pickNear(await loadNear(), region, stand, subject);
  if (hit) return hit;
  const fresh = await nearsOnMiss();
  return fresh ? pickNear(fresh, region, stand, subject) : null;
}
function pickNear(all: TerrainNear[], region: TerrainRegion, stand: Point, subject: Point): TerrainNear | null {
  const edge = 4.2 * Math.max(region.width_m, region.depth_m) / 767 + 30;   // metres; the page's blend strip (tools/sun3d/app_view.js)
  const kx = 111320 * Math.cos(stand.lat * Math.PI / 180), kz = 111132;
  let best: TerrainNear | null = null, bestBoth = false, bestArea = Infinity;
  for (const r of all) {
    if (r.parent !== region.id || !inRegion(r, stand)) continue;
    const inside = Math.min((r.north - stand.lat) * kz, (stand.lat - r.south) * kz, (stand.lng - r.west) * kx, (r.east - stand.lng) * kx);
    if (inside < edge) continue;
    const both = inRegion(r, subject), area = (r.north - r.south) * (r.east - r.west);
    if ((both && !bestBoth) || (both === bestBoth && area < bestArea)) { best = r; bestBoth = both; bestArea = area; }
  }
  return best;
}

// The detail box for a shot: one inside this region (and inside the shot's fine box when it has one: the page draws
// the detail inside that) that holds the stand spot at least 100 m from its edge, taking first the ones that hold the
// subject too, then the one the stand spot sits deepest in. `near` must be the fine box the shot really uses.
export async function detailFor(region: TerrainRegion, near: TerrainNear | null, stand: Point, subject: Point): Promise<TerrainDetail | null> {
  return pickDetail(await loadDetail(), region, near, stand, subject);
}
function pickDetail(all: TerrainDetail[], region: TerrainRegion, near: TerrainNear | null, stand: Point, subject: Point): TerrainDetail | null {
  const kx = 111320 * Math.cos(stand.lat * Math.PI / 180), kz = 111132;
  let best: TerrainDetail | null = null, bestBoth = false, bestIn = 0;
  for (const r of all) {
    if (r.parent !== region.id || !inRegion(r, stand)) continue;
    if (near && !(r.north <= near.north && r.south >= near.south && r.west >= near.west && r.east <= near.east)) continue;
    const inside = Math.min((r.north - stand.lat) * kz, (stand.lat - r.south) * kz, (stand.lng - r.west) * kx, (r.east - stand.lng) * kx);
    if (inside < 100) continue;
    const both = inRegion(r, subject);
    if (!best || (both && !bestBoth) || (both === bestBoth && inside > bestIn)) { best = r; bestBoth = both; bestIn = inside; }
  }
  return best;
}
// The range box for a shot: among those that hold the subject at least 1 km from their edge, the one whose middle is
// nearest the subject moved 1.5 km toward the stand spot (the range face, canyons and lake-front moraines lie east of
// the summits: tools/sun3d/build_range.py makes the boxes the same way); with none, the first box the line of sight
// reaches (a subject in the valley with the range behind it); else none.
export async function rangeFor(region: TerrainRegion, stand: Point, subject: Point): Promise<TerrainRange | null> {
  return pickRange(await loadRanges(), region, stand, subject);
}
function pickRange(all: TerrainRange[], region: TerrainRegion, stand: Point, subject: Point): TerrainRange | null {
  const kz = 111132, kx = 111320 * Math.cos(subject.lat * Math.PI / 180);
  const margin = (r: Box, p: Point) => Math.min((r.north - p.lat) * kz, (p.lat - r.south) * kz, (p.lng - r.west) * kx, (r.east - p.lng) * kx);
  const dx = (stand.lng - subject.lng) * kx, dz = (stand.lat - subject.lat) * kz, d = Math.hypot(dx, dz) || 1, t = Math.min(1500, d / 2);
  const P = { lat: subject.lat + dz / d * t / kz, lng: subject.lng + dx / d * t / kx };
  const mine = all.filter(r => r.parent === region.id && r.path && r.n > 0);
  let best: TerrainRange | null = null, bd = Infinity;
  for (const r of mine) {
    if (!inRegion(r, subject) || margin(r, subject) < 1000) continue;
    const e = Math.hypot(((r.north + r.south) / 2 - P.lat) * kz, ((r.west + r.east) / 2 - P.lng) * kx);
    if (e < bd) { best = r; bd = e; }
  }
  if (best) return best;
  for (let s = 1000; s <= 30000; s += 250) {
    const q = { lat: stand.lat - dz / d * s / kz, lng: stand.lng - dx / d * s / kx };
    for (const r of mine) if (inRegion(r, q) && margin(r, q) >= 500) return r;
  }
  return null;
}
// Region-only looks of the 3D page (Yosemite, 14 Dec 2026): granite walls drawn in world space (cliff faces stretched
// the photo from above down them), and short leafless calls near the stand spot drawn as green shrubs (the survey's
// small bare calls there are manzanita / young conifers, not bare trees). Other regions draw exactly as before.
const VALLEY_REGIONS = new Set(['yosemite']);
const GRANITE = false;
export function regionLook(id: string | null | undefined): { granite?: boolean; shrubNear?: number } {
  // granite off (Phil, 14 Dec 2026: didn't like it); the page keeps it behind cfg.granite: set GRANITE true to bring it back
  return id && VALLEY_REGIONS.has(id) ? { granite: GRANITE, shrubNear: 100 } : {};
}
export function rangeFile(r: TerrainRange): TerrainFile {
  return { id: r.id, path: r.path, bytes: r.bytes };
}
// The building tiles a shot needs: those of its region within HOUSE_RANGE_M of the stand spot, nearest first.
export async function houseTilesFor(region: TerrainRegion, stand: Point): Promise<TerrainHouseTile[]> {
  return pickHouseTiles(await loadHouseTiles(), region, stand);
}
function pickHouseTiles(all: TerrainHouseTile[], region: TerrainRegion, stand: Point): TerrainHouseTile[] {
  const kx = 111320 * Math.cos(stand.lat * Math.PI / 180), kz = 111132;
  return all
    .filter(t => t.parent === region.id && !!t.path)
    .map(t => ({ t, d: Math.hypot(Math.max(t.west - stand.lng, 0, stand.lng - t.east) * kx, Math.max(t.south - stand.lat, 0, stand.lat - t.north) * kz) }))
    .filter(x => x.d <= HOUSE_RANGE_M)
    .sort((a, b) => a.d - b.d)
    .map(x => x.t);
}
export function houseTileFile(t: TerrainHouseTile): TerrainFile {
  return { id: t.id, path: t.path, bytes: t.bytes };
}

// The park-wide tree tiles a shot needs: those of its region within TREE_RANGE_M of the stand spot, nearest first, one
// file a tile (the every-cell one within TREE_NEAR_M, else the coarse one; the other when only one is listed).
export async function treeTilesFor(region: TerrainRegion, stand: Point): Promise<TerrainTreeTile[]> {
  return pickTreeTiles(await loadTreeTiles(), region, stand);
}
function pickTreeTiles(all: TerrainTreeTile[], region: TerrainRegion, stand: Point): TerrainTreeTile[] {
  const kx = 111320 * Math.cos(stand.lat * Math.PI / 180), kz = 111132;
  const boxes = new Map<string, { d: number; byLod: Record<number, TerrainTreeTile> }>();
  for (const t of all) {
    if (t.parent !== region.id || !(t.n > 0) || !t.path) continue;
    const d = Math.hypot(Math.max(t.west - stand.lng, 0, stand.lng - t.east) * kx, Math.max(t.south - stand.lat, 0, stand.lat - t.north) * kz);
    if (d > TREE_RANGE_M) continue;
    const key = `${t.north}|${t.west}`, b = boxes.get(key) ?? { d, byLod: {} };
    b.byLod[t.lod ? 1 : 0] = t; boxes.set(key, b);
  }
  return [...boxes.values()]
    .sort((a, b) => a.d - b.d)
    .map(b => (b.d <= TREE_NEAR_M ? b.byLod[0] ?? b.byLod[1] : b.byLod[1] ?? b.byLod[0]));
}
export function treeTileFile(t: TerrainTreeTile): TerrainFile {
  return PER_TREE && t.leaf_path ? { id: `${t.id}_leaf`, path: t.leaf_path, bytes: t.leaf_bytes ?? null } : { id: t.id, path: t.path, bytes: t.bytes };
}
// whether the tiles sent carry the bare bit (all of them, or the page reads them as the old tiles)
export function treeTilesLeaf(ts: TerrainTreeTile[]): boolean { return PER_TREE && ts.length > 0 && ts.every(t => !!t.leaf_path); }
// 0 none, 1 mask v5 (bare bit), 2 mask v6 (evergreen / bare / bare by the summer photo only; the page draws that last
// one evergreen near the stand spot). The format goes with the file name: tools/sun3d/lidar/build_leaf.py writes *_mask_v6.png.
export function detailLeaf(d: TerrainDetail): 0 | 1 | 2 { return PER_TREE && d.leaf_mask_path ? (/_mask_v6\.png$/.test(d.leaf_mask_path) ? 2 : 1) : 0; }

// The class mask of a detail box, as a file of its own (null when the box has none: it then draws as bare shapes).
export function detailMask(d: TerrainDetail): TerrainFile | null {
  if (PER_TREE && d.leaf_mask_path) return { id: `${d.id}_leafmask`, path: d.leaf_mask_path, bytes: d.leaf_mask_bytes ?? null };
  return d.mask_path ? { id: `${d.id}_mask`, path: d.mask_path, bytes: d.mask_bytes } : null;
}

// The two round 3 files of a detail box, each null when the row has none.
export function detailTrees(d: TerrainDetail): TerrainFile | null {
  if (PER_TREE) return null;   // A / B cut the trees from the mask: the returns file is not needed (1.2 MB a box less)
  return d.trees_path ? { id: `${d.id}_trees`, path: d.trees_path, bytes: d.trees_bytes ?? null } : null;
}
export function detailWater(d: TerrainDetail): TerrainFile | null {
  return d.water_path && d.water_n && d.water_north != null && d.water_south != null && d.water_west != null && d.water_east != null
    ? { id: `${d.id}_water`, path: d.water_path, bytes: d.water_bytes ?? null } : null;
}

// ---- Snow looks: the chosen ground colour per region (see the top of this file) ----
const LOOKS_KEY = 'pf_snow_look';
const looks: Record<string, string> = {};   // region id -> look key
let looksLoad: Promise<void> | null = null;
// The choices saved on the phone, read once (a choice made before they are read wins).
export function snowLooksReady(): Promise<void> {
  if (!looksLoad) looksLoad = AsyncStorage.getItem(LOOKS_KEY).then(t => {
    try {
      const o = t ? JSON.parse(t) : null;
      if (o && typeof o === 'object') for (const k of Object.keys(o)) if (typeof o[k] === 'string' && !(k in looks)) looks[k] = o[k];
    } catch { /* nothing usable saved */ }
  }).catch(() => undefined);
  return looksLoad;
}
export function snowLookChoice(regionId: string): string | null { return looks[regionId] ?? null; }
// Every 3D panel that is up hears a change (the small view and full screen are two panels).
const lookListeners = new Set<(regionId: string, key: string) => void>();
export function onSnowLook(fn: (regionId: string, key: string) => void): () => void {
  lookListeners.add(fn);
  return () => { lookListeners.delete(fn); };
}
export function setSnowLook(regionId: string, key: string): void {
  looks[regionId] = key;
  AsyncStorage.setItem(LOOKS_KEY, JSON.stringify(looks)).catch(() => undefined);
  lookListeners.forEach(fn => fn(regionId, key));
}
// The button's short word: the first word of the label, with the known keys spelled out
export function snowLookShort(a: ColorAlt): string {
  const known: Record<string, string> = { deep: 'Deep', none: 'None', typ: 'Typical' };
  return known[a.key] ?? (a.label || a.key).split(/\s+/)[0];
}
// A row's looks in their order (only well-formed entries); [] = a row with one colour, as before.
export function colorAlts(row: Colored | null | undefined): ColorAlt[] {
  const a = row?.color_alts;
  return Array.isArray(a) ? a.filter(x => x && typeof x.key === 'string' && x.key && typeof x.path === 'string' && x.path) : [];
}
// Every look of the boxes drawn together (region, fine box, detail box), merged by key in their first order.
export function snowLooksOf(rows: (Colored | null | undefined)[]): ColorAlt[] {
  const out: ColorAlt[] = [];
  for (const r of rows) for (const a of colorAlts(r)) if (!out.some(o => o.key === a.key)) out.push(a);
  return out;
}
// The look a region shows: the saved choice when one of the looks has it, else the first.
export function snowLookOf(regionId: string, list: ColorAlt[]): ColorAlt | null {
  return list.find(a => a.key === looks[regionId]) ?? defaultLook(list);
}
// The look shown before any choice: 'typ' (Typical early March, Yosemite) when a box has it, else the first (Phil,
// 14 Dec 2026: Deep snow was the default and read too white; Deep stays a tap away). A choice saved on the phone wins.
const DEFAULT_LOOK = 'typ';
export function defaultLook(list: ColorAlt[]): ColorAlt | null {
  return list.find(a => a.key === DEFAULT_LOOK) ?? list[0] ?? null;
}
const safeKey = (k: string) => k.replace(/[^A-Za-z0-9_-]/g, '_');
// The colour file of a look (null look = the row's color_path). The default look keeps the old file name, so a phone
// that saved it before keeps it.
function colorFileOf(base: string, row: Colored, alt: ColorAlt | null): TerrainFile | null {
  if (!alt) return row.color_path ? { id: `${base}_color`, path: row.color_path, bytes: row.color_bytes ?? null } : null;
  const dflt = alt.path === row.color_path;
  return { id: dflt ? `${base}_color` : `${base}_color_${safeKey(alt.key)}`, path: alt.path, bytes: alt.bytes ?? (dflt ? row.color_bytes ?? null : null) };
}
function chosenColor(base: string, regionId: string, row: Colored): TerrainFile | null {
  const alts = colorAlts(row);
  return colorFileOf(base, row, alts.length ? alts.find(a => a.key === looks[regionId]) ?? defaultLook(alts) : null);
}
// Every look's file of a row (the default first), for saving a trip ahead.
function allColors(base: string, row: Colored): TerrainFile[] {
  const out: TerrainFile[] = [], one = colorFileOf(base, row, null);
  if (one) out.push(one);
  for (const a of colorAlts(row)) { const f = colorFileOf(base, row, a); if (f && !out.some(o => o.path === f.path)) out.push(f); }
  return out;
}

// The Faroes extras, each null when the row has none: the detail box's photo and buildings, the fine box's photo.
// (Colour files: the chosen snow look's where the row has several.)
export function detailColor(d: TerrainDetail): TerrainFile | null {
  return chosenColor(d.id, d.parent, d);
}
// Low brush of a detail box (Yosemite), null when the row has none: the page then draws the box as before.
export function detailBrush(d: TerrainDetail): TerrainFile | null {
  return PER_TREE && d.brush_path ? { id: `${d.id}_brush`, path: d.brush_path, bytes: d.brush_bytes ?? null } : null;
}
export function detailBuildings(d: TerrainDetail): TerrainFile | null {
  return d.buildings_path ? { id: `${d.id}_bld`, path: d.buildings_path, bytes: d.buildings_bytes ?? null } : null;
}
// The wide grid's winter colour (Grand Teton), null when the region has none.
export function regionColor(r: TerrainRegion): TerrainFile | null {
  return chosenColor(r.id, r.id, r);
}
// the region's waterfall file (none = no ribbons: the view draws as before)
export function regionFalls(r: TerrainRegion): TerrainFile | null {
  return r.falls_path ? { id: `${r.id}_falls`, path: r.falls_path, bytes: r.falls_bytes ?? null } : null;
}
export function nearColor(n: TerrainNear): TerrainFile | null {
  return chosenColor(n.id, n.parent, n);
}

export type TerrainFile = { id: string; path: string; bytes: number | null };
const fileFor = (r: TerrainFile) => `${DIR}terrain_${r.id}_${r.bytes ?? 0}.png`;
const fetching: Record<string, Promise<boolean> | undefined> = {};

// Download progress (27 Nov 2026, the 3D panel's bar): bytes really written per file, from the download's own
// progress callback; a file found on the phone counts as whole. Shown only, nothing waits on it.
const progress: Record<string, { got: number; total: number }> = {};
const progressListeners = new Set<() => void>();
let progressTimer: ReturnType<typeof setTimeout> | null = null;
function setProgress(file: string, got: number, total: number) {
  progress[file] = { got, total };
  if (!progressTimer) progressTimer = setTimeout(() => { progressTimer = null; progressListeners.forEach(f => f()); }, 200);   // at most 5 a second
}
export function onTerrainProgress(f: () => void) { progressListeners.add(f); return () => { progressListeners.delete(f); }; }
// Bytes on the phone of these files out of their size (the rows' bytes columns, else the server's own length).
export function terrainProgress(files: TerrainFile[]): { got: number; total: number } {
  let got = 0, total = 0;
  for (const r of files) {
    const p = progress[fileFor(r)], size = r.bytes ?? p?.total ?? 0;
    total += size;
    got += data[r.id] ? size : Math.min(size || Infinity, p?.got ?? 0);
  }
  return { got: Math.min(got, total), total };
}
export function useTerrainProgress(files: TerrainFile[] | null): { got: number; total: number } | null {
  const [, setTick] = useState(0);
  useEffect(() => (files?.length ? onTerrainProgress(() => setTick(n => n + 1)) : undefined), [files]);
  return files?.length ? terrainProgress(files) : null;
}

async function onPhone(r: TerrainFile): Promise<boolean> {
  try {
    const info = await FileSystem.getInfoAsync(fileFor(r)), size = (info as any).size;
    if (info.exists && size) setProgress(fileFor(r), size, r.bytes ?? size);
    return info.exists && !!size;
  } catch { return false; }
}

// Makes sure the file is on the phone (downloads it when it is not). Never throws; false = not there and no signal.
function saveFile(r: TerrainFile): Promise<boolean> {
  const file = fileFor(r), running = fetching[file];
  if (running) return running;
  const job = (async () => {
    try {
      await ensureDir();
      if (await onPhone(r)) return true;
      const tmp = `${file}.tmp`;
      setProgress(file, 0, r.bytes ?? 0);
      const dl = FileSystem.createDownloadResumable(FILES_URL + r.path, tmp, {}, p => setProgress(file, p.totalBytesWritten, r.bytes ?? (p.totalBytesExpectedToWrite > 0 ? p.totalBytesExpectedToWrite : 0)));
      const res = await dl.downloadAsync();
      if (!res || res.status !== 200) { await FileSystem.deleteAsync(tmp, { idempotent: true }); return false; }
      await FileSystem.deleteAsync(file, { idempotent: true });
      await FileSystem.moveAsync({ from: tmp, to: file });
      return true;
    } catch {
      return false;
    } finally {
      fetching[file] = undefined;
    }
  })();
  fetching[file] = job;
  return job;
}

// The elevation file of a region or a fine box as base64, from the phone when it is already saved.
export function terrainData(r: TerrainFile): Promise<string | null> {
  if (data[r.id]) return Promise.resolve(data[r.id]);
  const running = inflight[r.id];
  if (running) return running;
  const job = (async () => {
    try {
      if (!(await saveFile(r))) return null;
      const b64 = await FileSystem.readAsStringAsync(fileFor(r), { encoding: 'base64' as any });
      if (!b64) return null;
      data[r.id] = b64;
      return b64;
    } catch {
      return null;
    } finally {
      inflight[r.id] = undefined;
    }
  })();
  inflight[r.id] = job;
  return job;
}

// ---- Saved ahead for a whole trip ----

// areas = what the trip's stand spots need (wide regions, fine boxes, detail boxes, park-wide tree tiles, range boxes,
// building tiles); saved = how many are on the phone.
// A detail box is one area with up to six files (heights, class mask, tree returns, wide water; Faroes: photo,
// buildings), a fine box up to two (heights; Faroes: photo; Tetons: winter colour), a region up to two (heights;
// Tetons: winter colour): an area counts as saved when all its files are there. A box with snow looks (color_alts)
// adds one area per look other than its default, so the line counts them and every look works with no signal.
export type TripTerrain = { areas: number; saved: number; bytes: number; busy: boolean };
const tripState: Record<string, TripTerrain | undefined> = {};
const tripRun: Record<string, { again: Shot[] | null } | undefined> = {};
const tripListeners = new Set<(tripId: string) => void>();
type Shot = { v: Point; s: Point; stop?: string };

function setTrip(tripId: string, t: TripTerrain): void {
  tripState[tripId] = t;
  tripListeners.forEach(fn => fn(tripId));
}

// Every terrain area this trip's shots use (each a list of files), by the same choice the 3D panel makes. Works with
// no signal from the saved lists.
async function tripAreas(shots: Shot[]): Promise<TerrainFile[][]> {
  const out = new Map<string, TerrainFile[]>();
  const [all, allNear, allDetail, allTrees, allRange, allHouses] = [await loadRegions(), await loadNear(), await loadDetail(), await loadTreeTiles(), await loadRanges(), await loadHouseTiles()];   // asked once, not per shot
  // the default colour goes with its box; each other look is an area of its own
  const looksOf = (base: string, row: Colored) => { const [first, ...rest] = allColors(base, row); for (const f of rest) out.set(`c:${f.id}`, [f]); return first ?? null; };
  for (const sh of shots) {
    const r = all.find(x => inRegion(x, sh.v));
    if (!r) continue;
    out.set(`r:${r.id}`, [r, looksOf(r.id, r), regionFalls(r)].filter((f): f is TerrainFile => !!f));
    const nr = pickNear(allNear, r, sh.v, sh.s);
    if (nr) out.set(`n:${nr.id}`, [nr, looksOf(nr.id, nr)].filter((f): f is TerrainFile => !!f));
    const dt = pickDetail(allDetail, r, nr, sh.v, sh.s);
    if (dt) out.set(`d:${dt.id}`, [dt, detailMask(dt), detailTrees(dt), detailWater(dt), looksOf(dt.id, dt), detailBuildings(dt), detailBrush(dt)].filter((f): f is TerrainFile => !!f));
    for (const t of pickTreeTiles(allTrees, r, sh.v)) out.set(`t:${t.id}`, [treeTileFile(t)]);   // a tree tile is one area of its own
    const rg = pickRange(allRange, r, sh.v, sh.s);
    if (rg) out.set(`g:${rg.id}`, [rangeFile(rg)]);
    if (sh.stop) {   // the box the whole stop may take (valley views)
      const group = shots.filter(o => o.stop === sh.stop).map(o => ({ stand: o.v, subject: o.s }));
      const rs = pickRangeForStop(allRange, r, sh.v, sh.s, group);
      if (rs) out.set(`g:${rs.id}`, [rangeFile(rs)]);
    }
    for (const t of pickHouseTiles(allHouses, r, sh.v)) out.set(`h:${t.id}`, [houseTileFile(t)]);
  }
  return [...out.values()];
}

// Called whenever a trip's sun plan is loaded or refreshed. TEST app only. Fetches what is missing, one file at a
// time, in the background; returns at once, never throws, and never holds anything else up. A file that fails (no
// signal) is simply tried again the next time the plan loads.
export function saveTripTerrain(tripId: string, shots: Shot[]): void {
  if (!PLANNER_ON || !tripId) return;
  const run = tripRun[tripId];
  if (run) { run.again = shots; return; }   // one run per trip; the newest pins go next
  const mine: { again: Shot[] | null } = { again: null };
  tripRun[tripId] = mine;
  (async () => {
    try {
      const areas = await tripAreas(shots);
      const bytes = areas.reduce((n, a) => n + a.reduce((k, f) => k + (f.bytes ?? 0), 0), 0);
      const have = await Promise.all(areas.map(async a => (await Promise.all(a.map(onPhone))).every(Boolean)));
      let saved = have.filter(Boolean).length;
      setTrip(tripId, { areas: areas.length, saved, bytes, busy: saved < areas.length });
      for (let i = 0; i < areas.length; i++) {
        if (have[i]) continue;
        let ok = true;
        for (const f of areas[i]) ok = (await saveFile(f)) && ok;   // files already there are not fetched again
        if (ok) { saved++; setTrip(tripId, { areas: areas.length, saved, bytes, busy: true }); }
      }
      setTrip(tripId, { areas: areas.length, saved, bytes, busy: false });
    } catch {
      const t = tripState[tripId];
      if (t) setTrip(tripId, { ...t, busy: false });
    } finally {
      tripRun[tripId] = undefined;
      if (mine.again) saveTripTerrain(tripId, mine.again);
    }
  })();
}

// The trip's count as it stands (tests; the panel uses useTripTerrain)
export function tripTerrainNow(tripId: string): TripTerrain | null { return tripState[tripId] ?? null; }

// For the 3D panel's status line: null until the trip's files have been counted.
export function useTripTerrain(tripId: string | null | undefined): TripTerrain | null {
  const [t, setT] = useState<TripTerrain | null>(tripId ? tripState[tripId] ?? null : null);
  useEffect(() => {
    if (!tripId) { setT(null); return; }
    setT(tripState[tripId] ?? null);
    const on = (id: string) => { if (id === tripId) setT(tripState[id] ?? null); };
    tripListeners.add(on);
    return () => { tripListeners.delete(on); };
  }, [tripId]);
  return t;
}

export function tripTerrainLine(t: TripTerrain | null): string | null {
  if (!t || t.areas === 0) return null;
  if (t.saved >= t.areas) return `3D terrain saved for this trip: ${t.saved} of ${t.areas} areas. Works with no signal.`;
  const left = t.areas - t.saved;
  return t.busy ? `Saving 3D terrain for this trip: ${t.saved} of ${t.areas} areas…` : `3D terrain: ${left} of ${t.areas} areas still to download (needs signal).`;
}

// ---- One set of 3D pieces for a whole stop (Phil, 25 Nov 2026: going shot to shot at a stop redrew the whole view
// each time: "can u load the entire like area"). `group` = every shot of the stop (stand spot + subject). Each pick
// takes the box that serves the most of the stop's shots, so every shot of the stop lands on the same boxes and the
// view keeps its files; a shot the stop's box does not hold falls back to its own pick (that one still restarts).
export type ShotPoints = { stand: Point; subject: Point };
const insideM = (r: Box, p: Point) => {
  const kx = 111320 * Math.cos(p.lat * Math.PI / 180), kz = 111132;
  return Math.min((r.north - p.lat) * kz, (p.lat - r.south) * kz, (p.lng - r.west) * kx, (r.east - p.lng) * kx);
};
function groupPick<T extends Box & { id: string }>(cands: T[], ok: (r: T, p: Point) => boolean, group: ShotPoints[], area: (r: T) => number): T | null {
  let best: T | null = null, bs = -1, bj = -1, ba = Infinity;
  for (const r of cands) {
    const s = group.filter(g => ok(r, g.stand)).length, j = group.filter(g => inRegion(r, g.subject)).length, a = area(r);
    if (s > bs || (s === bs && (j > bj || (j === bj && (a < ba || (a === ba && best != null && r.id < best.id)))))) { best = r; bs = s; bj = j; ba = a; }
  }
  return best;
}
export async function nearForStop(region: TerrainRegion, stand: Point, subject: Point, group: ShotPoints[]): Promise<TerrainNear | null> {
  if (group.length < 2) return nearFor(region, stand, subject);
  const edge = 4.2 * Math.max(region.width_m, region.depth_m) / 767 + 30;
  const ok = (r: TerrainNear, p: Point) => inRegion(r, p) && insideM(r, p) >= edge;
  let cands = (await loadNear()).filter(r => r.parent === region.id && ok(r, stand));
  if (!cands.length) { const fresh = await nearsOnMiss(); if (fresh) cands = fresh.filter(r => r.parent === region.id && ok(r, stand)); }   // a box added since
  return cands.length ? groupPick(cands, ok, group, r => (r.north - r.south) * (r.east - r.west)) : null;
}
export async function detailForStop(region: TerrainRegion, near: TerrainNear | null, stand: Point, subject: Point, group: ShotPoints[]): Promise<TerrainDetail | null> {
  if (group.length < 2) return detailFor(region, near, stand, subject);
  const all = await loadDetail();
  const ok = (r: TerrainDetail, p: Point) => inRegion(r, p) && insideM(r, p) >= 100;
  const cands = all.filter(r => r.parent === region.id && ok(r, stand)
    && !(near && !(r.north <= near.north && r.south >= near.south && r.west >= near.west && r.east <= near.east)));
  // a tie goes to the box the shots sit deepest in, as a single shot's pick does (Phil, 25 Nov 2026: Shane Cabins lost its
  // 1.5 km box to the older 500 m one when the smaller box won ties)
  const depth = (r: TerrainDetail) => Math.min(insideM(r, stand), ...group.filter(g => ok(r, g.stand)).map(g => insideM(r, g.stand)));
  return cands.length ? groupPick(cands, ok, group, r => -depth(r)) : null;
}
// the range box most of the stop's shots would pick, when it also holds this shot's subject (or the shot has none of
// its own); else this shot's own
export async function rangeForStop(region: TerrainRegion, stand: Point, subject: Point, group: ShotPoints[]): Promise<TerrainRange | null> {
  return pickRangeForStop(await loadRanges(), region, stand, subject, group);
}
// Valley views (Yosemite, 14 Dec 2026, Phil's Tunnel View screenshot: Half Dome blurry beside a sharp El Capitan). The
// shots aim at one subject but the view holds the others, so in a VALLEY_REGIONS region the stop takes the box that holds
// the most of its subjects (each 500 m inside), when that box holds this shot's subject 1 km inside and more of them than
// the pick below. Rows with parent '<region>:stop' (loadRanges: the 12 km valley box) are chosen only this way.
function pickRangeForStop(all: TerrainRange[], region: TerrainRegion, stand: Point, subject: Point, group: ShotPoints[]): TerrainRange | null {
  const prev = votedRange(all, region, stand, subject, group);
  if (group.length < 2 || !VALLEY_REGIONS.has(region.id)) return prev;
  const kz = 111132, kxOf = (p: Point) => 111320 * Math.cos(p.lat * Math.PI / 180);
  const margin = (r: Box, p: Point) => Math.min((r.north - p.lat) * kz, (p.lat - r.south) * kz, (p.lng - r.west) * kxOf(p), (r.east - p.lng) * kxOf(p));
  const subs: Point[] = [];
  for (const p of [subject, ...group.map(g => g.subject)]) if (!subs.some(q => Math.abs(q.lat - p.lat) < 1e-4 && Math.abs(q.lng - p.lng) < 1e-4)) subs.push(p);
  const held = (r: Box) => subs.filter(p => inRegion(r, p) && margin(r, p) >= 500).length;
  const mine = all.filter(r => (r.parent === region.id || r.parent === `${region.id}:stop`) && r.path && r.n > 0 && inRegion(r, subject) && margin(r, subject) >= 1000);
  if (!mine.length) return prev;
  const most = Math.max(...mine.map(held));
  if (prev && held(prev) >= most) return prev;
  return pickRange(mine.filter(r => held(r) === most).map(r => ({ ...r, parent: region.id })), region, stand, subject) ?? prev;
}
function votedRange(all: TerrainRange[], region: TerrainRegion, stand: Point, subject: Point, group: ShotPoints[]): TerrainRange | null {
  const own = pickRange(all, region, stand, subject);
  if (group.length < 2) return own;
  const votes = new Map<string, { r: TerrainRange; n: number }>();
  for (const g of group) { const r = pickRange(all, region, g.stand, g.subject); if (r) votes.set(r.id, { r, n: (votes.get(r.id)?.n ?? 0) + 1 }); }
  const top = [...votes.values()].sort((a, b) => b.n - a.n || a.r.id.localeCompare(b.r.id))[0];
  return top && (!own || inRegion(top.r, subject)) ? top.r : own;   // (no box of its own: the stop's sharp range costs nothing)
}
// the building tiles within reach of any of the stop's stand spots
export async function houseTilesForStop(region: TerrainRegion, stand: Point, group: ShotPoints[]): Promise<TerrainHouseTile[]> {
  const all = await loadHouseTiles();
  const seen = new Map<string, TerrainHouseTile>();
  for (const p of [stand, ...group.map(g => g.stand)]) for (const t of pickHouseTiles(all, region, p)) seen.set(t.id, t);
  return pickHouseTiles([...seen.values()], region, stand).concat([...seen.values()].filter(t => !pickHouseTiles([t], region, stand).length));
}
