import React, { useCallback, useEffect, useRef, useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, Image, RefreshControl, ActivityIndicator, AppState } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useNavigation, useRoute, useIsFocused } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { format } from 'date-fns';
import { solverAction, ago } from '../services/planner';
import { useLive, useNow, showFor } from '../components/planner/CameraView';
import { nightAt, pictureClock, pictureWords, readingLine, CamBadge } from '../services/cameraAge';
import { colors, typography, spacing } from '../theme';
import { useTripStore } from '../store/tripStore';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { savedPictures } from '../services/cameraCache';

// Feeds (TEST app only, Phil 3 Nov 2026): every live feed for the trip on one page, an addition to
// the stop pages. Cameras within 50 km with what the archive saw (live, frozen, night, offline) and
// the time the picture itself was taken when its source says so; the nearby airport's newest
// report; when the forecasts and T's plans last updated. Refreshes every minute while open; nothing
// downloads with the screen hidden or the app in the background.

type FeedCamera = {
  code: string; name: string; source: string | null; distance_km: number | null; tz: string | null;
  lat?: number | null; lng?: number | null;  // solver-actions feeds since 1 Dec 2026 (sun at the camera)
  status: 'live' | 'frozen' | 'night' | 'offline'; stale_reason: string | null;
  image_url: string; live_url: string; live_time: string | null; live_source_time: string | null; last_checked: string | null;
  frame: null | { url: string | null; taken_at: string; label: string | null; hills_visible: boolean | null; cloud_on_hills: string | null; peaks?: string | null; note: string | null; has_clock?: boolean };
};
type FeedStation = {
  icao: string; name: string | null; distance_km: number | null; hidden_ceiling_ft: number | null; peaks_hidden: boolean | null;
  obs: null | { hr: string; fetched_at: string | null; ceiling_ft: number | null; lowest_cloud_ft: number | null; cloud_pct: number | null;
                visibility_m: number | null; temperature_c: number | null; wx_string: string | null; fog: boolean | null };
};
type Feeds = {
  now: string; cameras: FeedCamera[]; stations: FeedStation[];
  // ensemble_run is one time per weather model ({ gfs025: iso, ecmwf_ifs025: iso, ... }).
  updated: { forecast: string | null; ensemble: string | null; ensemble_run: string | Record<string, string> | null; planner_scores: string | null; plan: string | null;
             // T's own times (parity Q-04; absent from an older server)
             t_forecast?: string | null; t_pulling?: boolean | null; cameras_read?: string | null };
};

