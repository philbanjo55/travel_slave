import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Linking, Alert, ActivityIndicator, ScrollView, Platform, useWindowDimensions } from 'react-native';
import { WebView } from 'react-native-webview';
import { Ionicons } from '@expo/vector-icons';
import { colors } from '../../theme';
import { SUN3D_HTML } from './sun3dHtml';
import { SUN3D_GOOGLE_HTML } from './sun3dGoogleHtml';
import { detailForStop, houseTilesForStop, nearForStop, rangeForStop, regionLook, defaultLook, detailBrush, detailBuildings, detailColor, detailFor, detailLeaf, detailMask, detailTrees, TREE_STYLE, treeTilesLeaf, detailWater, houseTileFile, houseTilesFor, nearColor, nearFor, rangeFile, rangeFor, regionColor, regionFalls, regionFor, onSnowLook, setSnowLook, snowLookChoice, snowLookOf, snowLooksOf, snowLooksReady, snowLookShort, terrainData, TerrainDetail, TerrainFile, useTerrainProgress, TerrainHouseTile, TerrainNear, TerrainRange, TerrainRegion, TerrainTreeTile, treeTileFile, treeTilesFor, tripTerrainLine, useTripTerrain } from '../../services/terrain';
import { hdForget, hdLeftThisMonth, hdLeftToday, hdRoot, hdSetup, HdSetup } from '../../services/tiles3d';
import { fmtMinute, sunPosition } from '../../utils/sunEngine';
import { framingsOf, saveShot, takeRefusal, useShotSaves, waitingFor } from '../../services/shotSaves';
import type { Framing, Pair, SkyPos } from '../../utils/sunEngine';
import { lensColor } from './lensColors';
import { capFirst, compassPoint, shotName, subjectName } from './sunStyle';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { PhotoXf, RefPhoto, RefPhotoCard, RefPhotoGhost, SeeThroughBar, XF0 } from './RefPhotoOverlay';
import { Overhead3D, useOverhead3D } from './overhead3d';
import { SplitIcon, SplitLayer, SplitMode } from './SplitMap';
import ProgressBar from '../ProgressBar';
import { CropOverlay, CropPanel, cropName, fitCrop, ChamonixOverlay, GridOverlay, longInNow, readLongIn, refitCrop, setLongInStored } from './CropOverlay';
import type { CropRatio, FrameCrop } from '../../utils/sunEngine';

// 3D view of the shot (TEST app, Phil 12 Nov 2026): the real terrain from the
// stand spot toward the subject, lit by the sun at the slider's time. The
// terrain file is saved on the phone, so it works with no signal. The page
// inside the web view is tools/sun3d/app_view.js (built into sun3dHtml.ts); it
// does the drawing, this component feeds it the place, the sun and the lens.
// Where a fine grid is listed around the stand spot (Faroes close-ups, Teton
// foregrounds) the shot gets that too; the page draws it inside the wide one.
// Where a detail box is listed around the stand spot (Grand Teton, from a 2022
// laser survey) the shot gets its heights and class mask as well: buildings
// and water near you are drawn as shapes, trees as points you can see between.
// Trees never change the sun times (the survey was flown in summer); the page
// only says when they would block the sun, and the panel passes that on in one
// line. The Foreground button (leaf, on by default, remembered while the app is
// open) turns the detail box off: the page is started again without it, so it
// draws exactly what it drew before this level existed.
// The plain view always comes first: the foreground's files are handed to the
// page only after it has said 'ready', and the page builds them in steps. If the
// web view's process dies with the foreground on (a small phone), the view is
// started once more without it and one line says so.
// Faroes (13 Nov 2026): the foreground there is the agency's aerial photos (the
// detail box's and the fine box's), its building outlines (heights guessed) and
// its water; they colour the ground and draw the houses but never change a sun
// time. A fine box with a photo and no detail box still gets its photo. One
// credit line says where it comes from.
// Sharp range and park-wide buildings (Grand Teton, 14 Nov 2026): the range box
// around the shot's subject (5 m, USGS lidar DEM) is sent first with the
// foreground, then the building tiles within 8 km (after the detail box's files):
// the page builds the range right after the plain view and the buildings after
// the foreground, each on its own (a failure leaves only that one out). Both go
// with the Foreground switch: off = exactly the plain view as before.
// Park-wide trees (Grand Teton, 13 Nov 2026): the tiles of a coarse canopy layer
// within 12 km of the stand spot go with the foreground too (last); the page draws
// trees from them beyond the detail box, never counts them in a sun time, and
// leaves them out alone if they fail or are slow.
//
// HD (optional, off until tapped): the same view drawn on Google's 3D picture
// (tools/sun3d/app_view_google.js -> sun3dGoogleHtml.ts), lit by the same
// calculated sun. The button shows only when the phone is online and the tiles
// door says it is switched on (services/tiles3d); with the door off this panel
// is the offline one, unchanged. It needs a signal and nothing of it is kept;
// if it fails the offline view comes back by itself. Google's attribution
// (Google Maps logo, data credits, and the line saying which part is Google's)
// is drawn by the page along the bottom of the picture: nothing of ours may sit
// on it, so our caption moves to the top while HD is on. The HD page lights
// Google's surface from the wide grid alone, so it is not sent the fine grid.
//
// Framing (Phil, 14 Nov 2026: frame every shot in 3D and keep it): in full screen
// "Save framing" keeps where the view points (heading and tilt), the lens and the
// frame box's orientation on the shot (services/shotSaves -> sun_vantage_frame);
// the view then opens on it, small or full screen, with that lens. "Aim at
// subject" points the view back at the subject pin (the saved framing stays until
// a new one is saved or it is forgotten). Saves made with no signal wait on the
// phone and are sent later, the stand spot's too. HD shows no framing controls.
//
// Reference photo (Phil, 15 Nov 2026): in full screen a photo button (only when the
// stop has photos) opens a small card of the stop's photos in the top-right corner;
// a tap on it lays the photo see-through over the picture, with an amount slider.
// It is drawn over the web view and never touches it (no restart, no new key), so
// the view, heading, lens and walk position stay as they are. Not over HD: Google's
// picture and its credits must stay clear.

type Props = {
  pair: Pair;
  tripId?: string | null;      // for the "terrain saved for this trip" line
  stopId?: string | null;      // with tripId: lets walk mode save a new stand spot for this shot
  sun: SkyPos;                 // from the section's own sun engine, at the slider's time
  day0: number;                // start of the stop's local day, ms
  height?: number;             // inline height; ignored when full
  full?: boolean;
  onJump: (minute: number) => void;
  onFull: () => void;          // open or close full screen
  hdOn?: boolean;              // HD wanted (kept by the parent so full screen opens the way the small view was)
  onHd?: (on: boolean) => void;
  photos?: RefPhoto[];         // full screen: the stop's photos as the stop page lists them, for the reference photo card
  preview?: boolean;           // Find spot's small per-lens picture: no buttons, no lines under it, touches pass through
  // Find spot's full screen before "Add as a shot" (Phil, 16 Nov 2026: place, frame and save there): the shot is not on
  // the stop yet, so the first save (stand spot or framing) makes it first and then saves onto it. Returns the new
  // shot's vantage id; throws with a plain reason. The parent then hands the new id in as pair.vantage_id.
  addShot?: () => Promise<string>;
  // The stop's other shots (Phil, 17 Nov 2026): their stand spots stand in the picture as markers with the distance, the
  // height difference and the steepest ground on the way; a tap on one picks that shot.
  others?: Pair[];
  onPickOther?: (vantageId: string) => void;
  // Overhead tab, our 3D look (16 Nov 2026; Overhead3DPanel): the same page looking straight down over every shot of the
  // place. The perspective controls (lens, frame box, walk, framing, HD, photo, Street View, the lines under the picture)
  // are hidden and overhead3d.tsx's are shown; the foreground is always on. `pair` must be the picked shot.
  overhead?: Overhead3D;
  // Find my spot (17 Nov 2026): the camera height the photo was found at (metres above the ground), used as the starting
  // camera height instead of eye height. Clamped to the height control's range.
  eyeHeight?: number;
  // The stop's place name: a shot whose subject is only "main" (or its own name) is named after it (S13, round 5).
  placeName?: string | null;
};

// The package's prop types don't resolve against this React Native version's types; the props used below are its documented ones.
const Web = WebView as unknown as React.ComponentType<any>;

// the stages the page reports while it builds the close-up foreground ('detail' messages), in its order
const LOAD_STEPS = ['Finding', 'Getting', 'Drawing'];
const HD_STEPS = ['Asking Google', 'Starting', 'Getting tiles', 'More detail'];   // the 3D view's first load, as the cover's bar shows it
const DETAIL_STAGES = ['decode', 'mask', 'textures', 'trees', 'wide colour', 'photos', 'houses', 'light', 'done'];
const mbText = (b: number) => (b >= 10e6 ? Math.round(b / 1e6).toString() : (b / 1e6).toFixed(1));
type Phase = 'finding' | 'none' | 'loading' | 'failed' | 'starting' | 'ready' | 'error';
type Moments = { firstSubject: number | null; lastSubject: number | null; firstHere: number | null; lastHere: number | null; trees: boolean };
// Phil's cameras (12 Nov 2026): his 4x5 lenses, and the Fuji GW690III (a fixed 90 mm lens on 6x9 roll film).
// `long` x `short` is the film's open area in mm; the page works the view out from that, so 135 here is what a
// 135 mm lens sees on 4x5. Checked against Phil's own Snake River Overlook frame from the Fuji: the model's skyline
// sits on the photo's within about 0.1% of the frame width once the picture's crop is allowed for.
type Lens = { id: string; f: number; long: number; short: number; label: string; format: string };
const LENSES: Lens[] = [
  { id: '75', f: 75, long: 120, short: 96, label: '75', format: '4×5' },
  { id: '90', f: 90, long: 120, short: 96, label: '90', format: '4×5' },
  { id: '135', f: 135, long: 120, short: 96, label: '135', format: '4×5' },
  { id: '300', f: 300, long: 120, short: 96, label: '300', format: '4×5' },
  { id: 'gw690', f: 90, long: 82.6, short: 56, label: '6×9', format: '6×9 (GW690)' },
  // Phil (23 Nov 2026): the same four lenses on a 6x17 roll back (56 x 168 mm open); a 6x17 is its own film, not a 4x5 crop
  { id: '617-75', f: 75, long: 168, short: 56, label: '75', format: '6×17' },
  { id: '617-90', f: 90, long: 168, short: 56, label: '90', format: '6×17' },
  { id: '617-135', f: 135, long: 168, short: 56, label: '135', format: '6×17' },
  { id: '617-300', f: 300, long: 168, short: 56, label: '300', format: '6×17' },
  // Phil (21 Dec 2026): to previsualize a 5x7 back on the Chamonix and an 8x10, the same four lenses. Open areas are
  // the usual holder openings (5x7 film 127 x 178 mm -> about 120 x 170; 8x10 203 x 254 -> about 194 x 245). Whether a
  // lens covers the bigger sheet depends on its image circle (5x7 needs ~210 mm, 8x10 ~315 mm): the view shows the frame.
  { id: '57-75', f: 75, long: 170, short: 120, label: '75', format: '5×7' },
  { id: '57-90', f: 90, long: 170, short: 120, label: '90', format: '5×7' },
  { id: '57-135', f: 135, long: 170, short: 120, label: '135', format: '5×7' },
  { id: '57-300', f: 300, long: 170, short: 120, label: '300', format: '5×7' },
  { id: '810-75', f: 75, long: 245, short: 194, label: '75', format: '8×10' },
  { id: '810-90', f: 90, long: 245, short: 194, label: '90', format: '8×10' },
  { id: '810-135', f: 135, long: 245, short: 194, label: '135', format: '8×10' },
  { id: '810-300', f: 300, long: 245, short: 194, label: '300', format: '8×10' },
  // Phil (24 Dec 2026): 4x10, a setting of the 8x10 (half the sheet through a half dark slide: 245 x 97 mm), drawn as its
  // own frame in the middle of the lens, the same four lenses
  { id: '410-75', f: 75, long: 245, short: 97, label: '75', format: '4×10' },
  { id: '410-90', f: 90, long: 245, short: 97, label: '90', format: '4×10' },
  { id: '410-135', f: 135, long: 245, short: 97, label: '135', format: '4×10' },
  { id: '410-300', f: 300, long: 245, short: 97, label: '300', format: '4×10' },
];
const FOCALS = ['75', '90', '135', '300'];
const CAMERAS = [
  { id: '45', label: '4×5', say: '4 by 5 film' },
  { id: '57', label: '5×7', say: '5 by 7 back' },
  { id: '810', label: '8×10', say: '8 by 10 film' },
  { id: '617', label: '6×17', say: '6 by 17 back on the 4 by 5' },
  { id: '69', label: '6×9', say: 'Fuji 6 by 9, fixed 90 millimetre lens' },
] as const;
const CAM_NAME: Record<string, string> = { '45': '4×5', '57': '5×7', '810': '8×10', '410': '4×10', '617': '6×17', '69': '6×9' };
const CAM_SAY: Record<string, string> = { '57': ' on 5 by 7', '810': ' on 8 by 10', '410': ' on 4 by 10', '617': ' on 6 by 17' };
// 4x10 is not a camera of its own: it is the 8x10 with half the sheet covered, so the 8x10 button stays lit for it
const camChip = (id: string) => (camOf(id) === '410' ? '810' : camOf(id));
// a lens id is the focal length alone for 4x5, else '<back>-<focal>' (617-, 57-, 810-, 410-), or 'gw690'
const camOf = (id: string) => (id === 'gw690' ? '69' : id.includes('-') ? id.split('-')[0] : '45');
const focalOf = (id: string): string | null => (id === 'gw690' ? null : id.includes('-') ? id.split('-')[1] : id);
// Does the lens cover the sheet? Phil's lenses (table fujinon_lenses, in_kit: SWD 75, NSW 90, NW 135, C 300), image
// circles at f/22 from Fuji, against each format's diagonal (21 Dec 2026). Under the diagonal = dark corners; within
// 10 mm over it = covers with almost no room for movements.
const CIRCLE_MM: Record<string, number> = { '75': 196, '90': 216, '135': 206, '300': 380 };
const coverOf = (l: Lens | undefined): 'no' | 'edge' | 'tight' | 'ok' => {
  const c = l ? CIRCLE_MM[String(l.f)] : undefined;
  if (!l || c == null || l.id === 'gw690') return 'ok';
  const need = Math.hypot(l.long, l.short);
  return c < need - 5 ? 'no' : c < need ? 'edge' : c < need + 10 ? 'tight' : 'ok';
};
const COVER_SAY = { no: " · doesn't cover: dark corners", edge: ' · corners right at the edge of the lens', tight: ' · just covers, almost no movements', ok: '' };
const lensFor = (cam: string, focal: string) => (cam === '69' ? 'gw690' : cam === '45' ? focal : `${cam}-${focal}`);
let lastFocal = '135';   // the lens you had on before the Fuji, so 4x5 / 6x17 come back to it
const lensShort = (l: Lens | undefined, id: string) => !l ? `${id} mm` : l.format === '6×9 (GW690)' ? '6×9' : l.format !== '4×5' ? `${l.format} ${l.f} mm` : `${l.f} mm`;
type FrameMode = 'land' | 'port' | 'off';
const FRAME_NEXT: Record<FrameMode, FrameMode> = { land: 'port', port: 'off', off: 'land' };
const FRAME_SAY: Record<FrameMode, string> = { land: 'landscape', port: 'portrait', off: 'off' };
// The last lens and frame chosen, kept while the app is open so full screen and the next stop start the same way.
let lastLens = '135';
let lastFrame: FrameMode = 'land';
let lastFrameOnly = false;
let lastForeground = true;
let lastTrees = true;   // the foreground's trees (Phil, 16 Nov 2026: a "no trees" setting): kept like the foreground itself
let lastIce: boolean | null = null;
let pickedFor: string | null = null;   // the shot whose lens / frame box the user changed by hand: its framing's lens is not put back over that
let lastGlass = false;
// Split (Phil, 24 Nov 2026): full screen cut in two, the eye view over the view from above. Kept while the app is open.
let lastSplit = false;
let lastSplitMode: SplitMode = 'terrain';
let lastSplitFrac = 0.5;
let lastOthersOn = true;
let lastBelowShut = false;
type GridMode = 'off' | 'thirds' | 'chamonix';
let lastGrid: GridMode = 'off';   // grid lines in the framer: thirds, or Phil's Chamonix 4x5 screen; kept while the app is open (25 Nov 2026)   // split: the controls under the map folded away (Phil, 25 Nov 2026), kept while the app is open
const EYE_H = 1.73, CAM_MIN = 0.3048, CAM_MAX = 10000;   // camera height above the ground, metres (5'8" = 1.73; min 1 ft, no real top)
const INCH = 0.0254;
const feetIn = (m: number) => { const t = Math.round(m / 0.0254); return t >= 1200 ? `${Math.round(t / 12)} ft` : `${Math.floor(t / 12)}'${t % 12}"`; };   // the stop's other stand spots shown in the 3D view (kept while the app is open)
const FINE_STEP = 0.25, WALK_STEP = 2;   // metres: a tap, and the most a held arrow moves per step
const REF_OPACITY_KEY = 'pf_ref_opacity';
let refOpacityRead = false;
// Where each photo was moved / zoomed to, while the app is open, pinned to the 3D scene (not to the screen): the small
// view, full screen and every lens show it over the same part of the scene (Phil, 18 Nov 2026: the small view's crop was
// off from the full screen's, and opening it there threw full screen off too).
type PhotoOnScene = { x: number; y: number; wd: number };   // the photo's middle and width, in focal lengths (see unitPx)
const refScKept = new Map<string, PhotoOnScene>();
const photoShape = new Map<string, number>();   // photo key -> width / height, once it has loaded
// One focal length in dp for a view of w x h with this lens: the page draws the lens a little wider than its frame,
// its camera's vertical view = 2 atan(k) (lensFov in tools/sun3d/app_view.js; keep the two the same).
function unitPx(w: number, h: number, l: { f: number; fw: number; fh: number }): number {
  const a = w / h, th = l.fw / (2 * l.f), tv = l.fh / (2 * l.f), k = Math.max(th / (a * 0.9), tv / 0.9);
  return h / (2 * k);
}
const fitW = (w: number, h: number, shape: number) => Math.min(w, h * shape);   // the photo's width at 'contain' fit
function xfToScene(xf: PhotoXf, w: number, h: number, l: { f: number; fw: number; fh: number }, shape: number): PhotoOnScene {
  const u = unitPx(w, h, l);
  return { x: xf.x / u, y: xf.y / u, wd: (xf.s * fitW(w, h, shape)) / u };
}
function sceneToXf(sc: PhotoOnScene, w: number, h: number, l: { f: number; fw: number; fh: number }, shape: number): PhotoXf {
  const u = unitPx(w, h, l);
  return { s: (sc.wd * u) / fitW(w, h, shape), x: sc.x * u, y: sc.y * u };
}
const lensOf = (id: string, orient: string) => {
  const L = LENSES.find(l => l.id === id); if (!L) return null;
  return { f: L.f, fw: orient === 'portrait' ? L.short : L.long, fh: orient === 'portrait' ? L.long : L.short };
};
let lastRefOpacity = 0.45;   // the see-through amount last chosen, kept while the app is open
let foregroundTooHeavy = false;   // the web view died with the foreground on: it stays off until the user turns it on again
// How this phone kept up the last time the view was moved: the page's quality levels while moving (0 full .. 3 low),
// one for looking around / walking and one for the time slider. Handed to the next page, so it starts where this one ended.
let lastLevels: { look: number; sun: number } | null = null;
type Perf = { ms: number; worst: number; quality: string };
// "9 ms a frame (worst 21) · quality full": the time one picture took while the view was last moved (under about
// 17 ms is as smooth as most screens show), and the quality the page drew at while moving (it is always full when still).
const perfLine = (p: Perf) => `${p.ms < 10 ? Math.round(p.ms * 10) / 10 : Math.round(p.ms)} ms a frame (worst ${Math.round(p.worst)}) · quality ${p.quality}`;
const CHUNK = 240000;
const ADD_FIRST = 'It is added to this stop as a shot first, on the real trip and its practice copy. ';
const TREE_CHUNK = 60000;   // the park-wide tree tiles' pieces (a multiple of 4)
// Wherever the Faroes photos / buildings are drawn (the agency's terms ask for the credit; ArcticDEM is CC-BY-4.0).
// Grand Teton winter colour (13 Nov 2026), when the region row has no credit text of its own.
const TETON_CREDIT = 'Ground colour: Copernicus Sentinel-2 (ESA), 30 Dec 2025. Aerial photos: USDA NAIP via USGS, July 2022, snow added.';
const FAROES_CREDIT = 'Heights, ground photos, buildings and water: Faroese Environment Agency, Umhvørvisstovan (DSM 2015; Myndakort, Bygningar, Topo; November 2026). House heights measured in the 2015 surface model.';   // base64 characters per message to the page; a multiple of 4

