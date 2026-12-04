import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Image, Modal, ActivityIndicator, AppState } from 'react-native';
import { useIsFocused } from '@react-navigation/native';
import { Ionicons } from '@expo/vector-icons';
import { format } from 'date-fns';
import { CameraFrame, PhilLabel, labelFrame, frameSummary, ago, clockAt, solverAction } from '../../services/planner';
import { colors, spacing, radius, typography } from '../../theme';
import { shortStop } from '../../services/dayOrder';
import { STOPPED_ALT, YT_LAG_MIN, isYouTubeStill, camShow, minSince, minSinceSunBelow, minSinceSunDown, nightAt, oldText, pictureClock } from '../../services/cameraAge';

const LABELS: { key: PhilLabel; text: string }[] = [
  { key: 'clear', text: 'Hills clear' },
  { key: 'cloud_on_hills', text: 'Cloud on hills' },
  { key: 'fog', text: 'Fog' },
  { key: 'cant_tell', text: "Can't tell" },
];

// Tap-to-label buttons for one frame. Phil's label is the scoreboard's ground
// truth and is kept apart from Claude's.
export function LabelButtons({ frameId, value, onChange }: {
  frameId: string; value: string | null; onChange?: (v: PhilLabel | null) => void;
}) {
  const [current, setCurrent] = useState<string | null>(value);
  const [busy, setBusy] = useState(false);
  const pick = async (v: PhilLabel) => {
    const next = current === v ? null : v;
    setBusy(true);
    try { await labelFrame(frameId, next); setCurrent(next); onChange?.(next); } catch { /* keep the old value */ }
    setBusy(false);
  };
  return (
    <View style={styles.labelRow}>
      {LABELS.map(l => {
        const on = current === l.key;
        return (
          <TouchableOpacity key={l.key} onPress={() => pick(l.key)} disabled={busy}
            style={[styles.labelBtn, on && styles.labelBtnOn]} accessibilityState={{ selected: on }}>
            <Text style={[styles.labelText, on && styles.labelTextOn]}>{l.text}</Text>
          </TouchableOpacity>
        );
      })}
    </View>
  );
}

const LIVE_REFRESH_MS = 30_000;

