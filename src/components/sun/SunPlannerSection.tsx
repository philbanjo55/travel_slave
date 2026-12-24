import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  View, Text, StyleSheet, TouchableOpacity, ScrollView, PanResponder, LayoutChangeEvent, Modal, Alert,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { colors, spacing, typography } from '../../theme';
import { SunPlan, SunStop, SUN_PLANNER_ENABLED, useSunStopState } from '../../services/sunPlan';
import { toggleShotCheck, useShotChecks } from '../../services/shotChecks';
import { useTripStore } from '../../store/tripStore';
import { buildTour, TourShot } from './shotTour';
import SunPairEditor from './SunPairEditor';
import {
  dayEvents, dayStartMs, fmtMinute, lightAt, moonPosition, parseTimeLabel,
} from '../../utils/sunEngine';
import type { IdealLight } from '../../utils/sunEngine';
import { idealOf, saveShot, startShotSaves, useShotSaves } from '../../services/shotSaves';
import SunMapPanel from './SunMapPanel';
import OverheadMapPanel from './OverheadMapPanel';
import Overhead3DPanel from './Overhead3DPanel';

let lastOverLook: '3d' | 'sat' = '3d';
import SunHorizonPanel from './SunHorizonPanel';
import VantagePhoto from './VantagePhoto';
import FullScreenPhotoViewer from '../FullScreenPhotoViewer';
import type { Pair } from '../../utils/sunEngine';
import { LABELS, PHASE_COLORS, SUN, capFirst, compassPoint, lightDetail, shotTitle, subjectName } from './sunStyle';
import Sun3DPanel from './Sun3DPanel';
import WalkToShot from './WalkToShot';
import { useNearView } from './nearView';
import { PLANNER_ON } from '../../utils/variant';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { fetchStopSettings } from '../../services/planner';

// The stop's starred shot, so Sun & Moon (and its 3D view) open on it rather than on the first shot in the list,
// which for most stops is the automatic "main" shot standing on the stop's own pin (often the parking spot):
// the barns opened looking away from the barn (Phil, 13 Nov 2026). Kept on the phone for no signal.
const starKey = (stopId: string) => `pf_star_${stopId}`;
async function starredShot(stopId: string): Promise<string | null> {
  try {
    const r = await fetchStopSettings(stopId);
    const id = r?.setting?.star_vantage_id ?? null;
    if (id) AsyncStorage.setItem(starKey(stopId), id).catch(() => {});
    return id;
  } catch {
    try { return await AsyncStorage.getItem(starKey(stopId)); } catch { return null; }
  }
}

// Sun & Moon for one stop, under Weather. A stop with no vantage -> subject
// pairs shows only a small "add" button. Hidden entirely when the planner is
// switched off, or if anything in it throws: the rest of the stop screen is
// never affected.

type Props = {
  tripId: string | null | undefined; stopId: string; timeLabel?: string | null; stopName?: string | null;
  stopPhotos?: any[];   // the stop's photos, to pick vantage reference photos from
  stopCoords?: { lat: number; lng: number } | null;   // the stop's main location, where the vantage map opens
  // A stop on no day (TEST app, "Wanted, not today"): the date its sun is drawn for (the trip's today; before the trip its
  // first day). Such a stop never offers "Add Sun & Moon vantage": until the server lists it, the section shows nothing.
  offDayDate?: string | null;
  // The stop page shows another day than the stop's own (7 Dec 2026, F1: a T visit on that day): sun, 3D and the slider
  // on that date, the slider from timeLabel (T's time there).
  viewDate?: string | null;
  // Laptop (web) only: height of the 3D / map / photo view when the section has a wide column. Unset = 208, as on the phone.
  viewH?: number;
};

export default function SunPlannerSection(props: Props) {
  if (!SUN_PLANNER_ENABLED) return null;
  return (
    <SectionGuard>
      <SunPlannerInner {...props} />
    </SectionGuard>
  );
}

class SectionGuard extends React.Component<{ children: React.ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch(e: any) { console.warn('[sun] section hidden after an error:', e); }
  render() { return this.state.failed ? null : this.props.children; }
}