const REFRESH_MS = 60_000;
// The last answer is kept on the phone per trip (offline sweep 2, Dec 2026: with no signal the page showed nothing and
// said 'weak signal?'), shown with no signal under 'No signal · showing cameras from <time>'.
const SAVED_KEY = (tripId: string) => `pf_feeds_${tripId}`;
async function readSaved(tripId: string): Promise<Feeds | null> {
  try {
    const v = await AsyncStorage.getItem(SAVED_KEY(tripId));
    const j = v ? JSON.parse(v) : null;
    if (!j || !Array.isArray(j.cameras) || !j.now) return null;
    // each camera's own picture saved on the phone (cameraCache), when it has one: the copy's links have expired
    const pics = await savedPictures().catch(() => ({} as Record<string, { url: string; taken_at: string }>));
    j.cameras = j.cameras.map((c: FeedCamera) => {
      const p = pics[c.code];
      if (!p) return c;
      if (c.frame && p.taken_at < c.frame.taken_at) return c;
      return { ...c, frame: { ...(c.frame ?? { label: null, hills_visible: null, cloud_on_hills: null, note: null }), url: p.url, taken_at: p.taken_at } };
    });
    return j as Feeds;
  } catch { return null; }
}
const STATUS: Record<FeedCamera['status'], { text: string; color: string }> = {
  live: { text: 'Live', color: colors.signalOk },
  frozen: { text: 'Stuck', color: '#d9a441' },
  night: { text: 'Night', color: colors.textSecondary },
  offline: { text: 'Offline', color: '#d05a5a' },
};
// The badge follows what the picture on show really is (cameraAge.camShow).
const BADGE: Record<CamBadge, { text: string; color: string }> = {
  live: STATUS.live, night: STATUS.night, stuck: STATUS.frozen, off: { text: 'Not answering', color: STATUS.offline.color },
  old: { text: 'Behind', color: '#d9a441' }, unknown: { text: 'Time unknown', color: colors.textSecondary },
  printed: { text: 'Time on picture', color: colors.textSecondary },
  loading: { text: 'Loading', color: colors.textSecondary },
};
// Every time on the page is shown in the cameras' own time (the trip's time), 12-hour, so the
// camera's printed clock, the archive and the airport all read the same way (3 Nov 2026: the
// camera's "13:30" sat next to phone-time "3:30 PM"). A bad value shows a dash, never a crash.
function clock(iso: string | null | undefined, tz?: string | null, seconds = false): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (!Number.isFinite(d.getTime())) return '—';
  try {
    // plain spaces (Android writes a narrow no-break space before AM / PM), as planner.ts clockAt
    return new Intl.DateTimeFormat('en-US', { timeZone: tz ?? undefined, hour: 'numeric', minute: '2-digit', ...(seconds ? { second: '2-digit' } : {}) }).format(d)
      .replace(/[\u00a0\u202f\u2009]/g, ' ');
  } catch { return format(d, seconds ? 'h:mm:ss a' : 'h:mm a'); }
}
// "Dec 6": a date in the trip's time zone (never the phone's)
function dayIn(iso: string, tz: string | null): string {
  try { return new Intl.DateTimeFormat('en-US', { timeZone: tz ?? undefined, month: 'short', day: 'numeric' }).format(new Date(iso)); }
  catch { return format(new Date(iso), 'MMM d'); }
}
function tzName(tz: string | null | undefined): string | null {
  if (!tz) return null;
  try {
    const n = new Intl.DateTimeFormat('en-US', { timeZone: tz, timeZoneName: 'short' }).formatToParts(new Date())
      .find(p => p.type === 'timeZoneName')?.value;
    // "GMT+0" says less than the place: "Faroe time".
    return n && !/^(GMT|UTC)/.test(n) ? n : `${tz.split('/').pop()!.replace(/_/g, ' ')} time`;
  } catch { return tz; }
}
// An airport report older than this is not "the weather now"; one silent a day is not reporting.
const STATION_OLD_MIN = 180;
const STATION_DEAD_MIN = 24 * 60;
const ageMin = (iso: string) => (Date.now() - Date.parse(iso)) / 60000;
// "3:20 PM", or "Dec 14, 3:20 PM" when it is not today there
function savedWhen(iso: string, tz: string | null): string {
  return dayIn(iso, tz) === dayIn(new Date().toISOString(), tz) ? clock(iso, tz) : `${dayIn(iso, tz)}, ${clock(iso, tz)}`;
}

type View_ = { y: number; h: number };

