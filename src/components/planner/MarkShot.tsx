import React, { useEffect, useRef, useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Modal, Pressable, useWindowDimensions } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { colors, radius } from '../../theme';
import { markShot, ShotStatus } from '../../services/planner';
import { forgetTiers } from './DayPlannerHints';
import { shortStop } from '../../services/dayOrder';
import { replanFromNow } from '../../services/replanFromNow';

// Hold a stop card on the day to say how the shot went (Phil, 29 Nov 2026: "Need to make it easier/quicker for me to say
// if I got a shot. Maybe hold down the stop on the day card"; then "make it pop up like holding down a message to react"):
// a small bubble of three choices pops up where the finger is, the card shows the mark, and a note at the bottom offers
// Re-plan now and Undo. Same three words as the stop page's
// settings: Nailed it (done for the trip), Got it, go back for better (only a clearly better day), Missed it (still wanted).

// notYet: the stop's time has not come ("tomorrow at 7:15 AM"): the bubble says so and offers no marks (T12, 1 Dec 2026).
// visits: how many visits of the place the trip has; a mark is per place (it follows to every visit), so with 2 or more the
// bubble says so (sweep 2, A-8: Thu held Snake River at 7:05 and 9:45 AM and the bubble did not say which).
// at: when the shot was taken, for a row of a day already over (its visit's start, cardWeather pastVisitAt); null = now
export type MarkTarget = { stopId: string; name: string; status: ShotStatus; x: number; y: number; notYet?: string | null; visits?: number; at?: string | null };
type Done = { stopId: string; name: string; status: ShotStatus; prev: ShotStatus; error?: string; at: number; markAt?: string | null };

const CHOICES: { s: ShotStatus; icon: string; text: string; long: string }[] = [
  { s: 'nailed', icon: '🎯', text: 'Nailed', long: 'Nailed it' },
  { s: 'got', icon: '🔁', text: 'Go back', long: 'Got it, go back for better' },
  { s: null, icon: '✕', text: 'Missed', long: 'Missed it' },
];
const BUBBLE_W = 268, BUBBLE_H = 122;   // room for a name on two lines (T18)
const said = (s: ShotStatus) => (s === 'nailed' ? 'Nailed it.' : s === 'got' ? 'Go back for better.' : 'Missed it.');
const meant = (s: ShotStatus) => (s === 'nailed' ? 'T takes it off the rest of the trip.'
  : s === 'got' ? 'T only goes back on a clearly better day.' : 'T still wants it.');

export function MarkShotLayer({ tripId, tripTitle, target, onClose }: {
  tripId: string; tripTitle?: string; target: MarkTarget | null; onClose: () => void;
}) {
  const insets = useSafeAreaInsets();
  const win = useWindowDimensions();
  const [done, setDone] = useState<Done | null>(null);
  const [busy, setBusy] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);
  const show = (d: Done) => {
    setDone(d);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setDone(x => (x && x.at === d.at ? null : x)), 12_000);
  };
  const save = async (stopId: string, name: string, s: ShotStatus, prev: ShotStatus, markAt?: string | null) => {
    setBusy(true);
    try {
      await markShot(stopId, s, markAt ?? null);
      forgetTiers();   // cards and T's numbers read the marks again
      show({ stopId, name, status: s, prev, at: Date.now(), markAt });
    } catch {
      show({ stopId, name, status: s, prev, at: Date.now(), markAt, error: "Not saved: no connection. Try again." });
    } finally { setBusy(false); }
  };
  const choose = (s: ShotStatus) => {
    if (!target) return;
    const t = target;
    onClose();
    if (s === t.status) return;
    save(t.stopId, t.name, s, t.status, t.at ?? null);
  };
  return (
    <>
      <Modal visible={!!target} transparent animationType="fade" onRequestClose={onClose}>
        <Pressable style={st.shade} onPress={onClose} accessibilityLabel="Close" />
        {target ? (() => {
          // Above the finger, kept on screen; below it when the finger is near the top.
          const left = Math.min(Math.max(12, target.x - BUBBLE_W / 2), win.width - BUBBLE_W - 12);
          const many = (target.visits ?? 1) > 1;
          const h = BUBBLE_H + (many ? 16 : 0);
          const top = target.y - h - 24 > insets.top + 8 ? target.y - h - 24 : target.y + 24;
          // The bubble names the stop (T12): "How did Cunningham Cabin go?". A stop not marked yet has nothing lit
          // (Missed was lit before: no mark and Missed it are both stored as none).
          if (target.notYet) return (
            <View style={[st.bubble, st.bubbleNote, { left, top }]} accessibilityLabel={`${target.name} has not happened yet`}>
              <Text style={st.name} numberOfLines={2}>{shortStop(target.name)}</Text>
              <Text style={st.note}>Not happened yet: {target.notYet}. Hold it again after.</Text>
            </View>
          );
          return (
            <View style={[st.bubble, { left, top }]} accessibilityLabel={`How did ${target.name} go?${many ? ` Same mark on all ${target.visits} visits` : ''}`}>
              {/* the place's short name, on up to two lines (T18, round 5: "How did T.A. Moulton Barn, John Moulton …") */}
              <Text style={st.name} numberOfLines={2}>How did {shortStop(target.name)} go?</Text>
              {many ? <Text style={st.every} numberOfLines={1}>Same mark on all {target.visits} visits</Text> : null}
              <View style={st.opts}>
                {CHOICES.map(c => {
                  const on = target.status != null && target.status === c.s;
                  return (
                    <TouchableOpacity key={c.text} style={[st.opt, on && st.optOn]} onPress={() => choose(c.s)}
                      accessibilityRole="button" accessibilityLabel={`${c.long}${on ? ', now' : ''}`} activeOpacity={0.7}>
                      <Text style={st.optIcon}>{c.icon}</Text>
                      <Text style={[st.optText, on && { color: colors.signalOk }]}>{c.text}</Text>
                    </TouchableOpacity>
                  );
                })}
              </View>
            </View>
          );
        })() : null}
      </Modal>
      {done ? (
        <View style={[st.toast, done.error && st.toastErr, { bottom: 16 + insets.bottom }]} accessibilityLiveRegion="polite">
          <Text style={st.toastText}>
            {done.error ? done.error : <><Text style={st.toastHead}>{said(done.status)}</Text> {meant(done.status)}</>}
          </Text>
          {!done.error ? (
            <View style={st.toastBtns}>
              <TouchableOpacity onPress={() => { setDone(null); replanFromNow(tripId, tripTitle).catch(() => {}); }}
                accessibilityRole="button" accessibilityLabel="Re-plan now" disabled={busy}>
                <Text style={st.link}>Re-plan now</Text>
              </TouchableOpacity>
              <TouchableOpacity onPress={() => { const d = done; setDone(null); save(d.stopId, d.name, d.prev, d.status, d.markAt ?? null); }}
                accessibilityRole="button" accessibilityLabel="Undo" disabled={busy}>
                <Text style={st.link}>Undo</Text>
              </TouchableOpacity>
            </View>
          ) : null}
        </View>
      ) : null}
    </>
  );
}