// Templated archives (TetonCam: .../{YYYY}/{MM}/{DD}/{HHmm}.jpg every 15 min, camera-local):
// the newest two file names by the clock, newest first. The server's address waits 10 min for
// an upload, so Live showed a picture up to 25 min old while a newer one was there (3 Nov 2026:
// Live 13:15 at 13:37 while the archive had 13:30); the phone tries the newer names first.
export function templateSlots(template: string, tz: string | null | undefined, now = new Date()): { url: string; time: string; at: number }[] {
  const step = 15 * 60_000;
  const out: { url: string; time: string; at: number }[] = [];
  for (let k = 0; k < 2; k++) {
    const t = new Date(Math.floor(now.getTime() / step) * step - k * step);
    const p: Record<string, string> = {};
    try {
      for (const x of new Intl.DateTimeFormat('en-CA', { timeZone: tz ?? 'UTC', year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(t)) p[x.type] = x.value;
    } catch { return []; }
    out.push({ url: template.replace('{YYYY}', p.year).replace('{MM}', p.month).replace('{DD}', p.day).replace('{HHmm}', p.hour + p.minute),
               time: `${p.hour}:${p.minute}`, at: t.getTime() });
  }
  return out;
}

// How old a live picture is, as an age, not a clock time (Phil, 29 Nov 2026: "I wanna know how long ago it was, not
// what time it was"; "if there's no clock on the camera just say that and how old the last pull is ... '5 min old'").
export function useNow(everyMs = 15_000): number {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const id = setInterval(() => setNow(Date.now()), everyMs); return () => clearInterval(id); }, [everyMs]);
  return now;
}
export { oldText };
// Minutes since a camera-local "13:30" (from a file name or the camera's clock), today in its zone.
export function localAgeMin(hm: string, tz: string | null | undefined, now = Date.now()): number | null {
  const m = hm.match(/^(\d{1,2}):(\d{2})/);
  if (!m) return null;
  try {
    const p: Record<string, string> = {};
    for (const x of new Intl.DateTimeFormat('en-US', { timeZone: tz ?? undefined, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(now))) p[x.type] = x.value;
    let d = Number(p.hour) * 60 + Number(p.minute) - (Number(m[1]) * 60 + Number(m[2]));
    if (d < -5) d += 1440; // yesterday's picture
    return Math.max(0, d);
  } catch { return null; }
}
// How old a live picture is by its OWN time (walk-through S11, 1 Dec 2026): the camera-local time in its address
// (templated archives, Roundshot), else its server's Last-Modified. null = the picture carries no time (YouTube
// stills); when it was fetched is never its age. camShow (services/cameraAge) turns this into the words.
export function liveMin(live: { picture: string | null }, tz: string | null | undefined, now: number, sourceIso?: string | null): number | null {
  if (live.picture) return localAgeMin(live.picture, tz, now);
  return minSince(sourceIso, now);
}
// The words for one camera's picture on show: live (with its own age), saved (with its own age), or neither.
export function showFor(c: CameraFrame, live: { picture: string | null; failed: boolean; at?: Date } | null, now: number, opts?: { sourceIso?: string | null; stuck?: boolean; night?: boolean | null; printsClock?: boolean }) {
  const savedAt = c.frame ? c.frame.taken_at ?? c.frame.captured_at : null;
  const night = opts?.night ?? nightAt(c.camera.lat, c.camera.lng, now) ?? false;
  // (round 12, R4-6) how long it has been dark at the camera, and the saved picture's time there: a camera that stopped in
  // daylight says "stopped at 12:05 PM", not "night there"
  const hasPos = !!c.camera.lat || !!c.camera.lng;
  const sunDownMin = hasPos ? minSinceSunDown(c.camera.lat, c.camera.lng, now) : null;
  // minutes since the sun went below 3 deg at the camera, to the minute: the one stopped-camera rule (round 13, N5-2; sweep 2 N1)
  const lowSunMin = hasPos ? minSinceSunBelow(c.camera.lat, c.camera.lng, now, STOPPED_ALT) : null;
  // with its day when it is not today there (sweep 2, C-10: "Camera stopped at 3:46 PM" was yesterday's 3:46 PM)
  const savedClock = pictureClock(savedAt, c.camera.tz, now);
  let lm = live && !live.failed ? liveMin(live, c.camera.tz, now, opts?.sourceIso) : null;
  // A YouTube still has no time of its own: since this phone downloaded it + the measured lag (YT_LAG_MIN), in daylight
  // and while the camera is not stuck (those keep the saved daylight picture).
  const est = lm == null && !!live && !live.failed && !!live.at && !night && !opts?.stuck && isYouTubeStill(c.camera.image_url);
  if (est) lm = Math.max(0, (now - live!.at!.getTime()) / 60000) + YT_LAG_MIN;
  return camShow({
    loaded: !!live, failed: !!live?.failed, liveMin: lm, liveEst: est,
    night, stuck: !!opts?.stuck, savedMin: c.frame?.url ? minSince(savedAt, now) : null, sunDownMin, lowSunMin, savedClock,
    // the camera prints its own clock (solver-actions has_clock, from the labeller's camera_time_text)
    printsClock: opts?.printsClock ?? !!(c.frame as any)?.has_clock,
  });
}

// Live view: the camera's picture now, reloaded every 30 s while open. The new
// picture is downloaded first and swapped in, so it doesn't blink. Templated
// archives (TetonCam) ask the server for their newest file each time.
// It only downloads while it can be seen: never with the screen covered by another one, or
// with the app in the background (Phil, 1 Nov 2026: no downloading in the background).
// paused: stop downloading but keep the last picture (Feeds pauses cameras scrolled off screen).
export function useLive(camera: CameraFrame['camera'] | undefined, on: boolean, everyMs = LIVE_REFRESH_MS, paused = false) {
  const [state, setState] = useState<{ uri: string; at: Date; picture: string | null; failed: boolean } | null>(null);
  const focused = useIsFocused();
  const [active, setActive] = useState(AppState.currentState === 'active');
  useEffect(() => {
    const sub = AppState.addEventListener('change', s => setActive(s === 'active'));
    return () => sub.remove();
  }, []);
  const run = on && focused && active && !paused;
  useEffect(() => {
    if (!run || !camera) { if (!on || !camera) setState(null); return; }
    let alive = true;
    const load = async () => {
      let url = camera.live_url ?? camera.image_url;
      let picture = camera.live_time ?? null;
      // Templated archives and Roundshot panoramas: the address of the newest picture changes,
      // so ask for it each time (3 Nov 2026: a resolved Roundshot address is one fixed picture,
      // and reloading it kept showing that picture as "live").
      if (camera.image_url.includes('{') || /roundshot\.com\/cams\//.test(camera.image_url)) {
        try {
          const r = await solverAction<{ cameras: CameraFrame[] }>({ action: 'frames', camera: camera.code });
          const c = r.cameras[0]?.camera;
          if (c?.live_url) { url = c.live_url; picture = c.live_time ?? null; }
        } catch { /* keep the last address */ }
      }
      // A newer file than the server's, when there is one (templated archives only).
      const tries: { url: string; time: string | null }[] = [];
      if (camera.image_url.includes('{') && camera.tz) {
        // Only names newer than the server's (it waits 10 min): at 2:41 the server already gives
        // 2:30, and trying 2:15 first showed a picture older than the server's (3 Nov 2026).
        const step = 15 * 60_000;
        const serverAt = Math.floor((Date.now() - 10 * 60_000) / step) * step;
        for (const c of templateSlots(camera.image_url, camera.tz)) if (c.at > serverAt && c.url !== url) tries.push(c);
      }
      tries.push({ url, time: picture });
      let uri = '';
      let ok = false;
      for (const t of tries) {
        uri = `${t.url}${t.url.includes('?') ? '&' : '?'}t=${Date.now()}`;
        try { ok = await Image.prefetch(uri); } catch { ok = false; }
        if (ok) { picture = t.time; break; }
      }
      if (!alive) return;
      setState(prev => ok || !prev ? { uri, at: new Date(), picture, failed: !ok } : { ...prev, failed: true });
    };
    load();
    const id = setInterval(load, everyMs);
    return () => { alive = false; clearInterval(id); };
  }, [run, camera?.code, everyMs]);
  return state;
}

// Full-size frame with Live (straight from the camera now) and labels.
// status: the Feeds page's word on this camera (its picture's source time, stuck), so the big picture says the same (R3-6).
// fromStop: the distance is from the trip's nearest stop (the Planner overview), named (sweep 2, C-13); else "km away".
export function FrameModal({ item, onClose, status, fromStop }: { item: CameraFrame | null; onClose: () => void; status?: { status: string; sourceIso: string | null } | null; fromStop?: boolean }) {
  const [live, setLive] = useState(false);
  const liveView = useLive(item?.camera, live);
  const now = useNow();
  if (!item) return null;
  const { camera, frame } = item;
  const uri = live ? liveView?.uri : frame?.url ?? undefined;
  // Live was asked for: show the camera's picture as it is, with its own age (no saved stand-in).
  const lv = live ? showFor({ camera, frame: null }, liveView, now, { printsClock: !!(frame as any)?.has_clock, sourceIso: status?.sourceIso ?? null, stuck: status?.status === 'frozen' }) : null;
  const savedMin = frame ? minSince(frame.taken_at ?? frame.captured_at, now) : null;
  const liveMeta = !lv ? '' : lv.badge === 'loading' ? 'loading live' : lv.line.charAt(0).toLowerCase() + lv.line.slice(1);
  return (
    <Modal visible transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.modalBg}>
        <View style={styles.modalCard}>
          <View style={styles.modalHead}>
            <View style={{ flex: 1 }}>
              <Text style={styles.camName}>{camera.name}</Text>
              <Text style={styles.camMeta}>
                {[camera.island, camera.distance_km != null ? (fromStop ? distFrom(camera) : `${camera.distance_km} km away`) : null,
                  live ? liveMeta : savedMin != null ? `saved picture ${oldText(savedMin)}` : 'no frame'].filter(Boolean).join(' · ')}
              </Text>
            </View>
            <TouchableOpacity onPress={onClose} accessibilityLabel="Close" style={styles.closeBtn}>
              <Ionicons name="close" size={22} color={colors.textPrimary} />
            </TouchableOpacity>
          </View>
          {uri ? <Image source={{ uri }} style={styles.bigImage} resizeMode="contain" /> : <View style={styles.bigImage} />}
          <View style={styles.modalRow}>
            <Text style={styles.summary}>{live ? (lv && lv.badge !== 'loading' && lv.badge !== 'off' ? `${lv.line} · refreshes every 30 s` : 'Live view, refreshes every 30 s')
              : frameSummary(frame)}</Text>
            <TouchableOpacity onPress={() => setLive(v => !v)} style={styles.liveBtn}>
              <Ionicons name={live ? 'time-outline' : 'radio-outline'} size={14} color={colors.accent} />
              <Text style={styles.liveText}>{live ? 'Saved frame' : 'Live'}</Text>
            </TouchableOpacity>
          </View>
          {!live && frame?.label_note ? <Text style={styles.note}>{frame.label_note}</Text> : null}
          {!live && frame ? (
            <>
              <Text style={styles.ask}>What do you see?</Text>
              <LabelButtons frameId={frame.id} value={frame.phil_label} onChange={v => { frame.phil_label = v; }} />
            </>
          ) : null}
        </View>
      </View>
    </Modal>
  );
}

