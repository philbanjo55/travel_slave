import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Image, ScrollView, ActivityIndicator } from 'react-native';
import { stopColW } from '../../utils/wide';
import { colors, spacing, radius } from '../../theme';
import { CameraFrame, ago, clockAt, fetchFrames, fetchTripFrames, solverAction } from '../../services/planner';
import { cachedNear, cachedTrip, storeFrames } from '../../services/cameraCache';
import { WeatherRow, conditionsText, tempText, windText, visibilityText, kmhToMph, forecastTag } from '../../services/weather';
import { format } from 'date-fns';
import { FrameModal, useLive, useNow, showFor } from './CameraView';
import { TVote, minSince, nightAt, oldText } from '../../services/cameraAge';
import { tempCOf, visitDayFrames, pictureDayClock } from '../../services/stopPagePure';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from '../../services/supabase';

// The nearest cameras with a stored daylight frame: null while loading,
// [] when none is within 50 km (or the stop has no location). The nearest
// cameras saved on the phone (from any view) show first, then the server's
// newest replace them.
export function useNearbyFrames(coords: { lat: number; lng: number } | null) {
  const [cams, setCams] = useState<CameraFrame[] | null>(null);
  const load = useCallback(() => {
    if (!coords) { setCams([]); return; }
    let fresh = false;
    cachedNear(coords, 3).then(c => { if (!fresh && c) setCams(prev => prev ?? c); });
    fetchFrames(coords, 3)
      .then(r => storeFrames(r.filter(c => c.frame?.url)))
      .then(r => { fresh = true; setCams(r); })
      .catch(() => setCams(prev => prev ?? []));
  }, [coords?.lat, coords?.lng]);
  useEffect(load, [load]);
  return { cams, reload: load };
}

// Sweep 2 (#14, B-13): the cameras' pictures from a visit that is over, taken on its own day nearest its time. Two asks of
// the archive (the newest daylight picture up to half an hour after the visit ends, and up to 4 h after it starts, for a
// visit before first light); per camera the one on the visit's day nearest the visit's middle. null while loading or when
// off; [] when no camera has a picture from that day (the page then shows today's pictures, labelled with their day).
// Nothing is saved to the phone's camera store: it keeps each camera's newest picture.
export function useVisitFrames(coords: { lat: number; lng: number } | null, visit: { date: string; startMs: number; endMs: number; tz: string | null } | null) {
  const [cams, setCams] = useState<CameraFrame[] | null>(null);
  const key = coords && visit ? `${coords.lat},${coords.lng},${visit.date},${visit.startMs},${visit.endMs}` : null;
  useEffect(() => {
    if (!coords || !visit) { setCams(null); return; }
    let alive = true;
    setCams(null);
    const ask = (at: number) => solverAction<{ cameras: CameraFrame[] }>({ action: 'frames', lat: coords.lat, lng: coords.lng, n: 3, at: new Date(at).toISOString() })
      .then(j => j.cameras ?? []).catch(() => [] as CameraFrame[]);
    Promise.all([ask(visit.endMs + 30 * 60000), ask(visit.startMs + 240 * 60000)])
      .then(lists => { if (alive) setCams(visitDayFrames(lists, visit.date, visit.tz, (visit.startMs + visit.endMs) / 2)); });
    return () => { alive = false; };
  }, [key]);
  return cams;
}

// The trip's cameras' newest readings, for "Cameras now: ..." on today's day page (round 10, R3-2): read every 5 min while
// on (today shown), the phone's saved copy first. null = off or nothing yet.
export function useTripCamerasNow(tripId: string | null) {
  const [cams, setCams] = useState<CameraFrame[] | null>(null);
  useEffect(() => {
    if (!tripId) { setCams(null); return; }
    let alive = true, fresh = false;
    cachedTrip(tripId).then(c => { if (alive && !fresh && c) setCams(c); }).catch(() => {});
    const load = () => fetchTripFrames(tripId).then(r => { if (alive) { fresh = true; setCams(r); } }).catch(() => {});
    load();
    const id = setInterval(load, 5 * 60_000);
    return () => { alive = false; clearInterval(id); };
  }, [tripId]);
  return cams;
}