// The mark on a stop card ("NAILED ✓" / "GO BACK FOR BETTER"), and "MISSED" for a stop the end-of-day review marked as
// missed (Phil, 6 Dec 2026: the stop itself stores no mark for a miss, the day's review does).
export function MarkPill({ status }: { status: ShotStatus | 'missed' }) {
  if (!status) return null;
  if (status === 'missed') {
    return (
      <View style={[st.pill, st.pillR]} accessibilityLabel="Missed">
        <Text style={[st.pillText, { color: MISSED_RED }]}>MISSED</Text>
      </View>
    );
  }
  const nailed = status === 'nailed';
  return (
    <View style={[st.pill, nailed ? st.pillG : st.pillY]} accessibilityLabel={nailed ? 'Nailed' : 'Go back for better'}>
      <Text style={[st.pillText, { color: nailed ? colors.signalOk : '#d9b45a' }]}>{nailed ? 'NAILED ✓' : 'GO BACK FOR BETTER'}</Text>
    </View>
  );
}
export const MISSED_RED = '#d98080';

const st = StyleSheet.create({
  shade: { flex: 1, backgroundColor: 'rgba(0,0,0,0.45)' },
  bubble: { position: 'absolute', width: BUBBLE_W, backgroundColor: '#1e1e1e', borderRadius: 24,
            borderWidth: 1, borderColor: '#333', paddingHorizontal: 10, paddingTop: 8, paddingBottom: 4, alignItems: 'center',
            shadowColor: '#000', shadowOpacity: 0.6, shadowRadius: 12, elevation: 12 },
  bubbleNote: { paddingBottom: 10, alignItems: 'flex-start' },
  opts: { flexDirection: 'row', alignSelf: 'stretch', justifyContent: 'space-around' },
  name: { fontSize: 12, fontWeight: '700', color: colors.textPrimary, maxWidth: BUBBLE_W - 24 },
  note: { fontSize: 12, color: colors.textSecondary, marginTop: 4, lineHeight: 17 },
  every: { fontSize: 11, color: colors.textSecondary, marginTop: 1 },
  opt: { width: 74, height: 64, borderRadius: 32, alignItems: 'center', justifyContent: 'center' },
  optOn: { backgroundColor: 'rgba(90,170,122,0.18)' },
  optIcon: { fontSize: 26, color: colors.textPrimary },
  optText: { fontSize: 11, color: colors.textSecondary, marginTop: 2 },
  toast: { position: 'absolute', left: 16, right: 16, backgroundColor: '#1d3a2a', borderRadius: radius.md, paddingVertical: 12, paddingHorizontal: 14, gap: 8 },
  toastErr: { backgroundColor: '#3a1d1d' },
  toastText: { color: '#cfe', fontSize: 14 },
  toastHead: { color: colors.signalOk, fontWeight: '700' },
  toastBtns: { flexDirection: 'row', gap: 22 },
  link: { color: colors.textPrimary, fontSize: 15, fontWeight: '600', textDecorationLine: 'underline' },
  pill: { alignSelf: 'flex-start', borderRadius: 6, paddingHorizontal: 8, paddingVertical: 3, marginTop: 4 },
  pillG: { backgroundColor: '#1d3a2a' },
  pillY: { backgroundColor: '#3a321d' },
  pillR: { backgroundColor: '#2a1616' },
  pillText: { fontSize: 11, fontWeight: '700', letterSpacing: 1 },
});