// "0.2 km from Snake River Overlook" (sweep 2, C-13: the tile said "0.2 km" from nothing); "from a stop" until the server
// names the stop.
export const distFrom = (c: CameraFrame['camera']) => `${c.distance_km} km from ${c.near_stop ? shortStop(c.near_stop) : 'a stop'}`;

// Small thumbnail tile: image, camera, time, label.
// status / uri (round 13, N5-4: the Planner overview said Kelly "6 h 36 min old" while Feeds said "Night there · live picture
// 6 min old"): the camera's status in Feeds' own words (showFor) and the picture it is about, from the caller.
// reading (round 14, N6-7): the words under the picture when the caller shows a live picture (tileReading: which saved
// picture the reading is from); undefined = the saved frame's own reading.
export function FrameTile({ item, onPress, wide, status, uri, reading }: { item: CameraFrame; onPress: () => void; wide?: boolean; status?: string | null; uri?: string | null; reading?: string | null }) {
  const { camera, frame } = item;
  const pic = uri ?? frame?.url ?? null;
  const read = reading !== undefined ? reading : `${frameSummary(frame)}${frame?.phil_label ? ' · you ✓' : ''}`;
  return (
    <TouchableOpacity onPress={onPress} activeOpacity={0.85} style={[styles.tile, wide && styles.tileWide]}>
      {pic ? <Image source={{ uri: pic }} style={[styles.tileImage, wide && styles.tileImageWide]} />
        : <View style={[styles.tileImage, wide && styles.tileImageWide, styles.empty]}><ActivityIndicator color={colors.textTertiary} /></View>}
      <Text style={styles.tileName} numberOfLines={1}>{camera.name}</Text>
      <Text style={styles.tileMeta} numberOfLines={2}>
        {camera.distance_km != null ? `${distFrom(camera)} · ` : ''}{status ?? (frame ? oldText(minSince(frame.taken_at ?? frame.captured_at, Date.now()) ?? 0) : '—')}
      </Text>
      {read ? <Text style={styles.tileLabel} numberOfLines={2}>{read}</Text> : null}
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  labelRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  labelBtn: {
    minHeight: 36, paddingHorizontal: 12, justifyContent: 'center',
    borderRadius: radius.full, borderWidth: 1, borderColor: colors.border,
  },
  labelBtnOn: { backgroundColor: colors.accent, borderColor: colors.accent },
  labelText: { fontSize: 12, color: colors.textPrimary },
  labelTextOn: { color: colors.textInverse, fontWeight: '700' },

  modalBg: { flex: 1, backgroundColor: 'rgba(0,0,0,0.92)', justifyContent: 'center', padding: spacing.lg },
  modalCard: { backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.md },
  modalHead: { flexDirection: 'row', alignItems: 'flex-start', gap: spacing.sm },
  closeBtn: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center', marginTop: -10, marginRight: -10 },
  camName: { ...typography.headlineMedium },
  camMeta: { fontSize: 12, color: colors.textSecondary, marginTop: 2 },
  bigImage: { width: '100%', aspectRatio: 16 / 9, backgroundColor: '#000', borderRadius: radius.sm },
  modalRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  summary: { flex: 1, fontSize: 13, color: colors.textPrimary, fontWeight: '600' },
  liveBtn: {
    flexDirection: 'row', alignItems: 'center', gap: 4, minHeight: 32, paddingHorizontal: 10,
    borderRadius: radius.full, borderWidth: 1, borderColor: colors.border,
  },
  liveText: { fontSize: 12, color: colors.accent, fontWeight: '600' },
  note: { fontSize: 12, color: colors.textSecondary, lineHeight: 17 },
  ask: { ...typography.labelMedium, color: colors.textSecondary },

  tile: { width: 150, gap: 3 },
  tileWide: { flex: 1, width: undefined },
  tileImage: { width: 150, height: 84, borderRadius: radius.sm, backgroundColor: colors.surfaceElevated },
  tileImageWide: { width: '100%', height: undefined, aspectRatio: 16 / 9 },
  empty: { alignItems: 'center', justifyContent: 'center' },
  tileName: { fontSize: 12, fontWeight: '600', color: colors.textPrimary },
  tileMeta: { fontSize: 11, color: colors.textTertiary },
  tileLabel: { fontSize: 11, color: colors.textSecondary },
});