// Every camera is live from the moment Feeds opens and reloads itself every 30 s (Phil, 3 Nov
// 2026: "if I'm there I wanna see live at the moment it loads"). The archived picture shows
// until the live one arrives, and stays if the camera stops answering. Cards far off screen
// stop downloading and keep their last picture.
function CameraCard({ c, tz, paused, view, saved }: { c: FeedCamera; tz: string | null; paused: boolean; view: View_ | null; saved?: boolean }) {
  const [box, setBox] = useState<{ y: number; h: number } | null>(null);
  const near = !view || !box || (box.y + box.h > view.y - view.h * 0.5 && box.y < view.y + view.h * 1.5);
  // The archived picture's address is signed again on every refresh, so a new address does not
  // mean a new picture: keep the old one while the picture is the same.
  const shown = useRef<{ taken: string | null; url: string | null }>({ taken: null, url: null });
  if (c.frame?.taken_at !== shown.current.taken || !shown.current.url) shown.current = { taken: c.frame?.taken_at ?? null, url: c.frame?.url ?? null };
  const live = useLive({ code: c.code, name: c.name, island: '', lat: 0, lng: 0, image_url: c.image_url, live_url: c.live_url, live_time: c.live_time, distance_km: c.distance_km, tz: c.tz }, true, undefined, paused || !near || !!saved);
  const now = useNow();
  const ctz = c.tz ?? tz;
  // Walk-through X6 (1 Dec 2026): ONE age per picture, its own; "Live" only when that is recent; a still with no
  // time of its own is "time unknown", and at night there (or stuck) the last saved daylight picture shows.
  const frame = c.frame ? { id: '', captured_at: c.frame.taken_at, taken_at: c.frame.taken_at, url: shown.current.url, label: c.frame.label,
    hills_visible: c.frame.hills_visible, cloud_on_hills: c.frame.cloud_on_hills, peaks: c.frame.peaks, sun_on_land: null, label_note: c.frame.note,
    label_model: null, label_error: null, phil_label: null, has_clock: !!c.frame.has_clock } : null;
  const night = nightAt(c.lat, c.lng, now) ?? c.status === 'night';
  const show = showFor({ camera: { code: c.code, name: c.name, island: '', lat: c.lat ?? 0, lng: c.lng ?? 0, image_url: c.image_url, distance_km: c.distance_km, tz: ctz },
    frame }, live, now, { sourceIso: c.live_source_time, stuck: c.status === 'frozen', night });
  const st = saved ? { text: 'Saved', color: colors.textSecondary } : paused ? { text: 'Paused', color: colors.textSecondary } : BADGE[show.badge];
  // the saved copy loads no camera (no signal): no 'loading the camera' on it
  const fresh = saved ? show.line.replace(/ · loading the camera$/, '') : paused ? `Paused · ${show.line}` : show.line;
  // The reading belongs to the saved picture: no second age, but say which picture when the live one is on show.
  const read = pictureWords(c.frame?.label, c.frame?.hills_visible, c.frame?.cloud_on_hills, c.frame?.peaks);
  // with its day when it is not today there (sweep 2, C-10)
  const savedClock = c.frame ? pictureClock(c.frame.taken_at, ctz, now) : null;
  const usingSaved = show.useSaved || !live || live.failed;
  // a stuck camera names its picture's time (round 15, N7-6), with the day when it is not today there
  const stuckNow = show.badge === 'stuck';
  const peaks = readingLine(read, savedClock, !usingSaved, stuckNow);
  const uri = !usingSaved && live ? live.uri : shown.current.url ?? live?.uri ?? undefined;
  return (
    <View style={styles.card} onLayout={e => setBox({ y: e.nativeEvent.layout.y, h: e.nativeEvent.layout.height })}>
      <View style={styles.cardHead}>
        <View style={{ flex: 1 }}>
          {/* names and the source line wrap (round 8, NEWER-8: "Teton Range from Dornan's, Moo…", "Dornan's l…") */}
          <Text style={styles.camName} numberOfLines={2}>{c.name}</Text>
          <Text style={styles.small} numberOfLines={2}>{c.distance_km != null ? `${c.distance_km} km from your nearest stop` : ''}{c.distance_km != null && c.source ? ' · ' : ''}{c.source ?? ''}</Text>
        </View>
        <View style={[styles.pill, { borderColor: st.color }]}>
          <View style={[styles.dot, { backgroundColor: st.color }]} />
          <Text style={[styles.pillText, { color: st.color }]}>{st.text}</Text>
        </View>
      </View>
      {uri ? <Image source={{ uri }} style={styles.pic} resizeMode="cover" /> : <View style={[styles.pic, styles.picEmpty]}><Text style={styles.small}>No picture</Text></View>}
      <Text style={styles.fresh}>{fresh}</Text>
      {peaks ? <Text style={styles.small}>{peaks}</Text> : null}
    </View>
  );
}