function SunPlannerInner({ tripId, stopId, timeLabel, stopName, stopPhotos, stopCoords, offDayDate, viewDate, viewH }: Props) {
  const { stop, ready, plan } = useSunStopState(tripId, stopId, offDayDate ?? null, viewDate ?? null);
  const [editing, setEditing] = useState(false);
  const [editVantageId, setEditVantageId] = useState<string | null>(null);
  if (!tripId) return null;
  const openEditor = (vantageId?: string | null) => { setEditVantageId(vantageId ?? null); setEditing(true); };
  const editor = (
    <SunPairEditor
      visible={editing} onClose={() => setEditing(false)} tripId={tripId} stopId={stopId} stopName={stopName}
      stopPhotos={stopPhotos} editVantageId={editVantageId} stopCoords={stopCoords}
    />
  );
  if (!stop) {
    if (!ready || offDayDate) return null;
    return (
      <>
        <TouchableOpacity style={styles.addBtn} onPress={() => openEditor()} accessibilityRole="button">
          <Text style={styles.addBtnText}>＋ Add Sun &amp; Moon vantage</Text>
        </TouchableOpacity>
        {editor}
      </>
    );
  }
  return (
    <>
      <Planner stop={stop} tripId={tripId} stopId={stopId} timeLabel={timeLabel} onEdit={openEditor} plan={plan} stopName={stopName} stopPhotos={stopPhotos} viewH={viewH} />
      {editor}
    </>
  );
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

type Tab = 'map' | 'overhead' | 'horizon' | 'photo' | '3d';
const TAB_NAMES: Record<Tab, string> = { map: 'Map', overhead: 'Overhead', horizon: 'Horizon', photo: 'Photo', '3d': '3D' };
// 3D comes first and is what opens (Phil, 16 Nov 2026: "I want 3d to be the one that's first and opened").
// Overhead (Phil, 16 Nov 2026) replaces Map where the planner is on: every shot of the place from above.
const TABS: Tab[] = PLANNER_ON ? ['3d', 'overhead', 'horizon', 'photo'] : ['map', 'horizon', 'photo'];

// Every stop's starred shot as saved on the phone (starredShot keeps them), for the full-screen shot order.
async function savedStars(stopIds: string[]): Promise<Record<string, string | null>> {
  try {
    const rows = await AsyncStorage.multiGet(stopIds.map(starKey));
    const out: Record<string, string | null> = {};
    rows.forEach(([, v], i) => { out[stopIds[i]] = v ?? null; });
    return out;
  } catch { return {}; }
}

function Planner({ stop, tripId, stopId, timeLabel, onEdit, plan, stopName, stopPhotos, viewH: VH = 208 }: { viewH?: number; stop: SunStop; tripId?: string | null; stopId?: string | null; timeLabel?: string | null; onEdit: (vantageId?: string | null) => void; plan?: SunPlan | null; stopName?: string | null; stopPhotos?: any[] }) {
  const shotChecks = useShotChecks(stopId);   // shots checked off here (hold a chip: Phil, 18 Nov 2026)
  const checkShot = (vid: string) => { if (stopId) toggleShotCheck(stopId, vid).catch(() => {}); };
  const stopMinute = parseTimeLabel(timeLabel);
  const day0 = dayStartMs(stop.date, stop.utc_offset_min);
  const [pairIdx, setPairIdx] = useState(0);
  const chosen = useRef(false);   // Phil picked a shot himself: never jump away from it
  useEffect(() => {
    if (!PLANNER_ON || !stopId || stop.pairs.length < 2) return;
    let alive = true;
    starredShot(stopId).then(id => {
      if (!alive || chosen.current || !id) return;
      const i = stop.pairs.findIndex(p => p.vantage_id === id);
      if (i > 0) setPairIdx(i);
    });
    return () => { alive = false; };
  }, [stopId, stop.pairs.length]);
  // Full screen draws edge to edge: keep the picture below the status bar and the controls above Android's own buttons.
  const insets = useSafeAreaInsets();
  const [tab, setTab] = useState<Tab>(TABS[0]);
  const [viewing, setViewing] = useState<Pair | null>(null);
  const [full3d, setFull3d] = useState(false);
  const [walk, setWalk] = useState<null | 'page' | 'full'>(null);   // Walk to shot: from the stop page or from full-screen 3D
  const nv = useNearView();   // the inline 3D view waits until the section is scrolled to (then stays)
  const [hd3d, setHd3d] = useState(false);   // the 3D view's HD picture: off until tapped, kept when going full screen
  const pair = stop.pairs[Math.min(pairIdx, stop.pairs.length - 1)];
  const openPhoto = (p: Pair) => { if (p.photo_id) setViewing(p); };

  const events = useMemo(() => dayEvents(pair.v, day0), [pair.v.lat, pair.v.lng, day0]);
  const home = stopMinute ?? events.goldenPm ?? 720;
  const [minute, setMinute] = useState(home);
  useEffect(() => { setMinute(home); }, [stop.date, home]);
  // A shot with a saved ideal light opens the 3D view at that time (Phil, 18 Nov 2026: "always save that light when I
  // view in 3d"): on the 3D tab and in full screen, each time the shot changes (or the view opens). The slider stays free.
  useShotSaves();
  const idealAt = (p: Pair, d0: number) => { const i = idealOf(p); return i ? idealClock(i, d0) : null; };
  const pairIdeal = idealAt(pair, day0);
  // No ideal saved: the stop's own time (Phil, 18 Nov 2026), else the evening golden hour as before.
  // Going shot to shot inside full screen keeps the time (Phil, 25 Nov 2026: a new time on every shot made the view
  // redraw while he cycled); opening full screen still starts at the shot's ideal light.
  // The stop page itself opens on the STOP's time (walk-through S10, 1 Dec 2026: Cunningham, a 7:15 AM stop, showed a
  // 2:10 PM sun and Moulton 1:43 PM with nothing saying why: those were the starred shots' saved ideal light). The ideal
  // light is one tap away on the time row ("Ideal 2:10").
  const fullWas = useRef(false);
  useEffect(() => {
    const cycling = full3d && fullWas.current;
    fullWas.current = full3d;
    if (cycling) return;
    if (full3d) setMinute(pairIdeal ?? home);
    else if (tab === '3d') setMinute(home);
  }, [tab, full3d, pair.vantage_id, stop.date, pairIdeal]);   // eslint-disable-line react-hooks/exhaustive-deps

  // ---- Full screen: every shot of the trip, one after another (Phil, 14 Nov 2026) ----
  // The trip's shots in day order (shotTour) from the sun plan already on the phone; `away` = a shot of another stop
  // shown in full screen (its own day, sun and time slider), null = this stop's chosen shot. Closing comes back here.
  const tripData = useTripStore(st => st.currentTripData);
  const tripDays = tripData?.trip?.id === tripId ? tripData?.days : null;
  const [stars, setStars] = useState<Record<string, string | null>>({});
  const planStops = plan?.stops;
  useEffect(() => {
    if (!full3d || !planStops) return;
    let alive = true;
    savedStars(Object.keys(planStops)).then(v => { if (alive) setStars(v); });
    return () => { alive = false; };
  }, [full3d, planStops]);
  // Only this stop's shots, by their code (T3, T4, T8, T13...): Phil, 25 Nov 2026 ("only let me go thru shots within a stop")
  // a stop on no day has no date in the plan: its shots go into the tour on the date this section draws it for
  const tourPlan = useMemo(() => (plan && stopId && plan.stops?.[stopId] && plan.stops[stopId].date !== stop.date
    ? { ...plan, stops: { ...plan.stops, [stopId]: stop } } : plan), [plan, stopId, stop]);
  const tour = useMemo(() => (full3d ? buildTour(tourPlan ?? null, tripDays, stars).filter(t => t.stopId === stopId)
    .sort((x, y) => (x.pair.code ? 0 : 1) - (y.pair.code ? 0 : 1) || (x.pair.code ?? '').localeCompare(y.pair.code ?? '', undefined, { numeric: true })) : []),
  [full3d, tourPlan, tripDays, stars, stopId]);
  // kept as ids and looked up in the tour, so a save (new stand spot) that refreshes the sun plan shows at once
  const [awayKey, setAwayKey] = useState<{ stopId: string; vid: string } | null>(null);
  useEffect(() => { if (!full3d) setAwayKey(null); }, [full3d]);
  const away: TourShot | null = awayKey ? tour.find(t => t.stopId === awayKey.stopId && t.pair.vantage_id === awayKey.vid) ?? null : null;
  const fStop = away ? away.stop : stop;
  const fPair = away ? away.pair : pair;
  const fStopId = away ? away.stopId : stopId;
  const fDay0 = away ? dayStartMs(fStop.date, fStop.utc_offset_min) : day0;
  const fEvents = useMemo(() => (away ? dayEvents(fPair.v, fDay0) : events), [away, fPair.v.lat, fPair.v.lng, fDay0, events]);
  const [awayMinute, setAwayMinute] = useState(720);   // the other stop's time slider: starts at its stop time, else golden hour
  const fMinute = away ? awayMinute : minute;
  const setFMinute = away ? setAwayMinute : setMinute;
  const fSun = away ? lightAt(fPair, fDay0 + fMinute * 60000).sun : null;
  const tourAt = tour.findIndex(t => t.stopId === fStopId && t.pair.vantage_id === fPair.vantage_id);
  const goTour = (i: number) => {
    const t = tour[i];
    if (!t) return;
    if (t.stopId === stopId) {   // a shot of this stop: choose it here too, so closing shows it
      const k = stop.pairs.findIndex(p => p.vantage_id === t.pair.vantage_id);
      if (k >= 0) { chosen.current = true; setPairIdx(k); }
      setAwayKey(null);
    } else {
      const d0 = dayStartMs(t.stop.date, t.stop.utc_offset_min);
      setAwayMinute(idealAt(t.pair, d0) ?? parseTimeLabel(t.timeLabel) ?? dayEvents(t.pair.v, d0).goldenPm ?? 720);
      setAwayKey({ stopId: t.stopId, vid: t.pair.vantage_id });
    }
  };
  const fStopName = away ? away.stopName : (tour[tourAt]?.stopName ?? stopName ?? '');

  const ms = day0 + minute * 60000;
  const light = lightAt(pair, ms);
  const moon = moonPosition(ms, pair.v.lat, pair.v.lng);
  const lab = LABELS[light.label];
  // Overhead's look (Phil, 16 Nov 2026: both): our 3D from above (default: offline, real shadows) or Google satellite.
  const [overLook, setOverLookState] = useState<'3d' | 'sat'>(lastOverLook);
  const setOverLook = (k: '3d' | 'sat') => { lastOverLook = k; setOverLookState(k); AsyncStorage.setItem('pf_overhead_look', k).catch(() => {}); };
  useEffect(() => { AsyncStorage.getItem('pf_overhead_look').then(v => { if (v === '3d' || v === 'sat') { lastOverLook = v; setOverLookState(v); } }).catch(() => {}); }, []);
  const pickPair = (p: Pair) => { const i = stop.pairs.indexOf(p); if (i >= 0) { chosen.current = true; setPairIdx(i); } };
  const overBar = (

            <>
              <View style={styles.timeRow}>
                <Text style={styles.timeText}>{fmtMinute(minute)}</Text>
                <View style={[styles.chip, { backgroundColor: lab.bg }]}>
                  <Text style={[styles.chipText, { color: lab.fg }]}>{lab.text}</Text>
                </View>
                <View style={styles.jumps}>
                  {events.rise != null && (
                    <TouchableOpacity onPress={() => setMinute(events.rise!)} style={styles.jump} accessibilityLabel="Jump to sunrise">
                      <Text style={styles.jumpText}>↗ {fmtMinute(events.rise)}</Text>
                    </TouchableOpacity>
                  )}
                  {events.goldenPm != null && (
                    <TouchableOpacity onPress={() => setMinute(events.goldenPm!)} style={styles.jump} accessibilityLabel="Jump to golden hour">
                      <Text style={[styles.jumpText, { color: '#F0B04A' }]}>● {fmtMinute(events.goldenPm)}</Text>
                    </TouchableOpacity>
                  )}
                  {events.set != null && (
                    <TouchableOpacity onPress={() => setMinute(events.set!)} style={styles.jump} accessibilityLabel="Jump to sunset">
                      <Text style={styles.jumpText}>↘ {fmtMinute(events.set)}</Text>
                    </TouchableOpacity>
                  )}
                </View>
              </View>
              <TimeScrubber minute={minute} onChange={setMinute} phases={events.phases} />
            </>
  );
  const showAngle = light.delta != null && (light.label === 'front' || light.label === 'side' || light.label === 'backlit');
  const subj = subjectName(pair, stopName);
  const [, mo, d] = stop.date.split('-').map(Number);

  return (
    <View style={styles.section}>
      <View style={styles.headRow}>
        <Text style={styles.title}>SUN &amp; MOON</Text>
        <Text style={styles.date}>{MONTHS[mo - 1]} {d}</Text>
        <Text style={styles.moonPct}>· moon {Math.round(moon.illum * 100)}%</Text>
        <View style={styles.tabs} accessibilityRole="tablist">
          {TABS.map(t => (
            <TouchableOpacity
              key={t}
              onPress={() => setTab(t)}
              style={[styles.tab, tab === t && styles.tabOn]}
              accessibilityRole="tab"
              accessibilityState={{ selected: tab === t }}
            >
              <Text style={[styles.tabText, tab === t && styles.tabTextOn]}>{TAB_NAMES[t]}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>

      <View style={styles.readout}>
        <View style={[styles.chip, { backgroundColor: lab.bg }]}>
          <Text style={[styles.chipText, { color: lab.fg }]}>{lab.text}</Text>
        </View>
        <Text style={styles.detail} numberOfLines={2}>
          {lightDetail(light.label, subj)}{showAngle ? ` · ${Math.round(light.delta!)}°` : ''}
        </Text>
        {/* where the subject is from the stand spot (walk-through S16: "facing SW" read like a second camera direction
            beside the picture's "Looking WSW 246°", which is where the camera points) */}
        {/* its own line, wrapping (round 8, NEWER-8: "The Teton Point Turnout view WNW · 1…" lost its distance) */}
        <Text style={styles.facing} numberOfLines={2}>
          {capFirst(subj)}{pair.bearing != null ? ` ${compassPoint(pair.bearing)}` : ''} · {(pair.dist_m / 1000).toFixed(1)} km away
        </Text>
      </View>

      {tab === 'map' ? (
        <SunMapPanel pair={pair} light={light} moon={moon} riseAz={events.riseAz} setAz={events.setAz} height={VH} />
      ) : tab === 'overhead' ? (
        <View style={{ gap: 6 }}>
          {overLook === '3d' ? (
            <Overhead3DPanel
              pairs={stop.pairs}
              sel={pair}
              onPick={pickPair}
              sun={light.sun}
              shaded={light.label === 'in shadow'}
              height={VH}
              fullBar={overBar}
              day0={day0}
              tripId={tripId}
              onJump={setMinute}
            />
          ) : (
            <OverheadMapPanel
              pairs={stop.pairs}
              sel={pair}
              onPick={pickPair}
              sun={light.sun}
              shaded={light.label === 'in shadow'}
              height={VH}
              fullBar={overBar}
              placeName={stopName}
            />
          )}
          <View style={styles.lookRow} accessibilityRole="tablist">
            {(['3d', 'sat'] as const).map(k => (
              <TouchableOpacity
                key={k}
                onPress={() => setOverLook(k)}
                style={[styles.lookBtn, overLook === k && styles.lookOn]}
                accessibilityRole="tab"
                accessibilityState={{ selected: overLook === k }}
                accessibilityLabel={k === '3d' ? 'Overhead look: 3D, works offline' : 'Overhead look: satellite'}
              >
                <Text style={[styles.lookText, overLook === k && styles.lookTextOn]}>{k === '3d' ? '3D' : 'Satellite'}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
      ) : tab === 'horizon' ? (
        <SunHorizonPanel pair={pair} day0={day0} light={light} moon={moon} height={VH === 208 ? undefined : VH} />
      ) : tab === '3d' ? (
        full3d ? (
          <View style={[styles.fullNote, { height: VH }]}><Text style={styles.fullNoteText}>Showing full screen</Text></View>
        ) : !nv.near ? (
          // the 3D view starts once this part of the page is (nearly) on screen, never while the stop page opens
          <View ref={nv.ref} collapsable={false} onLayout={nv.onLayout}>
            <TouchableOpacity onPress={nv.start} style={[styles.fullNote, { height: VH }]} accessibilityRole="button" accessibilityLabel="3D loads here. Tap to load now">
              <Text style={styles.fullNoteText}>3D loads here</Text>
            </TouchableOpacity>
          </View>
        ) : (
          <Sun3DPanel pair={pair} placeName={stopName} tripId={tripId} sun={light.sun} day0={day0} height={VH} onJump={setMinute} onFull={() => setFull3d(true)} hdOn={hd3d} onHd={setHd3d} others={stop.pairs} onPickOther={vid => { const k = stop.pairs.findIndex(p => p.vantage_id === vid); if (k >= 0) { chosen.current = true; setPairIdx(k); } }} />
        )
      ) : (
        <PhotoPanel pair={pair} onOpen={() => openPhoto(pair)} onAdd={() => onEdit(pair.vantage_id)} height={VH} />
      )}

      <View style={styles.timeRow}>
        <Text style={styles.timeText}>{fmtMinute(minute)}</Text>
        {/* plain words, and only the button looks like a button (walk-through S21: a boxed "STOP" read as a button) */}
        {stopMinute != null && (minute === stopMinute ? (
          <Text style={styles.stopHere}>your stop time</Text>
        ) : (
          <TouchableOpacity style={styles.stopBadge} onPress={() => setMinute(stopMinute)} accessibilityRole="button" accessibilityLabel="Back to your stop time" hitSlop={6}>
            <Text style={styles.stopBadgeText}>Back to stop time</Text>
          </TouchableOpacity>
        ))}
        <View style={styles.jumps}>
          {pairIdeal != null && pairIdeal !== minute ? (
            <TouchableOpacity onPress={() => setMinute(pairIdeal)} style={styles.jump} accessibilityLabel={`Jump to this shot's ideal light, ${fmtMinute(pairIdeal)}`}>
              <Text style={[styles.jumpText, { color: SUN }]}>Ideal light {fmtMinute(pairIdeal)}</Text>
            </TouchableOpacity>
          ) : null}
          {events.rise != null && (
            <TouchableOpacity onPress={() => setMinute(events.rise!)} style={styles.jump} accessibilityLabel="Jump to sunrise">
              <Text style={styles.jumpText}>↗ {fmtMinute(events.rise)}</Text>
            </TouchableOpacity>
          )}
          {events.goldenPm != null && (
            <TouchableOpacity onPress={() => setMinute(events.goldenPm!)} style={styles.jump} accessibilityLabel="Jump to golden hour">
              <Text style={[styles.jumpText, { color: '#F0B04A' }]}>● {fmtMinute(events.goldenPm)}</Text>
            </TouchableOpacity>
          )}
          {events.set != null && (
            <TouchableOpacity onPress={() => setMinute(events.set!)} style={styles.jump} accessibilityLabel="Jump to sunset">
              <Text style={styles.jumpText}>↘ {fmtMinute(events.set)}</Text>
            </TouchableOpacity>
          )}
        </View>
      </View>

      <TimeScrubber minute={minute} onChange={setMinute} phases={events.phases} />

      {stop.pairs.length === 1 && (
        <View style={[styles.onePair, shotChecks[pair.vantage_id] && styles.shotDone]}>
          <PairThumb pair={pair} size={46} onOpen={() => openPhoto(pair)} />
          <TouchableOpacity style={{ flex: 1 }} onLongPress={() => checkShot(pair.vantage_id)} delayLongPress={450}
            accessibilityRole="button" accessibilityLabel={`${shotTitle(pair)}${shotChecks[pair.vantage_id] ? ', shot done' : ''}. Hold to mark ${shotChecks[pair.vantage_id] ? 'not done' : 'done'}`}>
            <Text style={styles.onePairText} numberOfLines={2}>
              {shotChecks[pair.vantage_id] ? <Text style={styles.doneTick}>✓ </Text> : null}
              <Text style={styles.onePairStrong}>{shotTitle(pair)}</Text>
            </Text>
          </TouchableOpacity>
        </View>
      )}
      {stop.pairs.length > 1 && (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chips}>
          {stop.pairs.map((p, i) => {
            const on = p === pair;
            const done = !!shotChecks[p.vantage_id];
            return (
              <TouchableOpacity
                key={p.vantage_id}
                onPress={() => { chosen.current = true; setPairIdx(i); }}
                onLongPress={() => checkShot(p.vantage_id)}
                delayLongPress={450}
                style={[styles.pairChip, on && styles.pairChipOn, done && styles.shotDone]}
                accessibilityState={{ selected: on, checked: done }}
                accessibilityLabel={`${shotTitle(p)}${done ? ', shot done' : ''}. Hold to mark ${done ? 'not done' : 'done'}`}
              >
                <PairThumb pair={p} size={34} />
                {/* code + name (Phil, 11 Dec 2026: "wherever the name shows ... have the shot ID before it"; replaces walk-through S21's name only) */}
                <View>
                  <Text style={[styles.pairTo, on && styles.pairTextOn]} numberOfLines={1}>{done ? '✓ ' : ''}{shotTitle(p)}</Text>
                </View>
              </TouchableOpacity>
            );
          })}
        </ScrollView>
      )}
      <View style={styles.walkRow}>
        {PLANNER_ON ? (
          <TouchableOpacity onPress={() => setWalk('page')} style={styles.walkBtn} accessibilityRole="button" accessibilityLabel={`Walk to shot ${pair.code ?? ''}`.trim()}>
            <Ionicons name="walk-outline" size={16} color="#ffffff" />
            <Text style={styles.walkText}>Walk to the shot</Text>
          </TouchableOpacity>
        ) : null}
        <TouchableOpacity onPress={() => onEdit()} style={styles.editLink} accessibilityRole="button" hitSlop={8}>
          <Text style={styles.editLinkText}>Edit shots</Text>
        </TouchableOpacity>
      </View>
      <WalkToShot pair={pair} placeName={stopName} visible={walk === 'page'} onClose={() => setWalk(null)} onOpen3d={PLANNER_ON ? () => { setWalk(null); setFull3d(true); } : undefined} />
      <Modal visible={full3d} animationType="fade" onRequestClose={() => setFull3d(false)}>
        <View style={[styles.fullScreen, { paddingTop: insets.top }]}>
          {full3d ? (
            <Sun3DPanel full pair={fPair} placeName={fStopName} tripId={tripId} stopId={fStopId} sun={fSun ?? light.sun} day0={fDay0} onJump={setFMinute} onFull={() => setFull3d(false)} hdOn={hd3d} onHd={setHd3d}
              others={fStop.pairs} onPickOther={vid => {
                const i = tour.findIndex(t => t.stopId === fStopId && t.pair.vantage_id === vid);
                if (i >= 0) { goTour(i); return; }
                if (fStopId === stopId) { const k = stop.pairs.findIndex(p => p.vantage_id === vid); if (k >= 0) { chosen.current = true; setPairIdx(k); setAwayKey(null); } }
              }} />
          ) : null}
          <View style={[styles.fullBar, { paddingBottom: 18 + insets.bottom }]}>
            {tour.length > 1 && tourAt >= 0 ? (
              <View style={styles.tourRow}>
                <TouchableOpacity onPress={() => goTour(tourAt - 1)} disabled={tourAt <= 0} style={[styles.tourBtn, tourAt <= 0 && { opacity: 0.35 }]} accessibilityRole="button" accessibilityLabel="Previous shot" hitSlop={6}>
                  <Ionicons name="chevron-back" size={20} color="#ffffff" />
                </TouchableOpacity>
                <Text style={styles.tourText} numberOfLines={1} accessibilityLabel={`Shot ${tourAt + 1} of ${tour.length}, ${fStopName}, ${shotTitle(fPair)}`}>
                  Shot {tourAt + 1} of {tour.length} · {shotTitle(fPair)}
                </Text>
                <TouchableOpacity onPress={() => goTour(tourAt + 1)} disabled={tourAt >= tour.length - 1} style={[styles.tourBtn, tourAt >= tour.length - 1 && { opacity: 0.35 }]} accessibilityRole="button" accessibilityLabel="Next shot" hitSlop={6}>
                  <Ionicons name="chevron-forward" size={20} color="#ffffff" />
                </TouchableOpacity>
              </View>
            ) : null}
            <View style={styles.timeRow}>
              <Text style={styles.timeText}>{fmtMinute(fMinute)}</Text>
              {fStopId ? <IdealLightButton tripId={tripId} stopId={fStopId} pair={fPair} day0={fDay0} minute={fMinute} onJump={setFMinute} /> : null}
              <Text style={styles.fullShot} numberOfLines={1}>{away ? `${MONTHS[Number(fStop.date.slice(5, 7)) - 1]} ${Number(fStop.date.slice(8, 10))}` : shotTitle(pair)}</Text>
              <TouchableOpacity onPress={() => setWalk('full')} style={styles.fullWalk} accessibilityRole="button" accessibilityLabel="Walk to this shot" hitSlop={4}>
                <Ionicons name="walk-outline" size={20} color="#ffffff" />
              </TouchableOpacity>
              <TouchableOpacity onPress={() => setFull3d(false)} style={styles.fullClose} accessibilityRole="button" accessibilityLabel="Close the 3D view">
                <Text style={styles.fullCloseText}>Close</Text>
              </TouchableOpacity>
            </View>
            <TimeScrubber minute={fMinute} onChange={setFMinute} phases={fEvents.phases} />
          </View>
          {full3d ? <WalkToShot pair={fPair} placeName={fStopName} visible={walk === 'full'} onClose={() => setWalk(null)} onOpen3d={() => setWalk(null)} /> : null}
        </View>
      </Modal>
      <FullScreenPhotoViewer
        photo={viewing ? { id: viewing.photo_id, storage_url: viewing.photo_url } : null}
        visible={!!viewing}
        onClose={() => setViewing(null)}
      />
    </View>
  );
}

// Ideal light for the shot (Phil, 18 Nov 2026: "for each shot, save an ideal time / lighting scenario"; step 1, T
// does not read it yet). A sun button by the time, styled like the walk / Close buttons: nothing saved = save the
// slider's time; saved = that time ("7:42 AM"), a tap offers Go there / Save this time instead / Forget. Each shot keeps
// its own time (Phil: "I'll just set each"); the sun's place at that moment is stored with it for T later.
function idealClock(ideal: IdealLight, day0: number): number | null {
  const t = ideal.at ? Date.parse(ideal.at) : NaN;
  if (!Number.isFinite(t)) return null;
  return ((Math.round((t - day0) / 60000) % 1440) + 1440) % 1440;
}

function IdealLightButton({ tripId, stopId, pair, day0, minute, onJump }: {
  tripId: string | null | undefined; stopId: string; pair: Pair; day0: number; minute: number; onJump: (m: number) => void;
}) {
  useShotSaves();
  useEffect(() => { startShotSaves(); }, []);
  const ideal = idealOf(pair);
  const at = ideal ? idealClock(ideal, day0) : null;
  const here = at != null && Math.abs(at - minute) <= 2;
  const save = () => {
    if (!tripId) return;
    const sun = lightAt(pair, day0 + minute * 60000).sun;
    saveShot({ kind: 'ideal', tripId, stopId, vantageId: pair.vantage_id,
      ideal: { az: Math.round(sun.az * 100) / 100, alt: Math.round(sun.alt * 100) / 100, at: new Date(day0 + minute * 60000).toISOString() } })
      .catch((e: any) => Alert.alert("Couldn't save the light", String(e?.message ?? e)));
  };
  const forget = () => { if (tripId) saveShot({ kind: 'ideal', tripId, stopId, vantageId: pair.vantage_id, ideal: null }).catch(() => {}); };
  const press = () => {
    if (at == null) {
      Alert.alert(`Save ${fmtMinute(minute)} as this shot's ideal light?`, undefined, [
        { text: 'Cancel', style: 'cancel' }, { text: 'Save', onPress: save }]);
      return;
    }
    Alert.alert(`Ideal light: ${fmtMinute(at)}`, undefined, [
      { text: 'Cancel', style: 'cancel' },
      ...(here ? [] : [{ text: `Go to ${fmtMinute(at)}`, onPress: () => onJump(at) }]),
      ...(here ? [] : [{ text: `Save ${fmtMinute(minute)} instead`, onPress: save }]),
      { text: 'Forget', style: 'destructive' as const, onPress: forget },
    ]);
  };
  const label = at != null ? `Ideal light ${fmtMinute(at)}${here ? ', showing' : ''}. Tap for options` : 'Save this time as the ideal light';
  return (
    <TouchableOpacity onPress={press} style={[styles.idealBtn, here && styles.idealHere]} accessibilityRole="button" accessibilityLabel={label} hitSlop={4} disabled={!tripId}>
      <Ionicons name={at != null ? 'sunny' : 'sunny-outline'} size={18} color={at != null ? SUN : '#ffffff'} />
      {at != null ? <Text style={styles.idealText}>{fmtMinute(at)}</Text> : null}
    </TouchableOpacity>
  );
}

function pairTitle(p: Pair): string {
  return shotTitle(p);
}

// The vantage's reference photo. With onOpen, a tap opens it full screen; on
// the vantage chips it is only a picture, so a tap just selects the chip.
// No photo: a plain dark square with a faint camera, not a button.
function PairThumb({ pair, size, onOpen }: { pair: Pair; size: number; onOpen?: () => void }) {
  if (!pair.photo_id) {
    return (
      <View style={[styles.thumbEmpty, { width: size, height: size }]} accessibilityLabel="No reference photo">
        <Ionicons name="camera-outline" size={Math.round(size * 0.42)} color="#4a4a4a" />
      </View>
    );
  }
  const img = <VantagePhoto id={pair.photo_id} url={pair.photo_url} style={{ width: size, height: size, borderRadius: 6 }} />;
  if (!onOpen) return img;
  return (
    <TouchableOpacity onPress={onOpen} accessibilityLabel={`Open the reference photo for ${pairTitle(pair)}`}>
      {img}
    </TouchableOpacity>
  );
}

function PhotoPanel({ pair, onOpen, onAdd, height }: { pair: Pair; onOpen: () => void; onAdd: () => void; height: number }) {
  if (!pair.photo_id) {
    return (
      <View style={[styles.photoPanel, styles.photoEmpty, { height }]}>
        <Text style={styles.photoEmptyText}>No reference photo for {shotTitle(pair)} yet.</Text>
        <TouchableOpacity onPress={onAdd} style={styles.photoAddBtn} accessibilityRole="button">
          <Text style={styles.photoAddText}>＋ Add a reference photo</Text>
        </TouchableOpacity>
      </View>
    );
  }
  return (
    <TouchableOpacity activeOpacity={0.9} onPress={onOpen} accessibilityLabel={`Open the reference photo for ${pairTitle(pair)}`}>
      <VantagePhoto id={pair.photo_id} url={pair.photo_url} style={[styles.photoPanel, { height }]} resizeMode="contain" />
      <View style={styles.photoCap} pointerEvents="none">
        <Text style={styles.photoCapText} numberOfLines={1}>{pairTitle(pair)}</Text>
      </View>
      <View style={styles.photoFull} pointerEvents="none">
        <Text style={styles.photoCapText}>⤢</Text>
      </View>
    </TouchableOpacity>
  );
}

// A time-of-day slider over the day's night / blue / golden / day bands.
// Built on PanResponder so it needs no new native module.
function TimeScrubber({ minute, onChange, phases }: {
  minute: number;
  onChange: (m: number) => void;
  phases: { from: number; to: number; kind: keyof typeof PHASE_COLORS }[];
}) {
  const trackRef = useRef<React.ComponentRef<typeof View>>(null);
  const geom = useRef({ x: 0, w: 1 });
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;

  const measure = () => trackRef.current?.measureInWindow((x, _y, w) => { geom.current = { x, w: Math.max(1, w) }; });
  const setFromX = (pageX: number) => {
    const f = (pageX - geom.current.x) / geom.current.w;
    onChangeRef.current(Math.max(0, Math.min(1439, Math.round(f * 1439))));
  };

  const responder = useRef(PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onMoveShouldSetPanResponder: () => true,
    onPanResponderTerminationRequest: () => false,
    onPanResponderGrant: (e) => { measure(); setFromX(e.nativeEvent.pageX); },
    onPanResponderMove: (e) => setFromX(e.nativeEvent.pageX),
  })).current;

  const onLayout = (_e: LayoutChangeEvent) => measure();
  const pct = (minute / 1439) * 100;

  return (
    <View
      ref={trackRef}
      style={styles.scrub}
      onLayout={onLayout}
      {...responder.panHandlers}
      accessible
      accessibilityRole="adjustable"
      accessibilityLabel="Time of day"
      accessibilityValue={{ text: fmtMinute(minute) }}
      accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
      onAccessibilityAction={(e) => {
        if (e.nativeEvent.actionName === 'increment') onChange(Math.min(1439, minute + 15));
        if (e.nativeEvent.actionName === 'decrement') onChange(Math.max(0, minute - 15));
      }}
    >
      <View style={styles.track}>
        {phases.map((p, i) => (
          <View
            key={i}
            style={{ position: 'absolute', top: 0, bottom: 0, left: `${(p.from / 1440) * 100}%`, width: `${((p.to - p.from) / 1440) * 100}%`, backgroundColor: PHASE_COLORS[p.kind] }}
          />
        ))}
      </View>
      <View pointerEvents="none" style={[styles.thumb, { left: `${pct}%` }]} />
    </View>
  );
}

const styles = StyleSheet.create({
  section: {
    marginHorizontal: spacing.xl, marginBottom: spacing.lg, paddingTop: spacing.md,
    borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border, gap: 10,
  },
  headRow: { flexDirection: 'row', alignItems: 'center', gap: 6, flexWrap: 'wrap', rowGap: 6 },
  title: { ...typography.labelMedium, fontSize: 11, letterSpacing: 1.4 },
  date: { fontSize: 10, color: '#5aaa7a' },
  moonPct: { fontSize: 10, color: '#7FA7F5' },
  tabs: {
    marginLeft: 'auto', flexDirection: 'row', borderWidth: 1, borderColor: '#444444', borderRadius: 8, overflow: 'hidden',
  },
  tab: { minHeight: 32, paddingHorizontal: 10, justifyContent: 'center', backgroundColor: '#000000' },
  tabOn: { backgroundColor: '#ffffff' },
  tabText: { fontSize: 11, fontWeight: '600', color: '#ffffff' },
  fullNote: { height: 208, borderRadius: 10, borderWidth: 1, borderColor: '#2a2a2a', alignItems: 'center', justifyContent: 'center' },
  fullNoteText: { color: '#888888', fontSize: 13 },
  fullScreen: { flex: 1, backgroundColor: '#000000' },
  fullBar: { paddingHorizontal: 16, paddingTop: 10, paddingBottom: 18, gap: 8, backgroundColor: '#000000' },
  fullShot: { flex: 1, color: '#888888', fontSize: 13 },
  tourRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  tourBtn: { width: 44, height: 40, borderRadius: 8, borderWidth: 1, borderColor: '#2a2a2a', alignItems: 'center', justifyContent: 'center' },
  tourText: { flex: 1, color: '#ffffff', fontSize: 13, textAlign: 'center' },
  fullClose: { minHeight: 40, paddingHorizontal: 16, borderRadius: 8, borderWidth: 1, borderColor: '#2a2a2a', alignItems: 'center', justifyContent: 'center' },
  fullCloseText: { color: '#ffffff', fontSize: 14, fontWeight: '700' },
  tabTextOn: { color: '#000000' },
  readout: { flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 26, flexWrap: 'wrap', rowGap: 2 },
  chip: { paddingHorizontal: 7, paddingVertical: 3, borderRadius: 4 },
  chipText: { fontSize: 11, fontWeight: '700', letterSpacing: 0.8 },
  detail: { flexShrink: 1, fontSize: 12, color: '#aaaaaa' },
  facing: { width: '100%', fontSize: 11, color: '#888888' },
  timeRow: { flexDirection: 'row', alignItems: 'center', gap: 8, flexWrap: 'wrap', rowGap: 4 },
  timeText: { fontSize: 15, fontWeight: '600', color: colors.textPrimary },
  idealBtn: { flexDirection: 'row', alignItems: 'center', gap: 6, minWidth: 44, height: 40, paddingHorizontal: 10, borderRadius: 8, borderWidth: 1, borderColor: '#2a2a2a', justifyContent: 'center' },
  idealHere: { borderColor: SUN },
  idealText: { fontSize: 13, fontWeight: '600', color: SUN },
  stopBadge: { borderWidth: 1, borderColor: '#555555', borderRadius: 6, paddingHorizontal: 8, minHeight: 28, justifyContent: 'center' },
  stopBadgeText: { fontSize: 11, color: '#dddddd' },
  stopHere: { fontSize: 11, color: '#888888' },
  jumps: { marginLeft: 'auto', flexDirection: 'row', flexWrap: 'wrap', gap: 2 },
  jump: { minHeight: 28, paddingHorizontal: 5, justifyContent: 'center' },
  jumpText: { fontSize: 11, color: '#aaaaaa' },
  scrub: { height: 28, justifyContent: 'center' },
  track: { height: 4, borderRadius: 2, overflow: 'hidden', backgroundColor: '#050505' },
  thumb: {
    position: 'absolute', top: 5, width: 18, height: 18, marginLeft: -9, borderRadius: 9,
    backgroundColor: '#ffffff', borderWidth: 2, borderColor: '#000000',
  },
  chips: { gap: 6 },
  onePair: { flexDirection: 'row', alignItems: 'center', gap: 10, borderWidth: 1, borderColor: colors.border, borderRadius: 8, backgroundColor: '#111111', paddingHorizontal: 8, paddingVertical: 8 },
  onePairText: { fontSize: 12, color: '#888888' },
  onePairStrong: { color: '#ffffff', fontWeight: '600' },
  editLink: { marginLeft: 'auto', paddingVertical: 2 },
  walkRow: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  lookRow: { flexDirection: 'row', alignSelf: 'flex-start', borderWidth: 1, borderColor: '#444444', borderRadius: 8, overflow: 'hidden' },
  lookBtn: { minHeight: 30, paddingHorizontal: 12, justifyContent: 'center', backgroundColor: '#000000' },
  lookOn: { backgroundColor: '#ffffff' },
  lookText: { fontSize: 11, fontWeight: '600', color: '#ffffff' },
  lookTextOn: { color: '#000000' },
  walkBtn: { flexDirection: 'row', alignItems: 'center', gap: 6, minHeight: 36, paddingHorizontal: 12, borderRadius: 8, borderWidth: 1, borderColor: colors.border, backgroundColor: '#111111' },
  walkText: { color: '#ffffff', fontSize: 13, fontWeight: '600' },
  fullWalk: { width: 44, height: 40, borderRadius: 8, borderWidth: 1, borderColor: '#2a2a2a', alignItems: 'center', justifyContent: 'center' },
  editLinkText: { fontSize: 12, color: '#888888', textDecorationLine: 'underline' },
  addBtn: {
    marginHorizontal: spacing.xl, marginBottom: spacing.lg, paddingVertical: 10, alignItems: 'center',
    borderWidth: 1, borderColor: colors.border, borderStyle: 'dashed', borderRadius: 8,
  },
  addBtnText: { fontSize: 12, fontWeight: '500', color: '#888888' },
  pairChip: {
    flexDirection: 'row', gap: 7, minHeight: 44, minWidth: 76, paddingLeft: 4, paddingRight: 9, paddingVertical: 4, borderRadius: 8,
    borderWidth: 1, borderColor: colors.border, backgroundColor: '#111111', alignItems: 'center',
  },
  thumbEmpty: { borderRadius: 6, backgroundColor: '#1a1a1a', alignItems: 'center', justifyContent: 'center' },
  photoPanel: { height: 208, borderRadius: 8, backgroundColor: '#000000' },
  photoEmpty: { borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center', gap: 10, padding: 16 },
  photoEmptyText: { color: '#888888', fontSize: 12, textAlign: 'center' },
  photoAddBtn: { borderWidth: 1, borderColor: '#444444', borderStyle: 'dashed', borderRadius: 8, paddingHorizontal: 14, paddingVertical: 9 },
  photoAddText: { color: '#cccccc', fontSize: 12, fontWeight: '600' },
  photoCap: { position: 'absolute', left: 8, bottom: 8, maxWidth: '80%', backgroundColor: 'rgba(0,0,0,0.65)', borderRadius: 4, paddingHorizontal: 6, paddingVertical: 3 },
  photoFull: { position: 'absolute', right: 8, bottom: 8, backgroundColor: 'rgba(0,0,0,0.65)', borderRadius: 4, paddingHorizontal: 6, paddingVertical: 3 },
  photoCapText: { color: '#ffffff', fontSize: 11 },
  pairChipOn: { backgroundColor: '#ffffff' },
  shotDone: { opacity: 0.4 },   // a shot checked off: greyed out (hold again to undo)
  doneTick: { color: '#5aaa7a', fontWeight: '700' },
  pairCode: { fontSize: 11, fontWeight: '700', color: '#ffffff' },
  pairTo: { fontSize: 11, color: '#ffffff', maxWidth: 110 },
  pairTextOn: { color: '#000000' },
});