// The page's framing from a saved one: { yaw_deg, pitch_deg } (null = aim at the subject).
const pageFraming = (f: Framing | null) => (f ? { yaw_deg: f.heading, pitch_deg: f.pitch } : null);
// A framing's chip: "4×5 · 135", "6×17 · 90", "6×9", plus "portrait" when it is.
function chipName(f: Framing): string {
  const cam = camOf(f.lens), fo = focalOf(f.lens);
  const base = cam === '69' ? '6×9' : `${CAM_NAME[cam] ?? '4×5'} · ${fo ?? f.lens}`;
  return f.orient === 'portrait' ? `${base} · portrait` : base;
}
// "Framed 14 Nov · camera 6'0" up · photo placed · crop 3:2"
function framingDetail(f: Framing): string {
  return [f.at ? `Framed ${framedDay(f.at)}` : 'Framed', f.eye != null ? `camera ${feetIn(f.eye)} up` : '', f.photo ? 'photo placed' : '', f.crop ? `crop ${f.crop.ratio === 'custom' ? 'custom' : f.crop.ratio}` : ''].filter(Boolean).join(' · ');
}
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
// "14 Nov" (the phone's own date)
function framedDay(at: string): string {
  const d = new Date(at);
  return Number.isFinite(d.getTime()) ? `${d.getDate()} ${MONTHS[d.getMonth()]}` : '';
}

// Everything under the picture. In full screen it may take at most a third of the screen and scrolls inside that:
// with the tree note, the HD line and the walk row all showing, these lines once grew past the bottom bar and pushed
// Close and the time slider off the screen (emulator, 12 Nov 2026).
// Laptop version (web, a wide window; 23 Dec 2026): in full screen the controls stand in a column beside the picture
// instead of under it, so the picture keeps the window's whole height. Never true on the phone.
const SIDE_MIN_W = 1000;
const SIDE_W = 380;

function Below({ full, max, hide, side, children }: { full?: boolean; max: number; hide?: boolean; side?: boolean; children: React.ReactNode }) {
  if (hide) return null;
  if (!full) return <>{children}</>;
  if (side) return <ScrollView style={styles.sideCol} contentContainerStyle={styles.sideColIn} showsVerticalScrollIndicator={false}>{children}</ScrollView>;
  return <ScrollView style={{ maxHeight: max, flexGrow: 0 }} showsVerticalScrollIndicator={false} nestedScrollEnabled>{children}</ScrollView>;
}