export default function FeedsScreen() {
  const navigation = useNavigation<any>();
  const { tripId } = (useRoute().params ?? {}) as { tripId: string };
  const focused = useIsFocused();
  const [data, setData] = useState<Feeds | null>(null);
  const [fromSaved, setFromSaved] = useState(false);
  const gotFresh = useRef(false);
  const [err, setErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [active, setActive] = useState(AppState.currentState === 'active');
  const [paused, setPaused] = useState(false);
  const [view, setView] = useState<View_ | null>(null);
  const listY = useRef(0);
  useEffect(() => { const s = AppState.addEventListener('change', x => setActive(x === 'active')); return () => s.remove(); }, []);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const j = await solverAction<Feeds>({ action: 'feeds', trip_id: tripId });
      gotFresh.current = true; setData(j); setFromSaved(false); setErr(null);
      AsyncStorage.setItem(SAVED_KEY(tripId), JSON.stringify(j)).catch(() => {});
    }
    catch (e: any) {
      const m = String(e?.message ?? e);
      setErr(/weak signal|network|fetch/i.test(m) ? 'Feeds did not load (weak signal?). Pull down to try again.' : `Feeds did not load: ${m}`);
    }
    finally { setLoading(false); }
  }, [tripId]);
  // the phone's copy first, shown until (or unless) the server answers
  useEffect(() => {
    let live = true;
    readSaved(tripId).then(j => { if (live && j && !gotFresh.current) { setData(j); setFromSaved(true); } });
    return () => { live = false; };
  }, [tripId]);
  useEffect(() => {
    if (!focused || !active) return;
    load();
    const id = setInterval(load, REFRESH_MS);
    return () => clearInterval(id);
  }, [focused, active, load]);

  const u = data?.updated;
  // The trip's time: the cameras' zone (all of a trip's cameras share one).
  // the trip's own zone first (F11, 7 Dec 2026: 'silent since' read the phone's date), else the cameras'
  const tripTz = useTripStore((st: any) => (st.currentTripData?.trip?.id === tripId ? st.currentTripData?.trip?.timezone ?? null : null));
  const tz = tripTz ?? data?.cameras.find(c => c.tz)?.tz ?? null;
  const tzLabel = tzName(tz);
  // Stacked: the name on one line, the time under it, so nothing runs off a phone's edge
  // (3 Nov 2026: the Ensemble row ran past the right margin).
  const row = (label: string, iso: string | null | undefined, note?: string | null) => (
    <View style={styles.updRow} key={label}>
      <Text style={styles.updLabel}>{label}</Text>
      <Text style={styles.updVal}>{iso ? `${clock(iso, tz)} · ${ago(iso)}` : 'Not yet'}</Text>
      {note ? <Text style={styles.small}>{note}</Text> : null}
    </View>
  );
  // An airport silent for a day is not reporting: one line for it, not a card (Driggs, silent
  // since 13 Oct 2026, showed a 22-day-old report).
  const stations = data?.stations ?? [];
  const silent = stations.filter(s => !s.obs || ageMin(s.obs.hr) > STATION_DEAD_MIN);
  const reporting = stations.filter(s => !silent.includes(s));

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => navigation.goBack()} style={styles.backBtn}>
          <Ionicons name="chevron-back" size={22} color={colors.textPrimary} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Feeds</Text>
        {loading ? <ActivityIndicator size="small" color={colors.textSecondary} /> : null}
        {data?.cameras.length && !fromSaved ? (
          <TouchableOpacity onPress={() => setPaused(p => !p)} style={styles.pauseBtn} accessibilityLabel={paused ? 'Resume live' : 'Pause live'}>
            <Ionicons name={paused ? 'play' : 'pause'} size={14} color={colors.textPrimary} />
            <Text style={styles.pauseText}>{paused ? 'Resume' : 'Pause'}</Text>
          </TouchableOpacity>
        ) : null}
      </View>
      <ScrollView contentContainerStyle={styles.list}
        onLayout={e => { const h = e.nativeEvent.layout.height; setView(v => ({ y: v?.y ?? 0, h })); }}
        onScroll={e => { listY.current = e.nativeEvent.contentOffset.y; setView(v => v ? { ...v, y: listY.current } : v); }}
        scrollEventThrottle={400}
        refreshControl={<RefreshControl refreshing={false} onRefresh={load} tintColor={colors.textSecondary} />}>
        {data && fromSaved ? (
          <Text style={styles.err} accessibilityLabel={`${err ? 'No signal' : 'Saved copy'} · showing cameras from ${savedWhen(data.now, tz)}`}>
            {err ? `No signal · showing cameras from ${savedWhen(data.now, tz)}` : `Showing cameras from ${savedWhen(data.now, tz)} · checking for newer…`}
          </Text>
        ) : err ? <Text style={styles.err}>{data ? `Could not refresh. Showing what was checked at ${clock(data.now, tz)}.` : err}</Text> : null}
        {data && tzLabel ? <Text style={[styles.small, { paddingTop: spacing.md }]}>Times are trip time ({tzLabel}). {fromSaved ? '' : 'Cameras reload every 30 seconds.'}</Text> : null}
        {!data && !err ? <Text style={styles.small}>Loading…</Text> : null}

        {data ? <Text style={styles.section}>CAMERAS</Text> : null}
        {data && !data.cameras.length ? <Text style={styles.small}>No cameras within 50 km of this trip.</Text> : null}
        {data?.cameras.map(c => <CameraCard key={c.code} c={c} tz={tz} paused={paused} view={view} saved={fromSaved} />)}

        {stations.length ? <Text style={styles.section}>AIRPORT REPORT</Text> : null}
        {reporting.map(s => {
          // A report hours old is not the weather now (Driggs last reported 13 Oct).
          const old = !s.obs || ageMin(s.obs.hr) > STATION_OLD_MIN;
          // No ceiling in a fresh report means no low cloud deck: the peaks are clear.
          const hidden = old ? null : s.peaks_hidden ?? (s.hidden_ceiling_ft && s.obs && s.obs.ceiling_ft == null ? false : null);
          const pill = old ? { text: 'Old report', color: STATUS.offline.color }
            : hidden != null ? { text: hidden ? 'Peaks hidden' : 'Ceiling clear', color: hidden ? '#d9a441' : colors.signalOk } : null;
          return (
          <View key={s.icao} style={styles.card}>
            <View style={styles.cardHead}>
              <View style={{ flex: 1 }}>
                <Text style={styles.camName}>{s.name ?? s.icao} ({s.icao})</Text>
                <Text style={styles.small}>{s.obs ? `Report ${clock(s.obs.hr, tz)} · ${ago(s.obs.hr)}` : 'No report'}{s.distance_km != null ? ` · ${s.distance_km} km from a stop` : ''}</Text>
              </View>
              {pill ? (
                <View style={[styles.pill, { borderColor: pill.color }]}>
                  <Text style={[styles.pillText, { color: pill.color }]}>{pill.text}</Text>
                </View>
              ) : null}
            </View>
            {s.obs && !old ? (
              <Text style={styles.small}>
                {s.obs.ceiling_ft != null ? `Ceiling ${s.obs.ceiling_ft.toLocaleString()} ft` : 'No ceiling'}
                {s.hidden_ceiling_ft ? ` (peaks hide below ${s.hidden_ceiling_ft.toLocaleString()} ft)` : ''}
                {s.obs.cloud_pct != null ? ` · cloud ${s.obs.cloud_pct}%` : ''}
                {s.obs.visibility_m != null ? ` · visibility ${(s.obs.visibility_m / 1000).toFixed(0)} km` : ''}
                {s.obs.temperature_c != null ? ` · ${Math.round(s.obs.temperature_c)}°C` : ''}
                {s.obs.fog ? ' · fog' : ''}{s.obs.wx_string ? ` · ${s.obs.wx_string}` : ''}
              </Text>
            ) : null}
          </View>
          );
        })}
        {silent.length ? (
          <Text style={styles.small}>Not reporting: {silent.map(s => `${s.name ?? s.icao} (${s.icao})${s.obs ? `, silent since ${dayIn(s.obs.hr, tz)}` : ''}`).join('; ')}.</Text>
        ) : null}

        {u ? <Text style={styles.section}>LAST UPDATED</Text> : null}
        {u ? (
          <View style={styles.card}>
            {/* T's own times (parity Q-04, Phil 2 Dec 2026): the forecast T plans on, its newest plan, the camera readings
                it uses; then the stop cards' weather, named as such. The old planner's ensemble and score rows are gone. */}
            {row("T's forecast", u.t_forecast, u.t_pulling ? 'Getting the newest weather…' : null)}
            {row("T's newest plan", u.plan)}
            {row('Cameras read', u.cameras_read)}
            {row('Stop weather (stop cards)', u.forecast)}
          </View>
        ) : null}
        {data ? <Text style={[styles.small, { marginTop: spacing.lg }]}>Checked {clock(data.now, tz)}. Pull down to refresh.</Text> : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  header: {
    flexDirection: 'row', alignItems: 'center', paddingHorizontal: spacing.lg, paddingVertical: spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.border, gap: spacing.sm,
  },
  backBtn: { padding: spacing.xs },
  headerTitle: { fontSize: 16, fontWeight: '600', color: colors.textPrimary, flex: 1 },
  list: { paddingHorizontal: spacing.lg, paddingBottom: spacing.xl * 2 },
  section: { ...typography.labelLarge, paddingTop: spacing.xl, paddingBottom: spacing.sm },
  card: { backgroundColor: colors.surface, borderRadius: 10, borderWidth: 1, borderColor: colors.border, padding: spacing.md, marginBottom: spacing.md, gap: spacing.sm },
  cardHead: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  camName: { fontSize: 15, fontWeight: '600', color: colors.textPrimary },
  small: { fontSize: 12, color: colors.textSecondary },
  err: { fontSize: 13, color: '#d05a5a', paddingTop: spacing.md },
  pill: { flexDirection: 'row', alignItems: 'center', gap: 5, borderWidth: 1, borderRadius: 12, paddingHorizontal: 8, paddingVertical: 3 },
  dot: { width: 7, height: 7, borderRadius: 4 },
  pillText: { fontSize: 12, fontWeight: '600' },
  pic: { width: '100%', aspectRatio: 16 / 9, borderRadius: 6, backgroundColor: colors.surfaceElevated },
  picEmpty: { alignItems: 'center', justifyContent: 'center' },
  fresh: { fontSize: 13, color: colors.textPrimary },
  pauseBtn: { flexDirection: 'row', alignItems: 'center', gap: 4, borderWidth: 1, borderColor: colors.border, borderRadius: 14, paddingHorizontal: 10, paddingVertical: 5 },
  pauseText: { fontSize: 12, fontWeight: '600', color: colors.textPrimary },
  updRow: { gap: 2, paddingVertical: 2 },
  updLabel: { fontSize: 13, fontWeight: '600', color: colors.textPrimary },
  updVal: { fontSize: 13, color: colors.textSecondary },
});