// T's own camera vote now (RPC t_cameras_now, parity Q-11): the trip page's "Cameras now" line is the vote T plans on.
// Read every 5 min while on (today shown), saved on the phone (tvote:<trip>) and read back with no signal (it only counts
// while its hour is recent: cameraAge tVoteNow). failed = the RPC could not be read and nothing is saved (e.g. not there
// yet): the caller falls back to the trip's cameras, saying which ones.
export function useTCamerasNow(tripId: string | null): { vote: TVote | null; failed: boolean } {
  const [st, setSt] = useState<{ vote: TVote | null; failed: boolean }>({ vote: null, failed: false });
  useEffect(() => {
    if (!tripId) { setSt({ vote: null, failed: false }); return; }
    let alive = true;
    const key = `tvote:${tripId}`;
    const saved = () => AsyncStorage.getItem(key).then(v => (v ? (JSON.parse(v) as TVote) : null)).catch(() => null);
    const load = async () => {
      const { data, error } = await supabase.rpc('t_cameras_now', { p_trip: tripId });
      if (!alive) return;
      if (!error) {
        AsyncStorage.setItem(key, JSON.stringify(data ?? null)).catch(() => {});
        setSt({ vote: (data as TVote | null) ?? null, failed: false });
        return;
      }
      const s = await saved();
      if (alive) setSt({ vote: s, failed: !s });
    };
    saved().then(s => { if (alive && s) setSt(x => (x.vote ? x : { vote: s, failed: false })); });
    load().catch(() => { if (alive) setSt(x => (x.vote ? x : { vote: null, failed: true })); });
    const id = setInterval(() => { load().catch(() => {}); }, 5 * 60_000);
    return () => { alive = false; clearInterval(id); };
  }, [tripId]);
  return st;
}

// Each camera's status as the Feeds page has it (round 10, S11 / R3-6: Kelly read "Live · picture 2 min old" on Feeds and
// "time unknown" on a stop page; Moran "Stuck · 3 h 46 min" on Feeds while Swan Lake's page opened on its dark frozen
// picture tagged "time unknown"). The stop page reads the same feeds answer (its picture's own source time, and whether the
// archive found the camera stuck), so both screens give one status per camera. Kept 2 min for every stop page.
export type FeedStatus = { status: 'live' | 'frozen' | 'night' | 'offline'; sourceIso: string | null };
const feedMemo = new Map<string, { at: number; m: Map<string, FeedStatus> }>();
export function useFeedStatus(tripId: string | null | undefined) {
  const [m, setM] = useState<Map<string, FeedStatus> | null>(() => (tripId ? feedMemo.get(tripId)?.m ?? null : null));
  useEffect(() => {
    if (!tripId) { setM(null); return; }
    const hit = feedMemo.get(tripId);
    if (hit) setM(hit.m);
    if (hit && Date.now() - hit.at < 120_000) return;
    let alive = true;
    solverAction<{ cameras: { code: string; status: FeedStatus['status']; live_source_time: string | null }[] }>({ action: 'feeds', trip_id: tripId })
      .then(j => {
        const out = new Map<string, FeedStatus>((j.cameras ?? []).map(c => [c.code, { status: c.status, sourceIso: c.live_source_time ?? null }]));
        feedMemo.set(tripId, { at: Date.now(), m: out });
        if (alive) setM(out);
      }).catch(() => {});
    return () => { alive = false; };
  }, [tripId]);
  return m;
}
// A stuck or not-answering camera never leads when another one works; night ones after the working ones.
const leadRank = (st: FeedStatus | undefined) => (!st ? 1 : st.status === 'live' ? 0 : st.status === 'night' ? 2 : 3);

const W = stopColW() - spacing.xl * 2;   // the window's width; the stop page's details column on a laptop
const H = Math.round(W * 0.66);