export default function Sun3DPanel({ pair, tripId, stopId, sun, day0, height = 208, full, onJump, onFull, hdOn, onHd, photos, preview, addShot, overhead, others, onPickOther, eyeHeight, placeName }: Props) {
  const web = useRef<any>(null);
  const [phase, setPhase] = useState<Phase>('finding');
  const [region, setRegion] = useState<TerrainRegion | null>(null);
  const [near, setNear] = useState<TerrainNear | null>(null);
  const [b64, setB64] = useState<string | null>(null);
  const [nearB64, setNearB64] = useState<string | null>(null);
  const [detail, setDetail] = useState<TerrainDetail | null>(null);
  const [detailB64, setDetailB64] = useState<string | null>(null);
  const [maskB64, setMaskB64] = useState<string | null>(null);
  const [treesB64, setTreesB64] = useState<string | null>(null);
  const [waterB64, setWaterB64] = useState<string | null>(null);
  const [colorB64, setColorB64] = useState<string | null>(null);       // Faroes: the detail box's aerial photo
  const [bldB64, setBldB64] = useState<string | null>(null);
  const [brushB64, setBrushB64] = useState<string | null>(null);       // Yosemite: low brush (0.5-2 m), drawn with the trees           // Faroes: its building outlines
  const [nearColorB64, setNearColorB64] = useState<string | null>(null);   // Faroes: the fine box's aerial photo (Tetons: its winter colour)
  const [wideColorB64, setWideColorB64] = useState<string | null>(null);   // Tetons: the wide grid's winter colour (Sentinel-2)
  const [fallsB64, setFallsB64] = useState<string | null>(null);   // Yosemite: the region's waterfall ribbons (small JSON, sent after every 'ready')
  const [treeTiles, setTreeTiles] = useState<{ tiles: TerrainTreeTile[]; data: string[] } | null>(null);   // Tetons: the park-wide tree tiles in range
  const [wideTrees, setWideTrees] = useState(0);   // how many park-wide trees the page drew (0 = none)
  const [rangeBox, setRangeBox] = useState<{ r: TerrainRange; data: string } | null>(null);   // Tetons: the sharp range around the subject
  const [houseTiles, setHouseTiles] = useState<{ tiles: TerrainHouseTile[]; data: string[] } | null>(null);   // Tetons: the park-wide buildings in range
  const [rangeIn, setRangeIn] = useState(false);   // the page says it drew the sharp range
  const [housesIn, setHousesIn] = useState(0);     // how many buildings the page drew
  const [laser, setLaser] = useState(false);   // the foreground the page drew has a detail box (not only colour)
  const [photoFore, setPhotoFore] = useState(false);   // the page says it drew the Faroes photos / houses
  const [iceChoice, setIceChoice] = useState<boolean | null>(lastIce);   // null = the page's own default (frozen where the ground is snow)
  const [shapes, setShapes] = useState(false);   // the page says it is drawing the detail box
  const [foreBusy, setForeBusy] = useState(false);   // the foreground has been sent and the page has not answered yet
  // Progress (27 Nov 2026, bars instead of a bare "loading"): the plain view's files being downloaded (their bytes),
  // the page's own drawing stage ('send' = the files are being handed to the page, then its 'drawStage' messages),
  // the foreground's files and then its parts as the page reports each one done.
  const [loadFiles, setLoadFiles] = useState<TerrainFile[] | null>(null);
  const [drawStage, setDrawStage] = useState<'send' | 'unpack' | 'build'>('send');
  const [foreFiles, setForeFiles] = useState<TerrainFile[] | null>(null);
  const [foreProg, setForeProg] = useState<{ steps: string[]; done: string[]; within: number | null; n: number; at: number } | null>(null);
  const loadProg = useTerrainProgress(loadFiles);
  const foreFileProg = useTerrainProgress(foreFiles);
  const [foreground, setForegroundState] = useState(lastForeground);
  const [treesOn, setTreesState] = useState(lastTrees);
  const treesRef = useRef(lastTrees);
  treesRef.current = treesOn;
  const [lensId, setLensState] = useState(lastLens);
  const pickLens = LENSES.find(l => l.id === lensId) ?? LENSES[2];
  const focal = pickLens.f;
  const [frame, setFrameState] = useState<FrameMode>(lastFrame);
  // A shot made here by the first save (addShot): its new id stands in for the placeholder until the parent passes it,
  // so the view does not count it as another shot (no re-aim, no lens reset) when the id changes.
  const [made, setMade] = useState<{ from: string; id: string } | null>(null);
  const vid = made && made.from === pair.vantage_id ? made.id : pair.vantage_id;
  const ensureShot = useCallback(async (): Promise<string> => {
    if (!addShot) return vid;
    const id = await addShot();
    if (id !== pair.vantage_id) setMade({ from: pair.vantage_id, id });
    return id;
  }, [addShot, vid, pair.vantage_id]);
  const setLens = useCallback((id: string) => { lastLens = id; pickedFor = vid; setLensState(id); }, [vid]);
  const setFrame = useCallback((m: FrameMode) => { lastFrame = m; pickedFor = vid; setFrameState(m); }, [vid]);
  // The shot's saved framing (a save made on this phone first, sent or waiting, then the trip's sun plan).
  useShotSaves();   // re-render when a save is made, sent or dropped
  // Several framings on one shot (Phil, 24 Nov 2026): the default first (the one the shot opens with); a chip picks
  // which one the view, Reset and Save framing are about. Back to the default on another shot.
  const framings = framingsOf(vid === pair.vantage_id ? pair : { ...pair, vantage_id: vid });
  const [selS, setSelS] = useState<{ vid: string; i: number }>({ vid, i: 0 });
  const selI = selS.vid === vid ? Math.max(0, Math.min(selS.i, framings.length - 1)) : 0;
  const framing: Framing | null = framings[selI] ?? null;
  const [applyN, setApplyN] = useState(0);   // bumped when a chip (or a save) should put its framing on the view
  const framingsRef = useRef<Framing[]>(framings);
  framingsRef.current = framings;
  const framingRef = useRef<Framing | null>(framing);
  framingRef.current = framing;
  const queued = waitingFor(vid);   // saves of this shot still waiting for signal
  // A framed shot opens with its lens and frame box; another shot with the last ones chosen by hand.
  useEffect(() => {
    if (pickedFor === vid) return;   // the lens was just changed by hand for this shot (e.g. small view -> full screen)
    pickedFor = null;   // another shot: a hand pick on an earlier shot must not keep that shot from its saved lens and landscape / portrait later (Phil, 16 Nov 2026)
    const f = framingRef.current;
    if (f) {
      if (LENSES.some(l => l.id === f.lens)) setLensState(f.lens);
      setFrameState(f.orient === 'portrait' ? 'port' : 'land');
    } else { setLensState(lastLens); setFrameState(lastFrame); }
  }, [vid]);
  // What the page needs for the lens: focal length, the film's width and height as the camera is turned, box on / off.
  // Frame only (Phil, 17 Nov 2026): just what the lens sees, the rest of the picture black. Kept while the app is open.
  const [grid, setGridState] = useState<GridMode>(lastGrid);
  const nextGrid = useCallback(() => setGridState(g => { const n: GridMode = g === 'off' ? 'thirds' : g === 'thirds' ? 'chamonix' : 'off'; lastGrid = n; return n; }), []);
  const gridOn = grid !== 'off';
  const [frameOnly, setFrameOnlyState] = useState(lastFrameOnly);
  const setFrameOnly = useCallback((v: boolean) => { lastFrameOnly = v; setFrameOnlyState(v); }, []);
  const lens = useMemo(() => ({
    f: pickLens.f,
    fw: frame === 'port' ? pickLens.short : pickLens.long,
    fh: frame === 'port' ? pickLens.long : pickLens.short,
    box: frame !== 'off',
    only: frame !== 'off' && frameOnly,   // everything outside the frame box blacked out (older pages ignore it)
  }), [pickLens, frame, frameOnly]);
  const [lit, setLit] = useState<{ subjectLit: boolean; hereLit: boolean; up: boolean; trees: boolean } | null>(null);
  const [moments, setMoments] = useState<Moments | null>(null);
  const [look, setLook] = useState<number | null>(null);
  const pairIdRef = useRef(pair.vantage_id);
  pairIdRef.current = pair.vantage_id;
  const lookRef = useRef<{ yaw: number; pitch: number } | null>(null);   // where the view points now, to 0.01 deg (page's `look`)
  const splitSink = useRef<((m: any) => void) | null>(null);   // the split layer's own message handler, while it is mounted
  // Where you stand and look, kept through a restart of the view (Phil, 17 Nov 2026: switching the foreground off / on
  // restarts the page and put him back on the saved spot): per shot, cleared when another shot is shown.
  const placedRef = useRef<string | null>(null);   // the shot and pins last sent to the page (see the place effect)
  const keepRef = useRef<{ id: string; eye: { lat: number; lng: number } | null; view: { yaw: number; pitch: number } | null } | null>(null);
  const [lookTilt, setLookTilt] = useState<number | null>(null);   // the tilt to 0.1 deg, so a tilt-only change re-checks Save framing
  const [problem, setProblem] = useState<string | null>(null);
  const [perf, setPerf] = useState<Perf | null>(null);   // the last movement's frame time, as the page measured it (offline view)
  const booted = useRef(false);
  const sent = useRef(false);
  const foreSent = useRef(false);
  const [readyN, setReadyN] = useState(0);                   // counts the page's 'ready' messages (a restart that keeps 'ready')
  const readyNRef = useRef(0);
  readyNRef.current = readyN;
  const [gen, setGen] = useState(0);                         // bumped to start the web view afresh after it died
  const [heavy, setHeavy] = useState(foregroundTooHeavy);
  const loaded = useRef<string | null>(null);   // the files the plain view holds: "<region>|<fine box or nothing>"
  const colorLook = useRef<string | null>(null);  // the snow look the colour files held here are of (null = a row with one colour)
  const foreKinds = useRef({ w: false, n: false, d: false });   // which colour files the page was sent with the foreground
  const loadedDetail = useRef('');               // the detail box whose files are loaded (or loading) for this shot
  const loadedHouses = useRef<Set<string>>(new Set());   // the building tiles the page holds (by id)
  const nearUsed = useRef<TerrainNear | null>(null);
  const ready = phase === 'ready';
  // Walk mode (full screen, offline view): the arrows step the viewpoint; `at` is where it now stands.
  const [walking, setWalking] = useState(false);
  // walk mode's tap to go (Phil, 18 Nov 2026): a tap on the ground in the picture jumps the viewpoint there
  const [at, setAt] = useState<{ lat: number; lng: number; moved: number } | null>(null);
  const [jumps, setJumps] = useState(0);   // tap-to-go jumps that Back can undo
  const [walkNote, setWalkNote] = useState<string | null>(null);
  const [savingSpot, setSavingSpot] = useState(false);
  const [frameNote, setFrameNote] = useState<string | null>(null);   // a one-off line about the framing (else framedLine)
  const [savingFrame, setSavingFrame] = useState(false);
  const stepTimer = useRef<ReturnType<typeof setInterval> | null>(null);
  // Full screen runs edge to edge: the lines under the picture keep a margin from the sides of the phone.
  const pad = full ? styles.fullPad : null;
  const win = useWindowDimensions();
  const belowMax = Math.round(win.height * 0.33);
  const side = !!full && Platform.OS === 'web' && win.width >= SIDE_MIN_W;
  // HD: undefined = still asking whether it is there, null = not available
  const [hdCfg, setHdCfg] = useState<HdSetup | null | undefined>(undefined);
  const [hd, setHd] = useState<string | null>(null);      // Google's root tile set while the HD page is showing
  const [wantLocal, setWantLocal] = useState(false);
  const [hdNote, setHdNote] = useState<string | null>(null);
  const [hdLoading, setHdLoading] = useState(false);
  const [hdShown, setHdShown] = useState(false);   // the HD page says Google's picture is up (progress only)
  const hdRef = useRef<string | null>(null);
  hdRef.current = hd;
  const want = !overhead && (hdOn ?? wantLocal);   // (no HD from above)
  const setWant = useCallback((on: boolean) => { if (onHd) onHd(on); else setWantLocal(on); }, [onHd]);
  const savedLine = tripTerrainLine(useTripTerrain(tripId));
  // Reference photo (small view and full screen): 'card' = the small card, 'see' = see-through over the picture.
  // Phil, 16 Nov 2026: only the photo that belongs to this shot, never a pick of the stop's other photos. The shot's own
  // photo (scout_vantages.photo_id) when it has one; else the first photo the parent hands in (Find spot: the photo the
  // spot was found from); a shot with neither has no photo button.
  const ownRef: RefPhoto | null = pair.photo_id ? { id: pair.photo_id, storage_url: pair.photo_url ?? null }
    : (photos ?? []).find(p => p && (p.id || p.storage_url || p.base64_data)) ?? null;
  const refList = ownRef ? [ownRef] : [];   // small view too (Phil, 18 Nov 2026: pop the photo up without going full screen)
  const refKey = refList.map(p => p.id ?? p.storage_url ?? '').join('|');
  const [refMode, setRefMode] = useState<'off' | 'card' | 'see'>('off');
  const [refIdx, setRefIdx] = useState(0);
  const [refOpacity, setRefOpacityState] = useState(lastRefOpacity);
  // the see-through amount is kept on the phone (Phil, 16 Nov 2026: the photo button just toggles the overlay, at the
  // amount he last used)
  const setRefOpacity = useCallback((v: number) => {
    lastRefOpacity = v; setRefOpacityState(v);
    AsyncStorage.setItem(REF_OPACITY_KEY, String(v)).catch(() => {});
  }, []);
  useEffect(() => {
    if (refOpacityRead) return;
    AsyncStorage.getItem(REF_OPACITY_KEY).then(v => {
      refOpacityRead = true;
      const n = v == null ? NaN : Number(v);
      if (isFinite(n) && n > 0 && n <= 1) { lastRefOpacity = n; setRefOpacityState(n); }
    }).catch(() => {});
  }, []);
  const [topH, setTopH] = useState(40);   // the button row's height (it wraps): the card sits under it
  // Another stop's shot (next / previous) brings its own photos: start again at its first, or close when it has none.
  useEffect(() => { setRefIdx(0); if (!refKey) setRefMode('off'); }, [refKey]);
  // "Move photo" (pinch / drag the see-through photo to match the framing): on only while see-through; where the photo
  // sits is kept across photos and lenses and put back to fit when the photo is closed.
  const [refMove, setRefMove] = useState(false);
  // ---- Split (Phil, 24 Nov 2026, mockup docs/mockups/split_3d_mockup.png): full screen only, not over HD ----
  // Terrain: the page draws both halves in its one canvas (S3D.split; one terrain load, as the Overhead tab keeps one web
  // view at a time). Satellite: the web view takes the top part only and Google's satellite map (SplitMap) the rest.
  const [splitWant, setSplitWantState] = useState(lastSplit);
  const setSplitWant = useCallback((v: boolean) => { lastSplit = v; setSplitWantState(v); }, []);
  const [splitMode, setSplitModeState] = useState<SplitMode>(lastSplitMode);
  const setSplitMode = useCallback((m: SplitMode) => { lastSplitMode = m; setSplitModeState(m); }, []);
  const [splitFrac, setSplitFracState] = useState(lastSplitFrac);
  const [box, setBox] = useState<{ w: number; h: number } | null>(null);   // the picture's whole area (dp)
  const splitOn = !!full && splitWant && !hd && !overhead && !preview;
  const [belowShut, setBelowShutState] = useState(lastBelowShut);
  const setBelowShut = useCallback((v: boolean) => { lastBelowShut = v; setBelowShutState(v); }, []);
  const splitSat = splitOn && splitMode === 'satellite', splitTer = splitOn && splitMode === 'terrain';
  // Frame only on (Phil, 26 Nov 2026): every other button leaves the view; the view turns from anywhere, black included;
  // only the Frame only button stays, and tapping it again brings the rest back
  const clean = frame !== 'off' && frameOnly && !hd && !overhead && !preview;
  const setSplitFrac = useCallback((f: number) => { lastSplitFrac = f; setSplitFracState(f); }, []);
  const splitTop = splitOn && box ? Math.round(box.h * splitFrac) : 0;   // where the halves meet, dp from the top
  const mapH = splitOn && box ? box.h - splitTop : 0;                    // the lower half's height: the eye view's overlays sit above it
  // Ground glass (Phil, 16 Nov 2026): the picture and the shot's photo turned upside down and left-right (a 180 degree
  // turn), as a view camera's ground glass shows them, so he can frame without turning the phone. Buttons stay upright.
  // Full screen only; kept while stepping between shots.
  const [glass, setGlassState] = useState(lastGlass);
  const setGlass = useCallback((on: boolean) => { lastGlass = on; setGlassState(on); }, []);
  const glassOn = !!full && glass && !overhead && !splitOn;   // (not in split: the map would turn too)
  // The picture's size (dp): a photo placement saved with the framing (Phil, 18 Nov 2026) is put back on a view of
  // about the same size (full screen on the same phone), scaled to small differences; on another size it opens fitted.
  const [picRaw, setPic] = useState<{ w: number; h: number } | null>(null);
  // the eye view's own size: in Terrain split the web view covers both halves, so it is the top part of it
  const pic = useMemo(() => (splitTer && picRaw ? { w: picRaw.w, h: splitTop } : picRaw), [splitTer, picRaw, splitTop]);
  const savedPhoto = framing?.photo ?? null;
  const [shape, setShape] = useState<number | null>(() => photoShape.get(refKey) ?? null);
  useEffect(() => { setShape(photoShape.get(refKey) ?? null); }, [refKey]);
  const onPhotoSize = useCallback((w: number, h: number) => { photoShape.set(refKey, w / h); setShape(w / h); }, [refKey]);
  // the saved placement (screen points on the view it was saved on, with the framing's lens) -> on the scene
  const savedSc = ((): PhotoOnScene | null => {
    if (!savedPhoto || !shape || !refKey || savedPhoto.key !== refKey || !framing) return null;
    const l = lensOf(framing.lens, framing.orient);
    return l ? xfToScene({ s: savedPhoto.s, x: savedPhoto.x, y: savedPhoto.y }, savedPhoto.w, savedPhoto.h, l, shape) : null;
  })();
  const savedScKey = savedSc ? `${savedSc.x}|${savedSc.y}|${savedSc.wd}` : '';
  const [refSc, setRefSc] = useState<PhotoOnScene | null>(() => refScKept.get(refKey) ?? null);
  const [photoMoved, setPhotoMoved] = useState(false);   // moved since the framing was last saved: Save framing lights up
  // what the overlay draws: the scene placement turned into this view's points (fitted until one is known)
  const refXf: PhotoXf = refSc && pic && shape ? sceneToXf(refSc, pic.w, pic.h, lens, shape) : XF0;
  const setRefXf = useCallback((xf: PhotoXf) => {
    if (!pic || !shape) return;   // (the photo is on screen to be moved, so both are known)
    const sc = xfToScene(xf, pic.w, pic.h, lens, shape);
    refScKept.set(refKey, sc); setRefSc(sc); setPhotoMoved(true);
  }, [refKey, pic, shape, lens]);
  useEffect(() => { setRefSc(refScKept.get(refKey) ?? savedSc ?? null); setPhotoMoved(false); }, [refKey, savedScKey]);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (refMode !== 'see') setRefMove(false); }, [refMode]);
  // ---- Crop inside the frame box (Phil, 20 Nov 2026): saved with the framing; the print size is only a calculator ----
  const film = useMemo(() => ({ fw: lens.fw, fh: lens.fh }), [lens.fw, lens.fh]);
  const savedCrop = framing?.crop ?? null;
  const savedCropKey = savedCrop ? JSON.stringify(savedCrop) : '';
  const [crop, setCrop] = useState<FrameCrop | null>(() => refitCrop(savedCrop, film));
  const [cropOpen, setCropOpen] = useState(false);
  const [longIn, setLongIn] = useState(longInNow());
  useEffect(() => { let on = true; readLongIn().then(v => { if (on) setLongIn(v); }); return () => { on = false; }; }, []);
  const onLong = useCallback((v: number) => { setLongInStored(v); setLongIn(v); }, []);
  useEffect(() => { setCrop(refitCrop(savedCrop, film)); }, [vid, savedCropKey]);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setCrop(c => refitCrop(c, film)); }, [film]);   // turned landscape <-> portrait, or another lens's film
  useEffect(() => { if (frame === 'off') setCropOpen(false); }, [frame]);
  const pickCrop = useCallback((id: CropRatio | '4x5') => {
    if (id === '4x5') setCrop(null);
    else if (id === 'custom') setCrop(c => (c ? { ...c, ratio: 'custom' } : { ratio: 'custom', cx: 0.5, cy: 0.5, w: 0.8, h: 0.8 }));
    else setCrop(c => fitCrop(id, film, c?.cx ?? 0.5, c?.cy ?? 0.5));
  }, [film]);
  const cropKey = crop ? JSON.stringify(crop) : '';

  const run = useCallback((js: string) => { web.current?.injectJavaScript(`${js};true;`); }, []);
  const oh = useOverhead3D({ overhead, ready, run, full, onFull });
  // the stop's other stand spots in the picture (not from above: Overhead draws its own)
  const [othersOn, setOthersOnState] = useState(lastOthersOn);
  const setOthersOn = useCallback((v: boolean) => { lastOthersOn = v; setOthersOnState(v); }, []);
  const otherList = useMemo(() => (overhead ? [] : (others ?? []).filter(p => p.vantage_id !== pair.vantage_id && (Math.abs(p.v.lat - pair.v.lat) > 1e-6 || Math.abs(p.v.lng - pair.v.lng) > 1e-6))
    .map(p => ({ id: p.vantage_id, code: p.code ?? null, name: shotName(p), lat: p.v.lat, lng: p.v.lng }))), [overhead, others, pair.vantage_id, pair.v.lat, pair.v.lng]);
  const otherKey = JSON.stringify(otherList);
  // What the page's stand-spot markers say (their words, drawn on the canvas), for the screen-reader label below.
  const [othersSaid, setOthersSaid] = useState<string | null>(null);
  useEffect(() => {
    if (!ready || hd) return;
    run(`window.S3D.others && window.S3D.others(${otherKey})`);
    run(`window.S3D.othersOn && window.S3D.othersOn(${othersOn ? 'true' : 'false'})`);
  }, [ready, readyN, hd, otherKey, othersOn, run]);
  const pickOtherRef = useRef(onPickOther); pickOtherRef.current = onPickOther;
  // Camera height above the ground (Phil, 17 Nov 2026): walk mode raises it (over the trees, on the wall) or lowers it (low
  // shots), 0.3 to 3 m. Kept through restarts of the view; back to eye height (1.73 m, 5'8") on another shot.
  // a framed shot opens at the height saved with its framing (18 Nov 2026)
  const savedH = framing?.eye != null && isFinite(framing.eye) ? Math.max(CAM_MIN, Math.min(CAM_MAX, framing.eye)) : EYE_H;
  const startH = eyeHeight != null && isFinite(eyeHeight) ? Math.max(CAM_MIN, Math.min(CAM_MAX, eyeHeight)) : savedH;
  const [camH, setCamH] = useState(startH);
  const [groundFine, setGroundFine] = useState<boolean | null>(null);
  useEffect(() => { setCamH(startH); }, [pair.vantage_id, savedH]);   // (a framing that loads late brings its height)
  // sent at most every 150 ms while a button is held (a slow phone's view is not flooded), the last value always
  const camSent = useRef<{ t: number; timer: ReturnType<typeof setTimeout> | null }>({ t: 0, timer: null });
  useEffect(() => {
    if (!ready || hd || overhead) return;
    const send = () => { camSent.current.t = Date.now(); camSent.current.timer = null; run(`window.S3D.eyeHeight && window.S3D.eyeHeight(${camH.toFixed(3)})`); };
    const c = camSent.current, wait = 150 - (Date.now() - c.t);
    if (c.timer) clearTimeout(c.timer);
    if (wait <= 0) send(); else c.timer = setTimeout(send, wait);
  }, [ready, hd, overhead, camH, run]);
  useEffect(() => { if (ready) run(`window.S3D.tapGo && window.S3D.tapGo(${walking && full && !hd ? 'true' : 'false'})`); }, [ready, readyN, walking, full, hd, run]);
  const nudgeCamH = useCallback((d: number) => setCamH(h => Math.round(Math.max(CAM_MIN, Math.min(CAM_MAX, h + d)) * 10000) / 10000), []);
  // a tap = 1 inch; held, it keeps going and speeds up (Phil, 17 Nov 2026)
  const camTimer = useRef<ReturnType<typeof setInterval> | null>(null);
  const stopCamHold = useCallback(() => { if (camTimer.current) { clearInterval(camTimer.current); camTimer.current = null; } }, []);
  useEffect(() => stopCamHold, [stopCamHold]);
  useEffect(() => { if (camH <= CAM_MIN) stopCamHold(); }, [camH, stopCamHold]);
  const startCamHold = useCallback((dir: number) => {
    stopCamHold();
    nudgeCamH(dir * INCH);
    let held = 0, step = INCH;
    camTimer.current = setInterval(() => {
      held += 80;
      if (held < 400) return;
      step = Math.min(25, step * 1.12);   // from an inch up to 25 m a step after a few seconds
      nudgeCamH(dir * step);
    }, 80);
  }, [nudgeCamH, stopCamHold]);

  // Which terrain files this shot needs (the wide one for the stand spot, plus a fine box around the
  // stand spot when there is one), then the files themselves (from the phone when saved).
  const vLat = pair.v.lat, vLng = pair.v.lng, sLat = pair.s.lat, sLng = pair.s.lng;
  // every shot of the stop: the pieces are picked for the whole stop, so going shot to shot keeps the view (25 Nov 2026)
  const groupKey = JSON.stringify((others ?? []).map(p => [p.v.lat, p.v.lng, p.s.lat, p.s.lng]));
  const group = useMemo(() => (JSON.parse(groupKey) as number[][]).map(a => ({ stand: { lat: a[0], lng: a[1] }, subject: { lat: a[2], lng: a[3] } })), [groupKey]);
  useEffect(() => {
    let alive = true;
    (async () => {
      const stand = { lat: vLat, lng: vLng };
      const r = await regionFor(stand);
      const nr = r ? await nearForStop(r, stand, { lat: sLat, lng: sLng }, group) : null;
      if (!alive) return;
      if (!(r && loaded.current === `${r.id}|${nr?.id ?? ''}`)) {   // (same files: the page only gets the new view)
        loaded.current = null; loadedDetail.current = ''; nearUsed.current = null; booted.current = false; sent.current = false; foreSent.current = false;
        setPhase('finding'); setRegion(null); setNear(null); setB64(null); setNearB64(null); setDetail(null); setDetailB64(null); setMaskB64(null); setTreesB64(null); setWaterB64(null); setColorB64(null); setBldB64(null); setBrushB64(null); setNearColorB64(null); setWideColorB64(null); setShapes(false); setWideTrees(0); setRangeIn(false); setHousesIn(0); setLaser(false); setPhotoFore(false); setForeBusy(false); setLit(null); setMoments(null);
        if (!r) { setPhase('none'); return; }
        setFallsB64(null);
        { const fk = regionFalls(r); if (fk) terrainData(fk).then(fd => { if (alive && fd) setFallsB64(fd); }); }   // never holds the plain view up
        setLoadFiles(nr ? [r, nr] : [r]); setDrawStage('send');
        setPhase('loading');
        // The fine file is an extra: with a weak signal it gets 10 s, then the wide grid draws alone (the download carries on).
        const fine = nr ? Promise.race([terrainData(nr), new Promise<null>(res => setTimeout(() => res(null), 10000))]) : Promise.resolve(null);
        const [d, nd] = await Promise.all([terrainData(r), fine]);
        if (!alive) return;
        if (!d) { setPhase('failed'); return; }
        // No fine file (no signal the first time): the wide grid alone still draws, and the next shot tries again.
        loaded.current = `${r.id}|${nr && nd ? nr.id : ''}`; nearUsed.current = nr && nd ? nr : null;
        setRegion(r); setNear(nearUsed.current); setB64(d); setNearB64(nr && nd ? nd : null); setPhase('starting');
      }
      if (preview) return;   // Find spot's small picture: the plain terrain only (no foreground files, no restarts)
      // The foreground's files come behind the plain view, never before it: the detail box for this shot (it must sit
      // inside the fine box the page really has), its mask, the tree returns and the wide water; in the Faroes also the
      // detail box's photo and buildings, and the fine box's photo (which comes even without a detail box).
      const dt0 = await detailForStop(r, nearUsed.current, stand, { lat: sLat, lng: sLng }, group);
      await snowLooksReady();   // the snow look saved on the phone picks the colour files below (9 Dec 2026)
      const lk = r ? snowLookOf(r.id, snowLooksOf([r, nearUsed.current, dt0]))?.key ?? null : null;
      const nck = nearUsed.current ? nearColor(nearUsed.current) : null;
      const wck = r ? regionColor(r) : null;   // Tetons: the wide grid's winter colour, a foreground of its own
      const tts = r ? await treeTilesFor(r, stand) : [];   // Tetons: the park-wide tree tiles within reach of this stand spot
      const rg = r ? await rangeForStop(r, stand, { lat: sLat, lng: sLng }, group) : null;   // Tetons: the sharp range around the subject
      const hts = r ? await houseTilesForStop(r, stand, group) : [];   // Tetons: the building tiles within reach
      // (the tree tiles only by whether there are any: another shot of the same boxes keeps the page and its tiles, and
      // the page builds its trees again around the new stand spot; a few tiles at the 12 km edge may differ, no restart)
      // the building tiles by their set, not their order (sorted by distance, they changed order between two shots a few
      // hundred metres apart and the whole view restarted: Phil, 25 Nov 2026); a set the page already holds keeps it
      const hNew = hts.map(t => t.id).sort();
      const hKey = hNew.length && hNew.every(id => loadedHouses.current.has(id)) ? [...loadedHouses.current].sort().join(',') : hNew.join(',');
      // (the colours by the box they belong to, not their file: another snow look is swapped in place, never a restart)
      const key = `${dt0?.id ?? ''}|${nck ? nearUsed.current?.id : ''}|${wck && r ? r.id : ''}|${tts.length ? 'trees' : ''}|${rg?.id ?? ''}|${hKey}`;
      if (!alive || key === loadedDetail.current || (key === '|||||' && loadedDetail.current === '')) return;
      if (foreSent.current) {   // the page already holds another box's foreground: start it afresh for this one
        booted.current = false; sent.current = false; foreSent.current = false;
        setLit(null); setMoments(null); setLook(null); setShapes(false); setWideTrees(0); setRangeIn(false); setHousesIn(0); setPhotoFore(false); setForeBusy(false); setPhase(p => (p === 'ready' ? 'starting' : p)); setGen(g => g + 1);
      }
      loadedDetail.current = key;
      loadedHouses.current = new Set(hNew);
      setDetail(null); setDetailB64(null); setMaskB64(null); setTreesB64(null); setWaterB64(null); setColorB64(null); setBldB64(null); setBrushB64(null); setNearColorB64(null); setWideColorB64(null); setTreeTiles(null); setRangeBox(null); setHouseTiles(null);
      if (!dt0 && !nck && !wck && !tts.length && !rg && !hts.length) return;
      const mk = dt0 && detailMask(dt0), tk = dt0 && detailTrees(dt0), wk = dt0 && detailWater(dt0), ck = dt0 && detailColor(dt0), bk = dt0 && detailBuildings(dt0), sk = dt0 && detailBrush(dt0);
      // (progress only: every file the foreground needs, for the bar while they come down)
      setForeFiles([dt0, mk, tk, wk, ck, bk, sk, nck, wck, ...tts.map(treeTileFile), rg ? rangeFile(rg) : null, ...hts.map(houseTileFile)].filter((f): f is TerrainFile => !!f));
      const [dd, md, td, wd, cd, bd, ncd, wcd, sd] = await Promise.all([dt0 ? terrainData(dt0) : null, mk ? terrainData(mk) : null, tk ? terrainData(tk) : null, wk ? terrainData(wk) : null,
        ck ? terrainData(ck) : null, bk ? terrainData(bk) : null, nck ? terrainData(nck) : null, wck ? terrainData(wck) : null, sk ? terrainData(sk) : null]);
      // the tree tiles one at a time (a few hundred KB each): a tile that is not there (no signal) is simply left out
      const tds: { t: TerrainTreeTile; d: string }[] = [];
      for (const t of tts) { const d = await terrainData(treeTileFile(t)); if (!alive || loadedDetail.current !== key) return; if (d) tds.push({ t, d }); }
      const rgd = rg ? await terrainData(rangeFile(rg)) : null;
      const hds: { t: TerrainHouseTile; d: string }[] = [];
      for (const t of hts) { const d = await terrainData(houseTileFile(t)); if (!alive || loadedDetail.current !== key) return; if (d) hds.push({ t, d }); }
      if (!alive || loadedDetail.current !== key) return;
      setForeFiles(null);
      if (!dd && !ncd && !wcd && !tds.length && !rgd && !hds.length) { loadedDetail.current = ''; return; }   // not on the phone and no signal: tried again with the next shot
      setRangeBox(rg && rgd ? { r: rg, data: rgd } : null);
      setHouseTiles(hds.length ? { tiles: hds.map(x => x.t), data: hds.map(x => x.d) } : null);
      setNearColorB64(ncd); setWideColorB64(wcd); colorLook.current = lk;
      setTreeTiles(tds.length ? { tiles: tds.map(x => x.t), data: tds.map(x => x.d) } : null);
      if (dt0 && dd) { setMaskB64(md); setTreesB64(td); setWaterB64(wd); setColorB64(cd); setBldB64(bd); setBrushB64(sd); setDetailB64(dd); setDetail(dt0); }
    })();
    return () => { alive = false; setForeFiles(null); };   // (a run called off leaves no download bar behind)
  }, [vLat, vLng, sLat, sLng, preview, group]);

  const dayPath = useMemo(() => {
    const out: number[][] = [];
    for (let m = 0; m < 1440; m += 4) {
      const s = sunPosition(day0 + m * 60000, vLat, vLng);
      if (s.alt > -2.5) out.push([m, Math.round(s.az * 100) / 100, Math.round(s.alt * 100) / 100]);
    }
    return out;
  }, [day0, vLat, vLng]);

  // Is the HD picture there at all (online, deployed, under its daily cap)? One small call, remembered for 5 minutes.
  useEffect(() => {
    let alive = true;
    hdSetup().then(v => { if (alive) setHdCfg(v); });
    return () => { alive = false; };
  }, []);

  // Change between the offline page and the HD page: the web view is made anew, so everything it reported is cleared.
  const swap = useCallback((root: string | null) => {
    booted.current = false; sent.current = false;
    setLit(null); setMoments(null); setLook(null); setHdLoading(false); setHdShown(false); setProblem(null); setShapes(false); setWideTrees(0); setRangeIn(false); setHousesIn(0); setPhotoFore(false);
    setPhase(p => (p === 'ready' || p === 'error' ? 'starting' : p));
    setHd(root);
  }, []);
  useEffect(() => {
    if (!want) { if (hd) swap(null); return; }
    if (hd || !hdCfg) return;
    let alive = true;
    hdRoot().then(root => {
      if (!alive) return;
      if (root) { setHdNote(null); swap(root); }
      else { hdForget(); setHdNote("The HD picture isn't available right now."); setWant(false); }
    });
    return () => { alive = false; };
  }, [want, hd, hdCfg, swap, setWant]);
  // Foreground on / off: the page is started again with or without the detail box (off = exactly the page without it).
  const setForeground = useCallback((on: boolean) => {
    lastForeground = on; setForegroundState(on);
    if (on) { foregroundTooHeavy = false; setHeavy(false); foreSent.current = false; return; }   // on: sent to the page that is up (sendFore)
    if (hdRef.current) return;   // the HD page has no detail box: nothing to restart
    // off: the page is started afresh without it, so it draws exactly the plain view
    booted.current = false; sent.current = false; foreSent.current = false;
    setLit(null); setMoments(null); setLook(null); setShapes(false); setWideTrees(0); setRangeIn(false); setHousesIn(0); setPhotoFore(false); setForeBusy(false); setProblem(null);
    setPhase(p => (p === 'ready' || p === 'error' ? 'starting' : p)); setGen(g => g + 1);
  }, []);
  // Trees shown / hidden inside the foreground: the page only switches their visibility (no restart, no rebuild);
  // the sun times never use them, so first / last light stay exactly as they are.
  const setTrees = useCallback((on: boolean) => {
    lastTrees = on; treesRef.current = on; setTreesState(on);
    run(`window.S3D.trees && window.S3D.trees(${on ? 'true' : 'false'})`);
  }, [run]);
  // The foreground button's three states, in turn: everything -> buildings only (no trees) -> off -> everything.
  const cycleForeground = useCallback(() => {
    if (!foreground) { setForeground(true); return; }   // (trees are already back on: see below)
    if (treesOn) { setTrees(false); return; }
    lastTrees = true; treesRef.current = true; setTreesState(true);   // off; the next "on" is everything again
    setForeground(false);
  }, [foreground, treesOn, setForeground, setTrees]);
  const foreSay = !foreground ? 'off' : treesOn ? 'on' : 'buildings only, no trees';
  const refOn = !hd && !preview && refList.length > 0 && !overhead;   // (not on Find my spot's small lens previews)   // the photo button and card: offline view, the shot has a photo (small view and full screen)
  const refPhoto = refList[Math.min(refIdx, Math.max(0, refList.length - 1))] ?? null;
  const hasFore = (!!detail && !!detailB64) || !!nearColorB64 || !!wideColorB64 || !!treeTiles || !!rangeBox || !!houseTiles;   // a detail box, or a fine box's photo, or (Tetons) the wide winter colour or the park-wide trees
  const useDetail = (foreground || (!!overhead && !heavy)) && !hd && hasFore && !preview;   // from above: always (unless it proved too heavy)
  const useDetailRef = useRef(false);
  useDetailRef.current = useDetail;
  // Frozen lakes: still water drawn as snow-covered ice, rivers open. Default from the area's ground; a tap changes it in place.
  const iceOn = iceChoice ?? (region ? region.ground !== 'green' : true);
  const setIce = useCallback((on: boolean) => { lastIce = on; setIceChoice(on); run(`window.S3D.ice(${on ? 'true' : 'false'})`); }, [run]);
  // ---- Snow look (9 Dec 2026, Yosemite): other ground colours of the same boxes (color_alts), one per region, kept on
  // the phone (services/terrain.ts). A tap swaps the colour files in the page that is up (S3D.recolor): where you
  // stand, where you look and the lens stay. Only boxes with 2+ looks show the button; everything else is as before.
  const lookList = useMemo(() => (region ? snowLooksOf([region, near, detail]) : []), [region, near, detail]);
  const [lookKey, setLookKey] = useState<string | null>(null);
  const [lookNote, setLookNote] = useState<string | null>(null);
  useEffect(() => {
    if (!region) return;
    let alive = true;
    snowLooksReady().then(() => { if (alive) setLookKey(snowLookChoice(region.id)); });
    const off = onSnowLook((id, k) => { if (id === region.id) setLookKey(k); });   // the other panel (small view / full screen) too
    return () => { alive = false; off(); };
  }, [region]);
  const lookNow = lookList.find(a => a.key === (lookKey ?? (region ? snowLookChoice(region.id) : null))) ?? defaultLook(lookList);   // (the saved choice before its state has come; else the default look, 'typ')
  const lookSeq = useRef(0);
  const cycleLook = useCallback(() => {
    if (!region || lookList.length < 2) return;
    const i = lookList.findIndex(a => a.key === lookNow?.key);
    setLookNote(null);
    setSnowLook(region.id, lookList[(i + 1) % lookList.length].key);
  }, [region, lookList, lookNow]);
  // The colour files held here are of another look than the one chosen: fetch the chosen one's (from the phone when
  // saved) and, when the page already has the foreground, swap them in there. Before anything is loaded the loading
  // run above picks the chosen look itself.
  useEffect(() => {
    if (!region || !lookNow || lookList.length < 2 || colorLook.current === lookNow.key) return;
    if (!wideColorB64 && !nearColorB64 && !colorB64) return;
    const want = lookNow, seq = ++lookSeq.current, r = region, nr = near, dt = colorB64 ? detail : null;
    (async () => {
      const wf = wideColorB64 ? regionColor(r) : null, nf = nr && nearColorB64 ? nearColor(nr) : null, df = dt ? detailColor(dt) : null;
      const [w, n, d] = await Promise.all([wf ? terrainData(wf) : null, nf ? terrainData(nf) : null, df ? terrainData(df) : null]);
      if (seq !== lookSeq.current) return;   // another tap since
      if ((wf && !w) || (nf && !n) || (df && !d)) {   // not on the phone and no signal: back to the look that is drawn
        setLookNote(`The ${want.label.toLowerCase()} look isn't on this phone yet: it needs a signal once.`);
        if (colorLook.current) setSnowLook(r.id, colorLook.current);
        return;
      }
      colorLook.current = want.key;
      if (w) setWideColorB64(w);
      if (n) setNearColorB64(n);
      if (d) setColorB64(d);
      if (!foreSent.current) return;   // not sent yet: the foreground goes with the new colours
      const k = foreKinds.current;
      const feed = (data: string | null, kind: string) => { if (data) for (let i = 0; i < data.length; i += CHUNK) run(`window.S3D.chunk("${data.slice(i, i + CHUNK)}","${kind}")`); };
      run('window.S3D.recolor && window.S3D.recolor()');
      if (k.w) feed(w, 'recolor:w');
      if (k.n) feed(n, 'recolor:n');
      if (k.d) feed(d, 'recolor:d');
      run('window.S3D.recolorDone && window.S3D.recolorDone()');
    })();
  }, [region, near, detail, lookNow, lookList.length, wideColorB64, nearColorB64, colorB64, run]);
  // HD is wanted and on its way: the offline page is not started just to be replaced
  // (one that is already showing stays up until the HD page takes over)
  const holding = want && !hd && hdCfg !== null && phase !== 'ready';

  // Hand the page its place and the terrain once both the page and the file are there.
  const start = useCallback(() => {
    if (!booted.current || sent.current || !region || !b64) return;
    sent.current = true;
    const cfg = {
      n: region.n, north: region.north, south: region.south, west: region.west, east: region.east,
      W: region.width_m, D: region.depth_m, base: region.base_m, step: region.step_m, ground: region.ground,
      eye: pair.v, target: pair.s, focal, lens, inline: !full,
      near: !hd && near && nearB64
        ? { n: near.n, north: near.north, south: near.south, west: near.west, east: near.east, base: near.base_m, step: near.step_m }
        : undefined,
      ice: iceOn,
      view: (keepRef.current?.id === pair.vantage_id && keepRef.current.view ? { yaw_deg: keepRef.current.view.yaw, pitch_deg: keepRef.current.view.pitch } : null)
        ?? pageFraming(framingRef.current) ?? undefined,   // a restart keeps the view; else a framed shot opens on its framing
      start: keepRef.current?.id === pair.vantage_id && keepRef.current.eye ? keepRef.current.eye : undefined,   // a walked-to spot
      level: lastLevels ?? undefined,
      treeStyle: TREE_STYLE,   // how the laser trees are drawn (services/terrain.ts TREE_STYLE)
      ...regionLook(region.id),   // Yosemite: granite walls, green shrubs near the stand spot (older pages ignore it)
      trees: overhead ? true : treesRef.current,   // the foreground's trees shown or hidden (older pages ignore it)
      ...(hd && hdCfg ? { tiles: { base: hdCfg.base, draco: hdCfg.draco, root: hd } } : null),
    };
    setDrawStage('send');
    run(`window.S3D.init(${JSON.stringify(cfg)})`);
    for (let i = 0; i < b64.length; i += CHUNK) run(`window.S3D.chunk("${b64.slice(i, i + CHUNK)}")`);
    if (!hd && near && nearB64) for (let i = 0; i < nearB64.length; i += CHUNK) run(`window.S3D.chunk("${nearB64.slice(i, i + CHUNK)}","near")`);
    run('window.S3D.done()');
  // iceOn is read when the page starts; a later tap goes to the page directly (setIce), so it is not a reason to start again
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [region, near, b64, nearB64, pair.v, pair.s, focal, lens, full, run, hd, hdCfg]);
  useEffect(() => { start(); }, [start]);

  // The foreground (detail box, tree returns, water) goes to the page only once the plain view is up ('ready'): several
  // MB of text that must not stand between the user and a first picture. The page builds it in steps and answers
  // 'foreground' (ok, or dropped: the plain view then simply stays).
  const sendFore = useCallback(() => {
    if (foreSent.current || !useDetail) return;
    const det = detail && detailB64 ? detail : null, nc = near && nearB64 ? nearColorB64 : null;   // a fine-box photo needs the fine box in the page
    if (!det && !nc && !wideColorB64 && !treeTiles && !rangeBox && !houseTiles) return;
    foreSent.current = true; setForeBusy(true);
    // the parts in the order the page builds them, each ticked off by its own message (progress only)
    setForeProg({ steps: [rangeBox ? 'Mountains' : '', det || nc || wideColorB64 ? 'Close-up' : '', houseTiles ? 'Buildings' : '', treeTiles ? 'Trees' : ''].filter(Boolean),
      done: [], within: null, n: readyNRef.current, at: Date.now() });
    const fore = {
      detail: det ? {
        n: det.n, north: det.north, south: det.south, west: det.west, east: det.east, base: det.base_m, step: det.step_m,
        width: det.width_m ?? undefined, depth: det.depth_m ?? undefined, bare: det.bare ?? undefined,
        trees: treesB64 ? { bins: det.trees_bins ?? 64, bin: det.trees_bin_m ?? 0.6 } : undefined,
        leaf: detailLeaf(det) || undefined,
        brush: brushB64 && maskB64 ? true : undefined,   // older pages ignore it
      } : undefined,
      water: det && waterB64 ? { n: det.water_n, north: det.water_north, south: det.water_south, west: det.water_west, east: det.water_east } : undefined,
      ice: iceOn,
      canopy: treeTiles ? { tiles: treeTiles.tiles.map(t => ({ n: t.n, north: t.north, south: t.south, west: t.west, east: t.east, step: t.step_m, lod: t.lod ? 1 : 0 })), leaf: treeTilesLeaf(treeTiles.tiles) || undefined } : undefined,
      range: rangeBox ? { n: rangeBox.r.n, north: rangeBox.r.north, south: rangeBox.r.south, west: rangeBox.r.west, east: rangeBox.r.east, base: rangeBox.r.base_m, step: rangeBox.r.step_m } : undefined,
      houses: houseTiles ? { tiles: houseTiles.tiles.map(t => ({ north: t.north, south: t.south, west: t.west, east: t.east })) } : undefined,
    };
    run(`window.S3D.fore(${JSON.stringify(fore)})`);
    const feed = (data: string | null, kind: string) => { if (data) for (let i = 0; i < data.length; i += CHUNK) run(`window.S3D.chunk("${data.slice(i, i + CHUNK)}","${kind}")`); };
    if (rangeBox) feed(rangeBox.data, 'range');   // first: the page builds it first, right after the plain view
    if (det) { feed(detailB64, 'detail'); feed(maskB64, 'mask'); feed(treesB64, 'trees'); feed(waterB64, 'water'); feed(colorB64, 'color'); feed(bldB64, 'bld'); if (maskB64) feed(brushB64, 'brush'); }
    feed(nc, 'ncolor'); feed(wideColorB64, 'wcolor');
    foreKinds.current = { w: !!wideColorB64, n: !!nc, d: !!(det && colorB64) };
    if (houseTiles) houseTiles.data.forEach((d, i) => feed(d, `house:${i}`));
    // last: the page builds them after everything else. Smaller pieces: the page's engine frees pieces under ~128 KB
    // soon after use (young objects), bigger ones only at a full clean-up, and a trip's tiles are a few MB of text
    if (treeTiles) treeTiles.data.forEach((d, i) => { for (let k = 0; k < d.length; k += TREE_CHUNK) run(`window.S3D.chunk("${d.slice(k, k + TREE_CHUNK)}","canopy:${i}")`); });
    run('window.S3D.foreDone()');
  }, [useDetail, detail, detailB64, maskB64, treesB64, waterB64, colorB64, bldB64, brushB64, nearColorB64, wideColorB64, treeTiles, rangeBox, houseTiles, near, nearB64, iceOn, run]);
  useEffect(() => { if (ready) sendFore(); }, [ready, sendFore]);
  // The waterfall ribbons: to every page start (and when the file comes in after it), plain view or not; the HD page has none
  useEffect(() => { if (ready && fallsB64 && !hd) run(`window.S3D.falls && window.S3D.falls("${fallsB64}")`); }, [ready, readyN, fallsB64, hd, run]);
  // The page answers every foreground request within its own minute (drawn, or dropped). If no answer comes at all
  // (the request never reached the page), stop saying "loading" and say the plain view is what is shown.
  const [foreLost, setForeLost] = useState(false);
  const [about, setAbout] = useState(false);   // the long notes and credits, behind one link (Phil, 13 Nov 2026: "too much explanation text")
  useEffect(() => {
    if (!foreBusy) return;
    const t = setTimeout(() => { setForeBusy(false); setForeLost(true); }, 90000);
    return () => clearTimeout(t);
  }, [foreBusy]);
  useEffect(() => { if (shapes || !foreground) setForeLost(false); }, [shapes, foreground]);

  // The web view's own process died (Android: out of memory, or killed) or its graphics context went. With the
  // foreground on, that is the likely cause: start once more WITHOUT it, switch it off for this session and say so.
  // Without the foreground nothing is restarted: no loop.
  const onGone = useCallback(() => {
    if (hdRef.current) { hdForget(); setHdNote("The HD picture couldn't load. Showing the offline view."); setWant(false); return; }
    booted.current = false; sent.current = false; foreSent.current = false;
    setLit(null); setMoments(null); setLook(null); setShapes(false); setWideTrees(0); setRangeIn(false); setHousesIn(0); setPhotoFore(false); setForeBusy(false);
    if (useDetailRef.current) {
      lastForeground = false; foregroundTooHeavy = true;
      setForegroundState(false); setHeavy(true); setProblem(null); setPhase('starting'); setGen(g => g + 1);
    } else { setProblem('The 3D view stopped on this phone.'); setPhase('error'); }
  }, [setWant]);

  // a foreground part the page says it has finished (drawn or left out: either way it is over)
  const foreTick = useCallback((part: string) => setForeProg(p => p && !p.done.includes(part) ? { ...p, done: [...p.done, part], within: null } : p), []);
  const walkQ = useRef({ busy: 0, f: 0, r: 0 });   // walk steps in flight (see sendWalk)
  const walkAnsweredRef = useRef<() => void>(() => {});   // set by the walk code below (a step answered)
  const onMessage = useCallback((e: { nativeEvent: { data: string } }) => {
    let m: any = null;
    try { m = JSON.parse(e.nativeEvent.data); } catch { return; }
    if (!m || typeof m.type !== 'string') return;
    if (splitSink.current && (m.type === 'look' || m.type === 'overheadMe')) splitSink.current(m);   // (split only; look goes on below too)
    if (oh.onMessage(m)) return;
    if (m.type === 'boot') { booted.current = true; foreSent.current = false; setPerf(null); start(); }
    else if (m.type === 'perf') {
      if (m.levels && typeof m.levels.look === 'number' && typeof m.levels.sun === 'number') lastLevels = { look: m.levels.look, sun: m.levels.sun };
      if (typeof m.ms === 'number') setPerf({ ms: m.ms, worst: typeof m.worst === 'number' ? m.worst : m.ms, quality: typeof m.quality === 'string' ? m.quality : 'full' });
    }
    else if (m.type === 'ready') { setPhase('ready'); setReadyN(n => n + 1); }   // every page start gets the pins again
    else if (m.type === 'drawStage') { if (m.stage === 'unpack' || m.stage === 'build') setDrawStage(m.stage); }   // progress only
    else if (m.type === 'detail') { const k = DETAIL_STAGES.indexOf(String(m.stage)); if (k >= 0) setForeProg(p => p && { ...p, within: (k + 1) / (DETAIL_STAGES.length + 1) }); }
    else if (m.type === 'foreground') { foreTick('Close-up'); setShapes(!!m.ok); setLaser(!!(m.ok && m.detail)); setPhotoFore(!!(m.ok && m.colour)); setForeBusy(false); }   // not ok = the page dropped it and kept the plain view
    else if (m.type === 'wideTrees') { foreTick('Trees'); setWideTrees(m.ok && typeof m.trees === 'number' ? m.trees : 0); }   // not ok = left out, the rest stays
    else if (m.type === 'range') { foreTick('Mountains'); setRangeIn(!!m.ok); }   // not ok = left out, the view stays as it was
    else if (m.type === 'houses') { foreTick('Buildings'); setHousesIn(m.ok && typeof m.count === 'number' ? m.count : 0); setForeBusy(false); }   // the last stage before the trees
    else if (m.type === 'lost') onGone();
    else if (m.type === 'state') setLit({ subjectLit: !!m.subjectLit, hereLit: !!m.hereLit, up: !!m.up, trees: !!m.trees });
    else if (m.type === 'moments') setMoments({ firstSubject: m.firstSubject ?? null, lastSubject: m.lastSubject ?? null, firstHere: m.firstHere ?? null, lastHere: m.lastHere ?? null, trees: !!m.trees });
    else if (m.type === 'look') {
      setLook(typeof m.deg === 'number' ? m.deg : null);
      lookRef.current = typeof m.deg === 'number' ? { yaw: typeof m.yaw === 'number' ? m.yaw : m.deg, pitch: typeof m.pitch === 'number' ? m.pitch : 0 } : null;
      if (lookRef.current && !overhead) keepRef.current = { id: pairIdRef.current, eye: keepRef.current?.id === pairIdRef.current ? keepRef.current.eye : null, view: lookRef.current };
      setLookTilt(typeof m.pitch === 'number' ? Math.round(m.pitch * 10) / 10 : null);
    }
    else if (m.type === 'eye') {
      setAt({ lat: m.lat, lng: m.lng, moved: m.moved || 0 }); setWalkNote(null); walkAnsweredRef.current();
      if (typeof m.back === 'number') setJumps(m.back);
      if (typeof m.fine === 'boolean') setGroundFine(m.fine);
      if (!overhead) keepRef.current = { id: pairIdRef.current, eye: (m.moved || 0) > 0 ? { lat: m.lat, lng: m.lng } : null, view: keepRef.current?.id === pairIdRef.current ? keepRef.current.view : null };
    }
    else if (m.type === 'others') setOthersSaid(Array.isArray(m.shown) ? `${m.shown.join('; ')}${m.hidden ? ` (+${m.hidden} without words)` : ''}` : null);   // S15 / S21: read by the emulator
    else if (m.type === 'otherTap') { if (typeof m.id === 'string' && pickOtherRef.current) pickOtherRef.current(m.id); }
    else if (m.type === 'walk') { walkQ.current.busy = 0; walkQ.current.f = 0; walkQ.current.r = 0; setWalkNote(m.stopped === 'far' ? `That's as far as walk mode goes: ${m.max} m from your saved spot.` : m.stopped === 'sky' ? 'Tap the ground to jump there, not the sky.' : 'That is the edge of the saved terrain.'); }
    else if (m.type === 'hd') { setHdLoading(!!m.loading); setHdShown(!!m.shown); }
    else if (m.type === 'error') {
      if (hdRef.current) {
        // the HD page gave up (no signal, Google's session ran out, the phone's memory): back to the offline view
        hdForget();
        setHdNote("The HD picture couldn't load. Showing the offline view.");
        setWant(false);
      } else { setProblem(String(m.msg ?? '')); setPhase(p => (p === 'ready' ? p : 'error')); }
    }
  }, [start, setWant, onGone, oh.onMessage, foreTick]);

  // The sun follows the slider; the place and the day's first / last light follow the chosen shot.
  const az = sun.az, alt = sun.alt;
  useEffect(() => { if (ready) run(`window.S3D.sun(${az.toFixed(3)},${alt.toFixed(3)})`); }, [ready, az, alt, run]);
  useEffect(() => {
    if (!ready) return;
    setMoments(null);
    // After a restart of the view for the same shot and the same pins (foreground off / on), the page was started where
    // you had walked to and looking where you looked (keepRef in start()): sending the shot's spot again would put you
    // back on the saved spot (Phil, 17 Nov 2026), so only the day's path goes.
    const placed = `${vid}|${vLat}|${vLng}|${sLat}|${sLng}`;
    const kept = keepRef.current?.id === vid && (keepRef.current.eye || keepRef.current.view);
    if (!(kept && placedRef.current === placed)) run(`window.S3D.view(${vLat},${vLng},${sLat},${sLng},${JSON.stringify(pageFraming(framingRef.current))})`);
    placedRef.current = placed;
    run(`window.S3D.path(${JSON.stringify(dayPath)})`);
  }, [ready, vid, vLat, vLng, sLat, sLng, dayPath, run]);
  useEffect(() => { if (ready) run(`window.S3D.lens(${JSON.stringify(lens)})`); }, [ready, lens, run]);

  // ---- Walk mode ----
  // A new shot (or a saved move) puts the viewpoint back on the stand pin.
  useEffect(() => { setAt(null); setWalkNote(null); }, [vLat, vLng, sLat, sLng]);
  useEffect(() => { if (keepRef.current && keepRef.current.id !== pair.vantage_id) keepRef.current = null; }, [pair.vantage_id]);
  useEffect(() => { setFrameNote(null); }, [vid]);
  // A save of this shot that waited for signal and was then refused by the server: said once.
  useEffect(() => { const r = takeRefusal(vid); if (r) setFrameNote(`A save made with no signal was refused: ${r}`); });
  // When the walking stops, the day's first / last light is worked out again for where the viewpoint now stands.
  const atLat = at?.lat, atLng = at?.lng;
  useEffect(() => {
    if (!ready || atLat == null) return;
    const t = setTimeout(() => run(`window.S3D.path(${JSON.stringify(dayPath)})`), 500);
    return () => clearTimeout(t);
  }, [ready, atLat, atLng, dayPath, run]);
  const stopStepping = useCallback(() => { if (stepTimer.current) { clearInterval(stepTimer.current); stepTimer.current = null; } }, []);
  useEffect(() => stopStepping, [stopStepping]);
  // One press = 2 m; holding keeps walking, about 15 m a second.
  // Fine steps (Phil, 16 Nov 2026): a tap moves 25 cm; held, it starts walking after a moment and speeds up to 2 m a
  // step (~15 m a second). (f, r) give the direction: forward / back and right / left.
  // One walk step in flight at a time (emulator run 1, 16 Nov 2026: a held arrow sent a step every 100-130 ms while a
  // slow phone drew one frame a second, and the app stopped answering); steps that come in meanwhile are added up and
  // go as one when the page says where it now stands (its 'eye' message), or after 1.5 s at the most.
  const sendWalk = useCallback((df: number, dr: number) => {
    const q = walkQ.current;
    if (q.busy && Date.now() - q.busy < 1500) { q.f += df; q.r += dr; return; }
    q.busy = Date.now();
    run(`window.S3D.walk(${(df + q.f).toFixed(3)},${(dr + q.r).toFixed(3)})`);
    q.f = 0; q.r = 0;
  }, [run]);
  const walkAnswered = useCallback(() => {
    const q = walkQ.current; q.busy = 0;
    if (q.f || q.r) sendWalk(0, 0);
  }, [sendWalk]);
  walkAnsweredRef.current = walkAnswered;
  const startStepping = useCallback((f: number, r: number) => {
    stopStepping();
    const go = (m: number) => sendWalk(f * m, r * m);
    go(FINE_STEP);
    let size = FINE_STEP, held = 0;
    stepTimer.current = setInterval(() => {
      held += 100;
      if (held < 400) return;   // a tap is just the one fine step
      size = Math.min(WALK_STEP, size * 1.18);
      go(size);
    }, 100);
  }, [sendWalk, stopStepping]);
  // Leaving walk mode keeps the view where it walked to (Phil, 16 Nov 2026); "Back to my spot" in walk mode goes back.
  const leaveWalk = useCallback(() => { stopStepping(); setWalking(false); setWalkNote(null); }, [stopStepping]);
  const canSaveSpot = !!(tripId && stopId && at && at.moved >= 0.5);
  // Save framing greys out while the view is exactly the saved framing, like Save as my spot (Phil, 16 Nov 2026).
  const frameUnchanged = (() => {
    const lk = lookRef.current;
    if (!framing || addShot || !lk) return false;
    const dh = Math.abs(((((lk.yaw - framing.heading) % 360) + 540) % 360) - 180);
    return dh < 0.3 && Math.abs(lk.pitch - framing.pitch) < 0.3 && framing.lens === pickLens.id
      && framing.orient === (frame === 'port' ? 'portrait' : 'landscape') && !photoMoved && Math.abs(camH - savedH) < 0.005
      && cropKey === (() => { const c = refitCrop(framing.crop ?? null, film); return c ? JSON.stringify(c) : ''; })();
  })();
  void lookTilt;   // (read so the tilt state re-renders this check)
  const saveSpot = useCallback(() => {
    if (!tripId || !stopId || !at) return;
    const spot = at;
    Alert.alert(
      'Move your stand spot here?',
      `${addShot ? ADD_FIRST : ''}This shot's stand spot moves ${at.moved} m to where you are standing in the view. The sun times and the planner follow. It changes the shot on every trip that uses it, practice copies included.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Move it', onPress: async () => {
            setSavingSpot(true);
            try {
              const id = await ensureShot();
              const r = await saveShot({ kind: 'move', tripId, stopId, vantageId: id, lat: spot.lat, lng: spot.lng, at: new Date().toISOString() });
              setWalkNote(r === 'queued' ? null : 'Saved: this is now your stand spot for the shot.');   // waiting: the line below says so
            }
            catch (e: any) { setWalkNote(`Couldn't save the spot: ${e?.message || 'try again'}`); }
            finally { setSavingSpot(false); }
          },
        },
      ],
    );
  }, [tripId, stopId, at, addShot, ensureShot]);

  // ---- Framing ----
  const canFrame = !!(tripId && stopId);
  // The framing the view shows now. photo / crop undefined = as the framing it replaces had them.
  const buildFraming = useCallback((base: Framing | null): { f: Framing; withPhoto: boolean } | null => {
    const lk = lookRef.current;
    if (!lk) return null;
    const f: Framing = {
      heading: Math.round((((lk.yaw % 360) + 360) % 360) * 100) / 100, pitch: Math.round(lk.pitch * 100) / 100,
      lens: pickLens.id, orient: frame === 'port' ? 'portrait' : 'landscape', at: new Date().toISOString(),
      eye: Math.abs(camH - EYE_H) < 0.005 ? null : Math.round(camH * 10000) / 10000,   // camera height goes with the framing
    };
    // the photo goes with the framing when it is on screen or was moved; else the saved placement (if any) stays
    // (only a placement with real numbers: a NaN went to the server as null and broke later saves, 25 Nov 2026)
    const withPhoto = !!(refKey && pic && (refMode === 'see' || photoMoved)) && [refXf.s, refXf.x, refXf.y, pic?.w, pic?.h].every(v => typeof v === 'number' && Number.isFinite(v));
    if (withPhoto && pic) f.photo = { key: refKey, s: refXf.s, x: refXf.x, y: refXf.y, w: pic.w, h: pic.h };
    else f.photo = base?.photo ?? null;
    f.crop = crop ?? null;   // the crop goes with the framing; null = none
    return { f, withPhoto };
  }, [pickLens, frame, refKey, pic, refMode, photoMoved, refXf, camH, crop]);
  // Writes the shot's whole list of framings (the default first) and shows framing `show` of it.
  const commitFramings = useCallback(async (list: Framing[], show: number, note: string | null) => {
    if (!tripId || !stopId) return;
    setSavingFrame(true);
    try {
      const id = await ensureShot();
      // an incomplete photo placement on any framing goes as none, never as a broken one
      const tidy = list.map(f => (f.photo && (typeof f.photo.key !== 'string' || ![f.photo.s, f.photo.x, f.photo.y, f.photo.w, f.photo.h].every(v => typeof v === 'number' && Number.isFinite(v))) ? { ...f, photo: null } : f));
      await saveShot({ kind: 'frames', tripId, stopId, vantageId: id, list: tidy });
      setSelS({ vid: id, i: show });
      setPhotoMoved(false);
      pickedFor = null;   // the saved framing (lens, landscape / portrait) is what this shot opens with from now on
      if (!list.length) run('window.S3D.view(null)');
      else setApplyN(n => n + 1);   // the view shows framing `show` (later re-aims, e.g. walk's home, keep it)
      setFrameNote(note);   // null: the chips (or a waits-for-signal line) say the rest
    } catch (e: any) { setFrameNote(`Couldn't save the framing: ${e?.message || 'try again'}`); }
    finally { setSavingFrame(false); }
  }, [tripId, stopId, ensureShot, run]);   // eslint-disable-line react-hooks/exhaustive-deps
  const saveFraming = useCallback(() => {
    if (!tripId || !stopId) return;
    const b = buildFraming(framingRef.current);
    if (!b) return;
    const { f, withPhoto } = b;
    const tilt = Math.abs(f.pitch) < 0.5 ? 'level' : `tilted ${f.pitch > 0 ? 'up' : 'down'} ${Math.abs(f.pitch).toFixed(1)}°`;
    Alert.alert(
      'Save this framing?',
      `${addShot ? ADD_FIRST : ''}${framingsRef.current.length > 1 && selI > 0 ? `${chipName(framingsRef.current[selI])} will look` : 'The shot will open looking'} ${compassPoint(f.heading)} ${Math.round(f.heading)}°, ${tilt}, ${pickLens.f} mm on ${pickLens.format}, ${f.orient}${f.eye != null ? `, camera ${feetIn(f.eye)} up` : ''}${crop ? `, cropped ${cropName(crop, film)}` : ''}.${withPhoto ? ' Your photo stays where you put it.' : ''} It changes the shot on every trip that uses it, practice copies included.`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Save', onPress: () => {
            const list = framingsRef.current.slice();
            if (list.length) list[selI] = f; else list.push(f);
            commitFramings(list, list.length > 1 ? selI : 0, null);
          },
        },
      ],
    );
  }, [tripId, stopId, pickLens, addShot, crop, film, buildFraming, commitFramings, selI]);
  // "+": the view as it is now becomes another framing of this shot (the default stays first).
  const addFraming = useCallback(() => {
    if (!tripId || !stopId) return;
    const b = buildFraming(null);
    if (!b) return;
    const list = [...framingsRef.current, b.f];
    if (list.length > 8) { setFrameNote('A shot keeps at most 8 framings.'); return; }
    Alert.alert('Add another framing?', `${chipName(b.f)}, looking ${compassPoint(b.f.heading)} ${Math.round(b.f.heading)}°. It is added to this shot on every trip that uses it, practice copies included.`, [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Add', onPress: () => { commitFramings(list, list.length - 1, null); } },
    ]);
  }, [tripId, stopId, buildFraming, commitFramings]);
  const aimAtSubject = useCallback(() => {
    run('window.S3D.view(null)');
    setFrameNote(framingRef.current ? 'Aimed at the subject. Your saved framing is kept.' : null);
  }, [run]);
  // Reset framing (Phil, 18 Nov 2026): back to the last saved framing (direction, tilt, lens, landscape / portrait and,
  // when one was saved with it, where the photo sat), instead of aiming at the subject.
  const resetFraming = useCallback((quiet?: boolean) => {
    const f = framingRef.current;
    if (!f) return;
    pickedFor = null;
    if (LENSES.some(l => l.id === f.lens)) setLensState(f.lens);
    setFrameState(f.orient === 'portrait' ? 'port' : 'land');
    run(`window.S3D.view(${JSON.stringify(pageFraming(f))})`);
    if (savedSc) { refScKept.set(refKey, savedSc); setRefSc(savedSc); }
    setCamH(savedH);
    const fl = lensOf(f.lens, f.orient);
    setCrop(refitCrop(f.crop ?? null, fl ? { fw: fl.fw, fh: fl.fh } : film));
    setPhotoMoved(false);
    if (quiet !== true) setFrameNote('Back to your saved framing.');
  }, [run, savedSc, refKey, savedH, film]);
  // A chip: show that framing (view, lens, landscape / portrait, height, crop, photo), once this render has its values.
  const resetRef = useRef(resetFraming);
  resetRef.current = resetFraming;
  useEffect(() => { if (applyN) resetRef.current(true); }, [applyN]);
  const pickFraming = useCallback((i: number) => { setSelS({ vid, i }); setApplyN(n => n + 1); setFrameNote(null); }, [vid]);
  // Long press on a chip: open the shot with it, or delete it.
  const chipMenu = useCallback((i: number) => {
    if (!tripId || !stopId) return;
    const list = framingsRef.current;
    const f = list[i];
    if (!f) return;
    const buttons: { text: string; style?: 'cancel' | 'destructive'; onPress?: () => void }[] = [{ text: 'Cancel', style: 'cancel' }];
    if (i > 0) buttons.push({ text: 'Open the shot with it', onPress: () => { commitFramings([f, ...list.filter((_, k) => k !== i)], 0, `The shot opens with ${chipName(f)} now.`); } });
    buttons.push({
      text: 'Delete', style: 'destructive', onPress: () => {
        const rest = list.filter((_, k) => k !== i);
        commitFramings(rest, 0, rest.length ? 'Framing deleted.' : 'Framing deleted: the shot opens aimed at the subject.');
      },
    });
    Alert.alert(chipName(f), `${framingDetail(f)}${i === 0 ? '\nThe shot opens with this one.' : ''}\nChanges the shot on every trip that uses it, practice copies included.`, buttons);
  }, [tripId, stopId, commitFramings]);
  // the line over the buttons: a one-off note, a save waiting for signal, or nothing framed yet (else the chips say it)
  const framedLine = queued.frame ? 'Saved on the phone, sends when you have signal.'
    : addShot ? 'Not a shot yet: saving adds it'
    : framing ? null
    : 'Not framed yet';
  const lineText = frameNote ?? framedLine;

  const waiting = phase === 'finding' ? 'Finding the terrain for this spot…'
    : phase === 'loading' ? 'Getting the terrain (once, a few MB)…'
    : phase === 'starting' ? (holding || hd ? 'Getting the HD picture…' : 'Drawing the terrain…')
    : phase === 'none' ? 'No 3D terrain for this area yet.'
    : phase === 'failed' ? "Couldn't get the terrain. It needs a signal the first time."
    : null;
  // The cover's bar (not for HD, nor once there is nothing to wait for): Finding -> Getting (bytes on the phone of the
  // view's files) -> Drawing (handing the files to the page, then the page's own 'drawStage' messages).
  // HD: what the panel itself sees, as steps (the HD page's bundle can't be rebuilt here, so no counts from inside it):
  // asking the door for Google's root tile set, the HD page starting, Google's tiles until the first picture, more tiles.
  const hdStep = want && !hd && hdCfg ? 0 : !hd ? -1 : !ready ? 1 : !hdShown ? 2 : hdLoading ? 3 : -1;
  const hdBar = hdStep >= 0 ? { steps: HD_STEPS, step: hdStep, within: null, text: HD_STEPS[hdStep] } : null;
  const coverProg = hd || holding ? (hdBar ? { step: hdBar.step, within: null, text: '', steps: HD_STEPS } : null)
    : phase === 'finding' ? { step: 0, within: null, text: '' }
    : phase === 'loading' ? { step: 1, within: loadProg && loadProg.total ? loadProg.got / loadProg.total : null,
                              text: loadProg && loadProg.total ? `${mbText(loadProg.got)} of ${mbText(loadProg.total)} MB` : '' }
    : phase === 'starting' ? { step: 2, within: drawStage === 'send' ? 0 : drawStage === 'unpack' ? 1 / 3 : 2 / 3,
                               text: drawStage === 'send' ? 'Handing over' : drawStage === 'unpack' ? 'Unpacking' : 'Building' }
    : null;
  // The foreground's bar under a ready view: its files coming down, then its parts as the page finishes each one.
  const foreShown = ready && !hd && !preview && foreground;
  const fp = foreProg && foreProg.n === readyN && foreProg.done.length < foreProg.steps.length && Date.now() - foreProg.at < 90000 ? foreProg : null;
  const foreBar = !foreShown ? null
    : foreFiles && foreFileProg && foreFileProg.total && foreFileProg.got < foreFileProg.total
      ? { steps: ['Getting files', 'Building'], step: 0, within: foreFileProg.got / foreFileProg.total, text: `Getting files  ·  ${mbText(foreFileProg.got)} of ${mbText(foreFileProg.total)} MB` }
    : fp ? (() => { const i = fp.steps.findIndex(x => !fp.done.includes(x)); return { steps: fp.steps, step: i, within: fp.steps[i] === 'Close-up' ? fp.within : null, text: fp.steps[i] }; })()
    : null;
  const left = hd ? hdLeftThisMonth() : null;
  const leftToday = hd ? hdLeftToday() : null;
  // the subject in words ("the Grand", "Mount Moran"), never a shot name like "main" (walk-through S13)
  const subject = subjectName(pair, placeName);
  const chips: { label: string; minute: number | null }[] = moments ? [
    { label: `First sun on ${subject}`, minute: moments.firstSubject },
    { label: 'Sun reaches you', minute: moments.firstHere },
    { label: 'You lose the sun', minute: moments.lastHere },
    { label: `Last sun on ${subject}`, minute: moments.lastSubject },
  ] : [];
  // until the sharp mountains are in, the sun line is worked out on the coarse wide grid and can still change
  const rough = !!rangeBox && foreground && !rangeIn && !hd;

  // the reference photo and the crop over the eye view (a fragment: the plain view's tree is exactly as before split)
  const eyeOverlays = (
    <>
      {refOn && refMode === 'see' && refPhoto ? <RefPhotoGhost photo={refPhoto} opacity={refOpacity} xf={refXf} move={refMove} onXf={setRefXf} onSize={onPhotoSize} /> : null}
      {frame !== 'off' && pic && !overhead && !preview ? (
        <CropOverlay pic={pic} unit={unitPx(pic.w, pic.h, lens)} lens={lens} crop={crop} editing={!!full && cropOpen} only={!!lens.only} flip={glassOn} longIn={longIn} onChange={setCrop} />
      ) : null}
      {grid === 'thirds' && pic && !overhead && !preview && !hd ? <GridOverlay pic={pic} unit={unitPx(pic.w, pic.h, lens)} lens={lens} crop={frame !== 'off' ? crop : null} box={frame !== 'off'} /> : null}
      {grid === 'chamonix' && pic && !overhead && !preview && !hd ? <ChamonixOverlay pic={pic} unit={unitPx(pic.w, pic.h, lens)} lens={lens} /> : null}
    </>
  );
  const topRowEl = (
        <View style={[styles.topRow, !full ? styles.topRowAbove : null, preview || overhead || clean ? { display: 'none' } : null]} pointerEvents="box-none" onLayout={e => setTopH(Math.round(e.nativeEvent.layout.height))}>
          {/* Camera, then lens (Phil, 23 Nov 2026): 4x5 and 6x17 are backs on the same camera with the same four lenses;
              the Fuji 6x9 is its own camera with a fixed 90 mm, so it has no lens choice */}
          <View style={styles.camRow}>
            <View style={styles.lens} accessibilityRole="tablist">
              {CAMERAS.map(c => (
                <TouchableOpacity
                  key={c.id}
                  onPress={() => setLens(lensFor(c.id, focalOf(lensId) ?? lastFocal))}
                  style={[styles.lensBtn, camChip(lensId) === c.id && styles.lensOn]}
                  accessibilityRole="tab"
                  accessibilityState={{ selected: camChip(lensId) === c.id }}
                  accessibilityLabel={c.say}
                >
                  <Text style={[styles.lensText, camChip(lensId) === c.id && styles.lensTextOn]}>{c.label}</Text>
                </TouchableOpacity>
              ))}
            </View>
            {camOf(lensId) !== '69' ? (
              <View style={styles.lens} accessibilityRole="tablist">
                {FOCALS.map(n => (
                  <TouchableOpacity
                    key={n}
                    onPress={() => { lastFocal = n; setLens(lensFor(camOf(lensId), n)); }}
                    style={[styles.lensBtn, focalOf(lensId) === n && styles.lensOn]}
                    accessibilityRole="tab"
                    accessibilityState={{ selected: focalOf(lensId) === n }}
                    accessibilityLabel={`${n} millimetre lens${CAM_SAY[camOf(lensId)] ?? ''}`}
                  >
                    <Text style={[styles.lensText, focalOf(lensId) === n && styles.lensTextOn, coverOf(LENSES.find(l => l.id === lensFor(camOf(lensId), n))) === 'no' && styles.lensNoCover]}>{n}</Text>
                  </TouchableOpacity>
                ))}
              </View>
            ) : null}
            {/* 4x10 (Phil, 24 Dec 2026): a setting of the 8x10, shown only while the 8x10 is chosen */}
            {camChip(lensId) === '810' ? (
              <View style={styles.lens}>
                <TouchableOpacity
                  onPress={() => setLens(lensFor(camOf(lensId) === '410' ? '810' : '410', focalOf(lensId) ?? lastFocal))}
                  style={[styles.lensBtn, camOf(lensId) === '410' && styles.lensOn]}
                  accessibilityRole="switch"
                  accessibilityState={{ checked: camOf(lensId) === '410' }}
                  accessibilityLabel="4 by 10: half of the 8 by 10 sheet"
                >
                  <Text style={[styles.lensText, camOf(lensId) === '410' && styles.lensTextOn]}>4×10</Text>
                </TouchableOpacity>
              </View>
            ) : null}
          </View>
          <View style={styles.rightBtns}>
            {full && !hd && !overhead && !preview && ready ? (
              <TouchableOpacity
                onPress={() => setSplitWant(!splitWant)}
                style={[styles.fullBtn, splitWant && styles.splitOn]}
                accessibilityRole="switch"
                accessibilityState={{ checked: splitWant }}
                accessibilityLabel={splitWant ? 'Split view: on. Tap for the 3D view alone' : 'Split view: the 3D view over the map from above'}
                hitSlop={6}
              >
                <SplitIcon on={splitWant} />
              </TouchableOpacity>
            ) : null}
            {hdCfg && region && b64 ? (
              <TouchableOpacity
                onPress={() => { setHdNote(null); setWant(!want); }}
                style={[styles.hdBtn, want && styles.lensOn]}
                accessibilityRole="switch"
                accessibilityState={{ checked: want }}
                accessibilityLabel="HD picture from Google. Needs a signal."
                hitSlop={6}
              >
                <Text style={[styles.lensText, want && styles.lensTextOn]}>HD</Text>
              </TouchableOpacity>
            ) : null}
            {full && !hd && ready ? (
              <TouchableOpacity
                onPress={() => (walking ? leaveWalk() : setWalking(true))}
                style={[styles.fullBtn, walking && styles.lensOn]}
                accessibilityRole="switch"
                accessibilityState={{ checked: walking }}
                accessibilityLabel="Walk mode: move your viewpoint"
                hitSlop={6}
              >
                <Ionicons name="walk-outline" size={18} color={walking ? '#000000' : '#ffffff'} />
              </TouchableOpacity>
            ) : null}
            <TouchableOpacity
              onPress={() => setFrame(FRAME_NEXT[frame])}
              style={[styles.fullBtn, frame !== 'off' && styles.lensOn]}
              accessibilityRole="button"
              accessibilityLabel={`4x5 frame box: ${FRAME_SAY[frame]}. Tap to change.`}
              hitSlop={6}
            >
              <Ionicons name={frame === 'port' ? 'tablet-portrait-outline' : frame === 'land' ? 'tablet-landscape-outline' : 'scan-outline'} size={17} color={frame !== 'off' ? '#000000' : '#ffffff'} />
            </TouchableOpacity>
            {full && frame !== 'off' ? (
              <TouchableOpacity
                onPress={() => setCropOpen(!cropOpen)}
                style={[styles.hdBtn, cropOpen && styles.lensOn]}
                accessibilityRole="button"
                accessibilityState={{ selected: cropOpen }}
                accessibilityLabel={`Crop: ${crop ? cropName(crop, film) : 'none'}. Tap to ${cropOpen ? 'close' : 'change'}`}
                hitSlop={6}
              >
                <Text style={[styles.lensText, cropOpen && styles.lensTextOn]}>{crop ? cropName(crop, film) : 'Crop'}</Text>
              </TouchableOpacity>
            ) : null}
            {frame !== 'off' && !hd ? (
              <TouchableOpacity
                onPress={() => setFrameOnly(!frameOnly)}
                style={[styles.fullBtn, frameOnly && styles.lensOn]}
                accessibilityRole="button"
                accessibilityState={{ selected: frameOnly }}
                accessibilityLabel={frameOnly ? 'Frame only: on. Tap to see around the frame' : 'Frame only: off. Tap to black out everything outside the frame'}
                hitSlop={6}
              >
                <Ionicons name="crop-outline" size={17} color={frameOnly ? '#000000' : '#ffffff'} />
              </TouchableOpacity>
            ) : null}
            {!hd ? (
              <TouchableOpacity
                onPress={nextGrid}
                style={[styles.fullBtn, gridOn && styles.lensOn]}
                accessibilityRole="button"
                accessibilityState={{ selected: gridOn }}
                accessibilityLabel={grid === 'off' ? 'Grid lines: off. Tap for thirds' : grid === 'thirds' ? 'Grid lines: thirds. Tap for the Chamonix screen' : 'Grid lines: Chamonix screen. Tap to hide'}
                hitSlop={6}
              >
                {grid === 'chamonix' ? <Text style={[styles.lensText, { color: '#000000', fontSize: 12 }]}>CH</Text>
                  : <Ionicons name="grid-outline" size={17} color={gridOn ? '#000000' : '#ffffff'} />}
              </TouchableOpacity>
            ) : null}
            {hasFore && !hd ? (
              <TouchableOpacity
                onPress={cycleForeground}
                style={[styles.fullBtn, foreground && styles.lensOn]}
                accessibilityRole="switch"
                accessibilityState={{ checked: foreground }}
                accessibilityLabel={`Foreground (trees and buildings near you): ${foreSay}${foreground ? (shapes ? ', showing' : foreBusy ? ', loading' : '') : ''}. Tap to change.`}
                hitSlop={6}
              >
                <Ionicons name={foreground && !treesOn ? 'business-outline' : 'leaf-outline'} size={17} color={foreground ? '#000000' : '#ffffff'} />
              </TouchableOpacity>
            ) : null}
            {useDetail && ready && shapes && region?.ground === 'snow' ? (
              <TouchableOpacity
                onPress={() => setIce(!iceOn)}
                style={[styles.hdBtn, styles.lookBtn, iceOn && styles.lensOn]}
                accessibilityRole="switch"
                accessibilityState={{ checked: iceOn }}
                accessibilityLabel={`Frozen lakes: ${iceOn ? 'on' : 'off'}. Tap to change.`}
                hitSlop={6}
              >
                {/* a water drop + a word (Phil, 11 Dec 2026: the lone snowflake read like the snow look button "❄ Deep") */}
                <Ionicons name="water-outline" size={13} color={iceOn ? '#000000' : '#ffffff'} />
                <Text style={[styles.lensText, iceOn && { color: '#000000' }]}>{iceOn ? 'Ice' : 'No ice'}</Text>
              </TouchableOpacity>
            ) : null}
            {lookList.length >= 2 && lookNow && !hd && !preview ? (
              <TouchableOpacity
                onPress={cycleLook}
                style={[styles.hdBtn, styles.lookBtn]}
                accessibilityRole="button"
                accessibilityLabel={`Snow look: ${lookNow.label}${lookNow.when ? ` (${lookNow.when})` : ''}`}
                hitSlop={6}
              >
                <Ionicons name="snow" size={13} color="#ffffff" />
                <Text style={styles.lensText}>{snowLookShort(lookNow)}</Text>
              </TouchableOpacity>
            ) : null}
            {otherList.length && !hd ? (
              <TouchableOpacity
                onPress={() => setOthersOn(!othersOn)}
                style={[styles.fullBtn, othersOn && styles.lensOn]}
                accessibilityRole="button"
                accessibilityState={{ selected: othersOn }}
                accessibilityLabel={othersOn ? `Other stand spots shown (${otherList.length}). Tap to hide` : `Other stand spots hidden (${otherList.length}). Tap to show`}
                hitSlop={6}
              >
                <Ionicons name="location-outline" size={17} color={othersOn ? '#000000' : '#ffffff'} />
              </TouchableOpacity>
            ) : null}
            {full ? (
              <TouchableOpacity
                onPress={() => setGlass(!glass)}
                style={[styles.fullBtn, glass && styles.lensOn]}
                accessibilityRole="button"
                accessibilityState={{ selected: glass }}
                accessibilityLabel={glass ? 'Ground glass on: picture upside down' : 'Ground glass: turn the picture upside down'}
                hitSlop={6}
              >
                <Ionicons name="swap-vertical" size={17} color={glass ? '#000000' : '#ffffff'} />
              </TouchableOpacity>
            ) : null}
            {refOn ? (
              <TouchableOpacity
                onPress={() => setRefMode(refMode === 'off' ? 'see' : 'off')}
                style={[styles.fullBtn, refMode !== 'off' && styles.lensOn]}
                accessibilityRole="button"
                accessibilityState={{ selected: refMode !== 'off' }}
                accessibilityLabel="Reference photo"
                hitSlop={6}
              >
                <Ionicons name="image-outline" size={17} color={refMode !== 'off' ? '#000000' : '#ffffff'} />
              </TouchableOpacity>
            ) : null}
            {/* full screen has its own Close at the bottom: no shrink button up here (Phil, 18 Nov 2026: next to the photo
                button it was hit by mistake and threw away the walked spot and framing) */}
            {!full ? (
              <TouchableOpacity onPress={onFull} style={styles.fullBtn} accessibilityRole="button" accessibilityLabel="Open the 3D view full screen" hitSlop={6}>
                <Ionicons name="expand-outline" size={18} color="#ffffff" />
              </TouchableOpacity>
            ) : null}
          </View>
        </View>
  );
  return (
    // collapsable={false}: a plain View that only carries a label is flattened away by React Native, and its label with it
    // (emulator runs 7-8, 1 Dec 2026: "3D view ready ... · other spots: ..." and "Overhead 3D ready" never reached the
    // screen reader or the uiautomator tree, so the marker words could not be read). Kept as a real view, it says them.
    <View collapsable={false} style={full ? [styles.fullWrap, side ? styles.fullWrapSide : null] : undefined} accessibilityLabel={overhead ? `Overhead 3D ${ready ? 'ready' : phase}, ${overhead.pairs.length} shots` : `3D view ${ready ? 'ready' : phase}${full ? ` · photos ${refList.length} of ${photos?.length ?? 0}` : ''}${splitOn ? ` · split ${splitMode}` : ''}${othersSaid && othersOn && !hd ? ` · other spots: ${othersSaid}` : ''}`}>
      {!full ? topRowEl : null}
      <View style={[styles.frame, full ? styles.frameFull : { height }]} pointerEvents={preview ? 'none' : 'auto'}
        onLayout={full ? (e => { const { width: w, height: h } = e.nativeEvent.layout; setBox(b => (b && Math.abs(b.w - w) < 0.5 && Math.abs(b.h - h) < 0.5 ? b : { w, h })); }) : undefined}>
        <View style={[styles.web, glassOn ? styles.glass : null, splitSat && box ? { position: 'absolute', top: 0, left: 0, right: 0, height: splitTop, flex: undefined } : null]} pointerEvents="box-none"
          onLayout={e => { const { width: w, height: h } = e.nativeEvent.layout; setPic(p => (p && Math.abs(p.w - w) < 0.5 && Math.abs(p.h - h) < 0.5 ? p : { w, h })); }}>
        {region && b64 && !holding ? (
          <Web
            ref={web}
            key={hd ? `${region.id}:hd:${gen}` : `${region.id}|${near?.id ?? ''}|${gen}`}
            source={hd && hdCfg ? { html: SUN3D_GOOGLE_HTML, baseUrl: hdCfg.origin } : { html: SUN3D_HTML }}
            originWhitelist={['*']}
            javaScriptEnabled
            onMessage={onMessage}
            onRenderProcessGone={onGone}
            onContentProcessDidTerminate={onGone}
            scrollEnabled={false}
            overScrollMode="never"
            setSupportMultipleWindows={false}
            androidLayerType="hardware"
            style={styles.web}
          />
        ) : null}
        {splitTer && box ? (
          // Terrain split: the web view covers both halves; the photo and the crop belong to the eye view on top
          <View style={[styles.eyeBox, { height: splitTop }]} pointerEvents="box-none">{eyeOverlays}</View>
        ) : eyeOverlays}
        </View>
        {splitOn && box ? (
          <SplitLayer
            run={run} ready={ready} readyN={readyN} mode={splitMode} onMode={setSplitMode} top={splitTop} h={box.h} frac={splitFrac} onFrac={setSplitFrac}
            pair={pair} others={others} eye={at ?? (keepRef.current?.id === pair.vantage_id && keepRef.current.eye ? keepRef.current.eye : pair.v)}
            lens={lens} jumps={jumps} walking={walking} sink={splitSink} onPick={id => pickOtherRef.current?.(id)} viewColor={lensColor(pickLens.id)}
          />
        ) : null}
        {waiting ? (
          <View style={styles.cover} pointerEvents="none">
            <Text style={styles.coverText}>{waiting}</Text>
            {coverProg ? <View style={styles.coverBar}><ProgressBar label={hd || holding ? 'HD picture' : '3D view'} text={coverProg.text} steps={'steps' in coverProg ? coverProg.steps : LOAD_STEPS} step={coverProg.step} within={coverProg.within} compact /></View> : null}
          </View>
        ) : null}
        {oh.controls}
        {full ? topRowEl : null}
        {clean ? (
          <TouchableOpacity
            onPress={() => setFrameOnly(false)}
            style={[styles.fullBtn, styles.lensOn, styles.cleanBtn]}
            accessibilityRole="button"
            accessibilityState={{ selected: true }}
            accessibilityLabel="Frame only: on. Tap to see around the frame"
            hitSlop={6}
          >
            <Ionicons name="crop-outline" size={17} color="#000000" />
          </TouchableOpacity>
        ) : null}
        {walking && full && !hd && ready && !clean ? (
          <View style={[styles.pad, mapH ? { bottom: 44 + mapH } : null]} pointerEvents="box-none">
            {([['Walk forward', 'chevron-up', 1, 0, styles.padUp], ['Step left', 'chevron-back', 0, -1, styles.padLeft], ['Step right', 'chevron-forward', 0, 1, styles.padRight], ['Walk back', 'chevron-down', -1, 0, styles.padDown]] as const).map(([label, icon, f, r, where]) => (
              <TouchableOpacity
                key={label}
                style={[styles.padBtn, where]}
                onPressIn={() => startStepping(f, r)}
                onPressOut={stopStepping}
                accessibilityRole="button"
                accessibilityLabel={label}
                activeOpacity={0.6}
              >
                <Ionicons name={icon as any} size={24} color="#ffffff" />
              </TouchableOpacity>
            ))}
          </View>
        ) : null}
        {refOn && refMode === 'card' && !clean ? (
          <RefPhotoCard photos={refList} index={Math.min(refIdx, refList.length - 1)} onIndex={setRefIdx} onSee={() => setRefMode('see')} onClose={() => setRefMode('off')} top={full ? 8 + topH + 2 : 8} />
        ) : null}
        {refOn && refMode === 'see' && !clean ? (
          // above the caption; while walking, above the walk arrows (bottom-left, up to 192 dp)
          <SeeThroughBar value={refOpacity} onChange={setRefOpacity} onClose={() => setRefMode('off')} bottom={(walking ? 200 : 34) + mapH} move={refMove} onMove={setRefMove} />
        ) : null}
        {ready && look != null && !overhead ? (
          <Text style={[styles.caption, hd ? styles.captionHd : null, mapH ? { bottom: 8 + mapH + 10 } : null]} pointerEvents="none">Looking {compassPoint(look)} {look}° · {focal} mm on {pickLens.format}{COVER_SAY[coverOf(pickLens)]}{preview ? '' : ` · ${hd && hdLoading ? 'loading the picture…' : full ? 'drag to look around' : 'drag sideways to look'}`}</Text>
        ) : null}
      </View>

      {splitOn && ready && !side ? (
        <TouchableOpacity onPress={() => setBelowShut(!belowShut)} style={styles.foldBar} accessibilityRole="button"
          accessibilityLabel={belowShut ? 'Show the controls under the map' : 'Hide the controls under the map'} hitSlop={{ top: 4, bottom: 4 }}>
          <Ionicons name={belowShut ? 'chevron-up' : 'chevron-down'} size={16} color={colors.textSecondary} />
          <Text style={styles.foldText}>{belowShut ? 'Show controls' : 'Hide controls'}</Text>
        </TouchableOpacity>
      ) : null}
      <Below full={full} side={side} max={splitOn ? Math.round(belowMax * 0.6) : belowMax} hide={preview || !!overhead || (splitOn && belowShut && !side)}>
      {/* the shot's framings on the stop page (Phil, 25 Nov 2026): only with 2 or more; a tap shows that one. Adding,
          deleting and which one the shot opens with stay in full screen. */}
      {!full && ready && !hd && !addShot && framings.length > 1 ? (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginTop: 10 }} contentContainerStyle={styles.frameChips}>
          {framings.map((f, i) => (
            <TouchableOpacity key={`${i}|${f.lens}|${f.heading}`} onPress={() => pickFraming(i)}
              style={[styles.frameChip, i === selI && styles.heightChipOn]} accessibilityRole="button" accessibilityState={{ selected: i === selI }}
              accessibilityLabel={`Framing ${i + 1} of ${framings.length}: ${chipName(f)}. ${framingDetail(f)}${i === 0 ? '. The shot opens with this one' : ''}`}>
              <View style={[styles.lensDot, { backgroundColor: lensColor(f.lens) }]} />
              <Text style={[styles.frameChipText, i === selI && { color: '#000000' }]}>{chipName(f)}</Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      ) : null}
      {ready && lit ? (
        // Sweep 2 (#15, B-17): the 3D view draws a clear sky, so "in the sun" is geometry only; the tag says so (the
        // stop's CHANCE above is the weather)
        <Text style={[styles.status, pad]}
          accessibilityLabel={`${capFirst(subject)}: ${lit.subjectLit ? 'in the sun' : lit.up ? 'in shadow' : 'no sun'}. You: ${lit.hereLit ? 'in the sun' : lit.up ? 'in shade' : 'no sun'}${lit.subjectLit || lit.hereLit ? '. Sun position only, if the sky is clear' : ''}${rough ? '. Rough until the mountains load' : ''}`}>
          <Text style={lit.subjectLit ? styles.sunOn : undefined}>{capFirst(subject)}: {lit.subjectLit ? 'in the sun' : lit.up ? 'in shadow' : 'no sun'}</Text>
          <Text>  ·  </Text>
          <Text style={lit.hereLit ? styles.sunOn : undefined}>You: {lit.hereLit ? 'in the sun' : lit.up ? 'in shade' : 'no sun'}</Text>
          {lit.subjectLit || lit.hereLit ? <Text style={styles.roughText}>  · if clear</Text> : null}
          {rough ? <Text style={styles.roughText}>  · rough until the mountains load</Text> : null}
        </Text>
      ) : phase === 'error' && problem ? (
        <Text style={[styles.status, pad]}>{problem}</Text>
      ) : null}
      {foreLost && foreground && !shapes && !hd ? <Text style={[styles.note, pad]}>Foreground didn't load. Turn it off and on to retry.</Text> : null}
      {heavy && !foreground && !hd ? <Text style={[styles.note, pad]}>Foreground too heavy for this phone: off.</Text> : null}
      {hdNote && !hd ? <Text style={[styles.note, pad]}>{hdNote}</Text> : null}
      {lookNote && !hd ? <Text style={[styles.note, pad]}>{lookNote}</Text> : null}
      {walking && full && !hd ? (
        <View style={[styles.walkRow, pad]}>
          <Text style={styles.walkText}>
            {queued.move ? 'Saved on the phone, sends when you have signal.' : walkNote ?? (at && at.moved > 0 ? `You've walked ${at.moved < 10 ? at.moved.toFixed(1) : Math.round(at.moved)} m from your saved spot. The times below are for here.` : 'Tap the ground to jump there, or hold an arrow to walk. Drag the picture to turn.')}
          </Text>
          <View style={styles.heightRow}>
            <Text style={styles.heightLabel} accessibilityLabel={`Camera height ${feetIn(camH)}, ${camH.toFixed(2)} metres`}>
              Camera {feetIn(camH)} · {camH < 10 ? camH.toFixed(2) : Math.round(camH)} m{groundFine === false ? ' · ground ±2 m here' : ''}
            </Text>
            <TouchableOpacity onPressIn={() => startCamHold(-1)} onPressOut={stopCamHold} disabled={camH <= CAM_MIN} style={[styles.heightBtn, camH <= CAM_MIN && { opacity: 0.35 }]} accessibilityRole="button" accessibilityLabel="Lower the camera" hitSlop={4}>
              <Ionicons name="remove" size={18} color="#ffffff" />
            </TouchableOpacity>
            <TouchableOpacity onPressIn={() => startCamHold(1)} onPressOut={stopCamHold} style={styles.heightBtn} accessibilityRole="button" accessibilityLabel="Raise the camera" hitSlop={4}>
              <Ionicons name="add" size={18} color="#ffffff" />
            </TouchableOpacity>
          </View>
          <View style={styles.heightRow}>
            {([['Low', 0.5], ['Eye', EYE_H], ['Raised', 2.7]] as const).map(([t, v]) => (
              <TouchableOpacity key={t} onPress={() => setCamH(v)} style={[styles.heightChip, Math.abs(camH - v) < 0.01 && styles.heightChipOn]} accessibilityRole="button" accessibilityLabel={`Camera ${t}: ${feetIn(v)}`}>
                <Text style={[styles.heightChipText, Math.abs(camH - v) < 0.01 && { color: '#000000' }]}>{t} {feetIn(v)}</Text>
              </TouchableOpacity>
            ))}
          </View>
          <View style={styles.walkBtns}>
            <TouchableOpacity onPress={() => { stopStepping(); run('window.S3D.back && window.S3D.back()'); }} style={styles.walkBtn} accessibilityRole="button" accessibilityLabel="Back: undo the last jump" disabled={jumps === 0}>
              <Text style={[styles.walkBtnText, jumps === 0 && { opacity: 0.4 }]}>Back</Text>
            </TouchableOpacity>
            <TouchableOpacity onPress={() => { stopStepping(); run('window.S3D.home()'); }} style={styles.walkBtn} accessibilityRole="button" accessibilityLabel="Back to my saved spot" disabled={!at || at.moved === 0}>
              <Text style={[styles.walkBtnText, (!at || at.moved === 0) && { opacity: 0.4 }]}>Back to my spot</Text>
            </TouchableOpacity>
            <TouchableOpacity onPress={saveSpot} style={[styles.walkBtn, styles.walkBtnMain, !canSaveSpot && { opacity: 0.4 }]} accessibilityRole="button" accessibilityLabel="Save this as my stand spot for the shot" disabled={!canSaveSpot || savingSpot}>
              {savingSpot ? <ActivityIndicator size="small" color="#000000" /> : <Text style={styles.walkBtnMainText}>Save as my spot</Text>}
            </TouchableOpacity>
          </View>
        </View>
      ) : null}
      {full && cropOpen && frame !== 'off' ? (
        <View style={pad}>
          <CropPanel crop={crop} film={film} filmName={pickLens.format === '6×9 (GW690)' ? '6×9' : pickLens.format === '6×17' || pickLens.format === '4×10' ? pickLens.format : '4×5'} longIn={longIn} onPick={pickCrop} onLong={onLong} />
        </View>
      ) : null}
      {full && !hd && ready ? (
        <View style={[styles.walkRow, pad]}>
          {lineText ? <Text style={styles.walkText} accessibilityLabel={`Framing: ${lineText}`}>{lineText}</Text> : null}
          {framings.length && !addShot ? (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.frameChips}>
              {framings.map((f, i) => (
                <TouchableOpacity key={`${i}|${f.lens}|${f.heading}`} onPress={() => pickFraming(i)} onLongPress={() => chipMenu(i)} delayLongPress={400}
                  style={[styles.frameChip, i === selI && styles.heightChipOn]} accessibilityRole="button" accessibilityState={{ selected: i === selI }}
                  accessibilityLabel={`Framing ${i + 1} of ${framings.length}: ${chipName(f)}. ${framingDetail(f)}${i === 0 ? '. The shot opens with this one' : ''}`}>
                  <View style={[styles.lensDot, { backgroundColor: lensColor(f.lens) }]} />
                  <Text style={[styles.frameChipText, i === selI && { color: '#000000' }]}>{chipName(f)}</Text>
                </TouchableOpacity>
              ))}
              {canFrame && framings.length < 8 ? (
                <TouchableOpacity onPress={addFraming} disabled={savingFrame || look == null || frameUnchanged} style={[styles.frameChip, { paddingHorizontal: 16 }, frameUnchanged && { opacity: 0.4 }]} accessibilityRole="button" accessibilityLabel="Add this view as another framing" accessibilityState={{ disabled: frameUnchanged }}>
                  <Text style={[styles.frameChipText, { fontSize: 16 }]}>+</Text>
                </TouchableOpacity>
              ) : null}
            </ScrollView>
          ) : null}
          <View style={styles.walkBtns}>
            <TouchableOpacity onPress={aimAtSubject} style={styles.walkBtn} accessibilityRole="button" accessibilityLabel="Aim at subject">
              <Text style={styles.walkBtnText}>Aim at subject</Text>
            </TouchableOpacity>
            {framing && !addShot ? (
              <TouchableOpacity onPress={() => resetFraming()} style={styles.walkBtn} accessibilityRole="button" accessibilityLabel="Reset framing to the saved one" accessibilityState={{ disabled: frameUnchanged }} disabled={frameUnchanged}>
                <Text style={[styles.walkBtnText, frameUnchanged && { opacity: 0.4 }]}>Reset framing</Text>
              </TouchableOpacity>
            ) : null}
            <TouchableOpacity onPress={saveFraming} style={[styles.walkBtn, styles.walkBtnMain, (!canFrame || frameUnchanged) && { opacity: 0.4 }]} accessibilityRole="button" accessibilityLabel="Save framing for this shot" accessibilityState={{ disabled: !canFrame || frameUnchanged }} disabled={!canFrame || savingFrame || look == null || frameUnchanged}>
              {savingFrame ? <ActivityIndicator size="small" color="#000000" /> : <Text style={styles.walkBtnMainText}>Save framing</Text>}
            </TouchableOpacity>
          </View>
        </View>
      ) : null}

      {chips.length > 0 && (
        <View style={[styles.moments, pad]}>
          {chips.map(c => (
            <TouchableOpacity
              key={c.label}
              style={styles.moment}
              disabled={c.minute == null}
              onPress={() => c.minute != null && onJump(c.minute)}
              accessibilityRole="button"
              accessibilityLabel={`${c.label}: ${c.minute == null ? 'not this day' : fmtMinute(c.minute)}`}
            >
              <Text style={styles.momentLabel} numberOfLines={2}>{c.label}</Text>
              <Text style={styles.momentTime}>{c.minute == null ? '—' : fmtMinute(c.minute)}</Text>
            </TouchableOpacity>
          ))}
        </View>
      )}
      {ready ? (
        <View style={[styles.aboutRow, pad]}>
          {foreBusy && !hd && !foreBar ? <Text style={styles.perf}>Foreground loading…</Text> : null}
          {hdBar && !waiting ? <View style={styles.foreBar}><ProgressBar label="HD picture" text={hdBar.text} steps={hdBar.steps} step={hdBar.step} compact /></View> : null}
          {/* the count says how many parts are done, matching the lit segments ("Buildings 3 of 4" sat over 2 lit: S18) */}
          {foreBar ? <View style={styles.foreBar}><ProgressBar label="Foreground" text={foreBar.text} steps={foreBar.steps} step={foreBar.step} within={foreBar.within} compact
            count={`${Math.max(0, foreBar.step)} of ${foreBar.steps.length} done`} /></View> : null}
          {hd && left != null ? <Text style={styles.perf}>HD views left: {leftToday != null ? `${leftToday} today, ` : ''}{left} this month</Text> : null}
          <TouchableOpacity
            onPress={() => Linking.openURL(`https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${pair.v.lat},${pair.v.lng}&heading=${look ?? 0}`).catch(() => {})}
            accessibilityRole="link"
            accessibilityLabel="Open Street View at this stand spot, facing the same way"
            hitSlop={{ top: 6, bottom: 6 }}
          >
            <Text style={[styles.streetLink, { marginTop: 0 }]}>Street View ›</Text>
          </TouchableOpacity>
          <TouchableOpacity onPress={() => setAbout(!about)} accessibilityRole="button" accessibilityLabel={about ? 'Hide about this view' : 'About this view: sources and notes'} hitSlop={{ top: 6, bottom: 6 }}>
            <Text style={[styles.streetLink, { marginTop: 0 }]}>{about ? 'Less' : 'About ›'}</Text>
          </TouchableOpacity>
        </View>
      ) : null}
      {ready && about ? (
        <View style={pad}>
          {shapes && (lit?.trees || moments?.trees) ? (
            <Text style={styles.note}>{lit?.trees ? 'Trees near you may block the sun right now' : 'Trees near you may block the sun at times today'} (summer survey; bare in winter if cottonwoods). The times don't count them.</Text>
          ) : null}
          <Text style={styles.note}>
          {hd
            ? `Picture: Google Maps. ${region?.ground === 'green' ? 'Light and shadows' : 'Light, shadows and snow'} are calculated from elevation data: ArcticDEM (Polar Geospatial Center), Mapzen terrain tiles. No clouds. Needs a signal; times are within a few minutes.${left != null ? ` HD views left: ${leftToday != null ? `${leftToday} today, ` : ''}${left} this month.` : ''}`
            : shapes && photoFore && region?.ground !== 'green'
              ? `Terrain shape and calculated sun. The ground's colour is a real winter day: a satellite picture of the whole area and, close to you, summer aerial photos with the snow put in.${laser ? ' Buildings and trees close to you, and water within about 3 km, come from a 2022 summer laser survey (buildings as blocks, trees as dots).' : ''} No clouds. Sun times count the ground${laser && !detail?.bare ? ' and buildings' : ''} only, never the colours. Times are within a few minutes.`
            : shapes && photoFore
              ? 'Terrain shape and calculated sun. Close to you the ground is coloured from aerial photos, with houses drawn as blocks with roofs; no clouds. Sun times count the ground only, not the houses. Times are within a few minutes.'
            : shapes
              ? `Terrain shape and calculated sun. Buildings and trees close to you, and water within about 3 km, come from a 2022 summer laser survey: ${detail?.bare ? 'trees as dots near you; buildings are drawn from the same survey out to 8 km' : 'buildings as blocks, trees as dots, none farther off'}; no clouds. With the snowflake on, lakes and slow water are drawn frozen and rivers open (a guess from the slope of the water). Sun times count the ground${detail?.bare ? '' : ' and buildings'}, not the trees. Times are within a few minutes. Elevation data: USGS 3DEP lidar, ArcticDEM (Polar Geospatial Center), Mapzen terrain tiles.`
              : 'Terrain shape and calculated sun only: no trees, buildings or clouds. Times are within a few minutes. Elevation data: ArcticDEM (Polar Geospatial Center), Mapzen terrain tiles.'}
        </Text>
          {rangeIn && !hd ? (
            <Text style={styles.note}>Mountains: USGS 3DEP 1 m lidar elevation (2022), drawn at 5 m around the peaks this shot looks at; the sun times use it.</Text>
          ) : null}
          {housesIn > 0 && !hd ? (
            <Text style={styles.note}>{region?.ground === 'green'
              ? `Buildings out to 8 km (${housesIn}): the agency's outlines, walls and roofs measured in its 2015 surface model, roof colours from the air photos. Not in the sun times.`
              : `Buildings out to 8 km (${housesIn}): walls and roofs measured by the same 2022 laser survey, colours guessed, snow on the roofs. Not in the sun times.`}</Text>
          ) : null}
          {wideTrees > 0 && !hd ? (
            <Text style={styles.note}>Forest out to 12 km: the same 2022 laser survey on a 7 m grid, a tree a cell near you, clumps farther off. Not in the sun times.</Text>
          ) : null}
          {shapes && photoFore && !hd ? (
            <Text style={styles.note}>{region?.color_credit || (region?.ground === 'green' ? FAROES_CREDIT : TETON_CREDIT)}</Text>
          ) : null}
          {shapes && photoFore && !hd && lookList.length >= 2 && lookNow ? (
            <Text style={styles.note}>Ground colour shown: {lookNow.label}{lookNow.when ? `, ${lookNow.when}` : ''}.</Text>
          ) : null}
          {savedLine ? <Text style={styles.note} accessibilityLabel={savedLine}>{savedLine}</Text> : null}
          {/* a check for testing, not for the shoot (walk-through S21): only under About */}
          {perf && !hd ? (
            <Text style={styles.perf} numberOfLines={1} accessibilityLabel={`Smoothness: ${perfLine(perf)}`}>Smoothness: {perfLine(perf)}</Text>
          ) : null}
        </View>
      ) : null}
      </Below>
    </View>
  );
}