// TEST app only (mockup S3e): the nearest camera's picture, swipe for the
// next two, with the forecast for the stop's time written over it. Tap opens
// the full frame with Live and the label buttons.
// compact (planner look round 2, Phil 28 Nov 2026): the band under the picture is the temperature, one weather line and
// "3 cameras · 7:10 AM ›" (opens the picture with Live).
// past (sweep 2 #14, B-13): the visit is over. No live picture; each picture carries its own day and time ("Tue 1 Dec
// 10:45 AM" when the archive had one from the visit's day, else "Today 4:35 PM": today's sky, not the visit's).
export default function StopCameraHero({ cams: camsIn, weather, timeLabel, onClosed, dayDate, compact, tripId, past }: {
  cams: CameraFrame[] | null; weather: WeatherRow | null; timeLabel?: string | null; onClosed: () => void; dayDate?: string | null; compact?: boolean;
  tripId?: string | null; past?: { tz: string | null; onDay: boolean } | null;
}) {
  const feed = useFeedStatus(tripId);
  // the cameras in distance order, a working one first (R3-6)
  const cams = useMemo(() => camsIn ? camsIn.map((c, i) => ({ c, i })).sort((a, b) => (leadRank(feed?.get(a.c.camera.code)) - leadRank(feed?.get(b.c.camera.code))) || a.i - b.i).map(x => x.c) : camsIn,
    [camsIn, feed]);
  const [page, setPage] = useState(0);
  const [open, setOpen] = useState<CameraFrame | null>(null);
  // Phil (1 Nov 2026): the stop page shows the camera live, day and night (the shown camera
  // only, every 60 s), not the saved frame (up to an hour old); the saved picture only when
  // the camera doesn't answer.
  const cur = cams?.[page];
  const live = useLive(cur?.camera, !!cur && !open && !past, 60_000);
  const now = useNow();
  // Walk-through S11 (1 Dec 2026): "live" only for a picture whose own time is recent; a still with no time
  // says so, and at night there the last saved daylight picture shows with its own age.
  const fs = cur ? feed?.get(cur.camera.code) : undefined;
  // one status per camera with Feeds (round 12, R3-6): its night and stuck come from the same feeds answer
  const show = cur ? showFor(cur, live, now, { sourceIso: fs?.sourceIso ?? null, stuck: fs?.status === 'frozen', night: nightAt(cur.camera.lat, cur.camera.lng, now) ?? (fs ? fs.status === 'night' : null) }) : null;
  const pastChip = (c: CameraFrame) => pictureDayClock(c.frame?.taken_at ?? c.frame?.captured_at, past?.tz ?? c.camera.tz, now) ?? 'time unknown';
  const savedChip = (c: CameraFrame) => { const m = minSince(c.frame!.taken_at ?? c.frame!.captured_at, now); return `saved · ${m != null ? oldText(m) : 'time unknown'}`; };
  if (cams == null) {
    return <View style={[styles.box, styles.loading]}><ActivityIndicator color={colors.textTertiary} /></View>;
  }
  const w = weather && weather.temperature_c != null ? weather : null;
  const gust = w?.wind_gusts_kmh != null ? Math.round(kmhToMph(w.wind_gusts_kmh)) : null;
  const line = w ? [
    conditionsText(w.weather_code),
    w.cloud_cover_pct != null ? `cloud ${w.cloud_cover_pct}%` : null,
    w.wind_speed_kmh != null ? `wind ${windText(w.wind_speed_kmh).replace(' mph', '')}${gust != null ? `, gusts ${gust}` : ''} mph` : null,
    w.visibility_m != null ? visibilityText(w.visibility_m) : null,
  ].filter(Boolean).join(' · ') : null;
  return (
    <View style={styles.wrap}>
      <View style={styles.pic}>
      <ScrollView horizontal pagingEnabled showsHorizontalScrollIndicator={false} style={styles.box}
        onMomentumScrollEnd={e => setPage(Math.round(e.nativeEvent.contentOffset.x / W))}>
        {cams.map(c => (
          <TouchableOpacity key={c.camera.code} activeOpacity={0.9} onPress={() => setOpen(c)}
            accessibilityLabel={`Camera ${c.camera.name}. Tap for the full picture and Live.`}>
            <Image source={{ uri: !past && c === cur && live && !live.failed && show && !show.useSaved ? live.uri : c.frame!.url! }} style={styles.image} resizeMode="cover" />
            <View style={styles.topRow}>
              {/* the camera's name in full, no code (round 10, NEWER-8: "GT-MORAN · Teton Range from Moran (Buffalo Valle…") */}
              <Text style={styles.chip} numberOfLines={2}>
                {c.camera.name}{c.camera.distance_km != null ? ` · ${c.camera.distance_km} km` : ''}
              </Text>
              <Text style={[styles.chip, styles.chipTime, !past && c === cur && show?.live && styles.chipLive]}
                accessibilityLabel={past ? `Picture taken ${pastChip(c)}${past.onDay ? '' : ', not on this visit\'s day'}` : undefined}>
                {past ? pastChip(c) : c === cur && show ? show.chip : savedChip(c)}
              </Text>
            </View>
          </TouchableOpacity>
        ))}
      </ScrollView>
      {cams.length > 1 ? (
        <View style={styles.dots} pointerEvents="none">
          {cams.map((c, i) => <View key={c.camera.code} style={[styles.dot, i === page && styles.dotOn]} />)}
        </View>
      ) : null}
      </View>
      {compact ? (
        <TouchableOpacity style={styles.forecast} activeOpacity={0.85} onPress={() => cur && setOpen(cur)}
          accessibilityRole="button" accessibilityLabel={`Forecast${timeLabel ? ` at ${timeLabel}` : ''}${w ? `: ${tempText(tempCOf(w))}, ${conditionsText(w.weather_code)}` : ''}. ${cams.length} camera${cams.length === 1 ? '' : 's'}: open the picture`}>
          {w ? <Text style={styles.temp}>{tempText(tempCOf(w))}</Text> : null}
          <View style={{ flex: 1 }}>
            {w ? <Text style={styles.line} numberOfLines={1}>{conditionsText(w.weather_code)}{w.wind_speed_kmh != null ? ` · wind ${windText(w.wind_speed_kmh).replace(' mph', '')}` : ''}{forecastTag(w, dayDate) ? ` · ${forecastTag(w, dayDate)}` : ''}</Text> : null}
            <Text style={styles.forecastLabel} numberOfLines={1}>
              {cams.length} camera{cams.length === 1 ? '' : 's'}{past ? (cur ? ` · ${pastChip(cur)}` : '') : show ? ` · ${show.short}` : ''} ›
            </Text>
          </View>
        </TouchableOpacity>
      ) : null}
      {/* The forecast sits under the picture (Phil, 1 Nov 2026: over it, its dark band hid the view). */}
      {w && !compact ? (
        <View style={styles.forecast}>
          <Text style={styles.temp}>{tempText(tempCOf(w))}</Text>
          <View style={{ flex: 1 }}>
            <Text style={styles.forecastLabel}>FORECAST{timeLabel ? ` AT ${timeLabel.toUpperCase()}` : ''}</Text>
            {forecastTag(w, dayDate) ? <Text style={styles.forecastTag}>{forecastTag(w, dayDate)!.toUpperCase()}</Text> : null}
            {line ? <Text style={styles.line} numberOfLines={2}>{line}</Text> : null}
          </View>
        </View>
      ) : null}
      <FrameModal item={open} status={open ? feed?.get(open.camera.code) ?? null : null} onClose={() => { setOpen(null); onClosed(); }} />
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { marginHorizontal: spacing.xl, marginBottom: spacing.lg, borderRadius: radius.lg, overflow: 'hidden' },
  box: { width: W, height: H, backgroundColor: colors.surface },
  loading: { marginHorizontal: spacing.xl, marginBottom: spacing.lg, borderRadius: radius.lg, alignItems: 'center', justifyContent: 'center' },
  image: { width: W, height: H, backgroundColor: colors.surfaceElevated },
  topRow: { position: 'absolute', left: 8, right: 8, top: 8, flexDirection: 'row', gap: 6, alignItems: 'flex-start' },
  chip: {
    flexShrink: 1, fontSize: 10, fontWeight: '700', color: '#ffffff', backgroundColor: 'rgba(0,0,0,0.6)',
    paddingHorizontal: 7, paddingVertical: 3, borderRadius: 4, overflow: 'hidden',
  },
  chipTime: { flexShrink: 0, marginLeft: 'auto' },
  chipLive: { backgroundColor: 'rgba(90,170,122,0.85)' },
  pic: { width: W, height: H },
  forecast: {
    flexDirection: 'row', alignItems: 'center', gap: spacing.md, paddingHorizontal: 12, paddingVertical: 8,
    backgroundColor: colors.surface,
  },
  forecastLabel: { fontSize: 10, fontWeight: '700', letterSpacing: 1.2, color: colors.textSecondary },
  forecastTag: { fontSize: 10, fontWeight: '700', letterSpacing: 1, color: colors.signalWarning, marginTop: 1 },
  temp: { fontFamily: 'Georgia', fontSize: 26, color: colors.textPrimary, lineHeight: 30 },
  line: { fontSize: 12, color: colors.textPrimary },
  dots: { position: 'absolute', right: 12, bottom: 14, flexDirection: 'row', gap: 4 },
  dot: { width: 6, height: 6, borderRadius: 3, backgroundColor: 'rgba(255,255,255,0.4)' },
  dotOn: { width: 16, backgroundColor: '#ffffff' },
});