const styles = StyleSheet.create({
  fullWrap: { flex: 1 },
  fullWrapSide: { flexDirection: 'row' },
  sideCol: { width: SIDE_W, flexGrow: 0, flexShrink: 0, borderLeftWidth: 1, borderLeftColor: colors.border, backgroundColor: '#000000' },
  sideColIn: { paddingTop: 6, paddingBottom: 14 },
  frame: { borderRadius: 10, overflow: 'hidden', backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border },
  frameFull: { flex: 1, borderRadius: 0, borderWidth: 0 },
  web: { flex: 1, backgroundColor: colors.surface },
  glass: { transform: [{ rotate: '180deg' }] },
  cover: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, alignItems: 'center', justifyContent: 'center', padding: 16, backgroundColor: colors.surface },
  coverText: { color: colors.textSecondary, fontSize: 13, textAlign: 'center' },
  coverBar: { width: '72%', maxWidth: 320, marginTop: 10 },
  foreBar: { flexBasis: '100%', marginTop: 4, paddingHorizontal: 2 },
  // The buttons wrap onto a second line when they don't fit: with HD, frame, foreground and frozen lakes the row ran past
  // the right edge of a 1080-px-wide phone and the full-screen button was off screen (emulator, 13 Nov 2026).
  cleanBtn: { position: 'absolute', top: 8, right: 8 },
  topRow: { position: 'absolute', top: 8, left: 8, right: 8, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', rowGap: 6, columnGap: 6 },
  camRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, maxWidth: '100%' },   // maxWidth: in a narrow browser window the groups wrap, as they do on the phone
  lens: { flexDirection: 'row', borderRadius: 8, overflow: 'hidden', borderWidth: 1, borderColor: '#444444', backgroundColor: 'rgba(0,0,0,0.55)' },
  lensBtn: { minWidth: 36, minHeight: 32, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 6 },
  lensOn: { backgroundColor: '#ffffff' },
  lensText: { color: '#ffffff', fontSize: 12, fontWeight: '600' },
  lensTextOn: { color: '#000000' },
  lensNoCover: { opacity: 0.4, textDecorationLine: 'line-through' },   // a lens that doesn't cover this back
  aboutRow: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: 14, rowGap: 4, marginTop: 6 },
  splitOn: { backgroundColor: '#5aaa7a', borderColor: '#5aaa7a' },
  eyeBox: { position: 'absolute', top: 0, left: 0, right: 0 },
  rightBtns: { flexDirection: 'row', alignItems: 'center', gap: 6, flexWrap: 'wrap', justifyContent: 'flex-end', flexShrink: 1, marginLeft: 'auto' },
  hdBtn: { minWidth: 40, height: 32, borderRadius: 8, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 8, borderWidth: 1, borderColor: '#444444', backgroundColor: 'rgba(0,0,0,0.55)' },
  lookBtn: { flexDirection: 'row', gap: 4 },
  fullBtn: { width: 36, height: 32, borderRadius: 8, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: '#444444', backgroundColor: 'rgba(0,0,0,0.55)' },
  // a dark pill, so the frame box's lines never run through the words (walk-through S15)
  caption: { position: 'absolute', left: 8, bottom: 8, maxWidth: '96%', color: '#ffffff', fontSize: 11, backgroundColor: 'rgba(0,0,0,0.6)', borderRadius: 4, overflow: 'hidden', paddingHorizontal: 6, paddingVertical: 2 },
  captionHd: { top: 46, bottom: undefined },   // Google's attribution has the bottom of the picture
  status: { color: colors.textSecondary, fontSize: 13, marginTop: 8, paddingHorizontal: 2 },
  roughText: { color: colors.textTertiary, fontWeight: '400' },
  // the small view: the buttons sit above the picture, not on it (walk-through S15: two rows covered the mountains)
  topRowAbove: { position: 'relative', top: 0, left: 0, right: 0, marginBottom: 8 },
  sunOn: { color: '#F0B04A', fontWeight: '700' },
  fullPad: { paddingHorizontal: 14 },
  pad: { position: 'absolute', left: 14, bottom: 44, width: 148, height: 148 },
  padBtn: { position: 'absolute', width: 48, height: 48, borderRadius: 24, alignItems: 'center', justifyContent: 'center', backgroundColor: 'rgba(0,0,0,0.55)', borderWidth: 1, borderColor: '#555555' },
  padUp: { left: 50, top: 0 },
  padLeft: { left: 0, top: 50 },
  padRight: { left: 100, top: 50 },
  padDown: { left: 50, top: 100 },
  walkRow: { marginTop: 8, gap: 8 },
  heightRow: { flexDirection: 'row', alignItems: 'center', gap: 8, flexWrap: 'wrap' },
  heightLabel: { flex: 1, color: colors.textPrimary, fontSize: 13, fontWeight: '600' },
  heightBtn: { width: 44, height: 36, borderRadius: 8, borderWidth: 1, borderColor: '#444444', alignItems: 'center', justifyContent: 'center' },
  heightChip: { minHeight: 32, paddingHorizontal: 10, borderRadius: 16, borderWidth: 1, borderColor: '#444444', justifyContent: 'center' },
  heightChipOn: { backgroundColor: '#ffffff', borderColor: '#ffffff' },
  heightChipText: { color: '#ffffff', fontSize: 12, fontWeight: '600' },
  frameChips: { gap: 8, paddingRight: 8 },
  foldBar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6, minHeight: 30 },
  foldText: { color: colors.textSecondary, fontSize: 12, fontWeight: '600' },
  frameChip: { minHeight: 34, paddingHorizontal: 12, borderRadius: 17, borderWidth: 1, borderColor: '#444444', justifyContent: 'center', alignItems: 'center', flexDirection: 'row', gap: 6 },
  lensDot: { width: 10, height: 10, borderRadius: 5, borderWidth: 1.5, borderColor: '#888888' },
  frameChipText: { color: '#ffffff', fontSize: 13, fontWeight: '700' },
  walkText: { color: colors.textSecondary, fontSize: 13 },
  walkBtns: { flexDirection: 'row', gap: 8 },
  walkBtn: { flex: 1, minHeight: 40, borderRadius: 8, borderWidth: 1, borderColor: '#444444', alignItems: 'center', justifyContent: 'center', paddingHorizontal: 10 },
  walkBtnText: { color: colors.textPrimary, fontSize: 13, fontWeight: '600' },
  walkBtnMain: { backgroundColor: '#ffffff', borderColor: '#ffffff' },
  walkBtnMainText: { color: '#000000', fontSize: 13, fontWeight: '700' },
  streetLink: { color: colors.textSecondary, fontSize: 13, marginTop: 10, paddingHorizontal: 2, textDecorationLine: 'underline' },
  moments: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 8 },
  moment: { flexGrow: 1, flexBasis: '47%', minHeight: 48, paddingHorizontal: 10, paddingVertical: 6, borderRadius: 8, borderWidth: 1, borderColor: colors.border, justifyContent: 'center' },
  momentLabel: { color: colors.textSecondary, fontSize: 11 },
  momentTime: { color: colors.textPrimary, fontSize: 14, fontWeight: '700' },
  note: { color: colors.textTertiary, fontSize: 11, marginTop: 8, paddingHorizontal: 2 },
  perf: { color: colors.textTertiary, fontSize: 11, marginTop: 4, paddingHorizontal: 2 },
});
