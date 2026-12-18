import React, { useState } from 'react';
import { shotLabel } from '../sun/sunStyle';
import { View, Text, StyleSheet, TouchableOpacity, ActivityIndicator } from 'react-native';
import { colors, spacing, radius } from '../../theme';
import {
  Light, LIGHT_CHOICES, ShotStatus, StopSettings, TIER_CHOICES,
  markShot, saveStopSettings,
} from '../../services/planner';
import { useStopSettings } from '../../services/stopSettingsStore';
import { useTripStore } from '../../store/tripStore';
import { forgetTiers } from './DayPlannerHints';
import { numberRepeats } from '../../services/stopPagePure';

const STATES: { key: ShotStatus; text: string }[] = [
  // Phil's words (1 Nov 2026). Missed it = still a must-do, at full value; go back for better =
  // T returns only when a clearly better shot than the one you have is likely; nailed it = done.
  { key: null, text: 'Missed it' },
  { key: 'got', text: 'Go back for better' },
  { key: 'nailed', text: 'Nailed it' },
];
const STATUS_TEXT: Record<string, string> = { got: 'go back for better', nailed: 'nailed it' };

// One line for a stop's planner settings: "front, side light · fog good · go back for better".
export function settingsSummary(s: Pick<StopSettings, 'light_wanted' | 'fog_wanted' | 'needs_peaks' | 'shot_status'> | null): string {
  if (!s) return '';
  const lights = (s.light_wanted ?? []).join(', ');
  return [lights ? `${lights} light` : null, s.fog_wanted ? 'fog good' : null, s.needs_peaks === false ? 'fine under cloud' : null, s.shot_status ? STATUS_TEXT[s.shot_status] : null]
    .filter(Boolean).join(' · ');
}

// Tier, light, fog, starred shot and got/nailed for one stop. Every tap
// saves straight away as Phil's own setting (source 'phil'); "Keep as is"
// confirms Claude's guess unchanged. onChange reports each saved setting.
export default function SettingsEditor({ stopId, initial, onChange, markAt, tripId: tripIdProp }: {
  stopId: string; initial?: StopSettings | null; onChange?: (s: StopSettings) => void;
  // when a mark tapped here was earned: the visit's start on a day already over (cardWeather pastVisitAt), else now
  markAt?: string | null;
  // the trip whose saved settings stand in with no signal (default: the trip on screen)
  tripId?: string | null;
}) {
  const openTrip = useTripStore(s => s.currentTripId);
  // the server's answer, else the phone's copy with no signal (offline bug, Dec 2026); `initial` until either comes
  const read = useStopSettings(stopId, tripIdProp ?? openTrip ?? null);
  const setting: StopSettings | null = read.known ? read.setting : initial ?? null;
  const shots = read.shots;
  const offline = read.offline;
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const apply = (s: StopSettings) => { read.setSetting(s); onChange?.(s); };
  const run = async (fn: () => Promise<StopSettings | null>) => {
    setSaving(true); setError(null);
    try { const s = await fn(); forgetTiers(); if (s) apply(s); }
    catch (e: any) { setError(/network|fetch/i.test(String(e?.message)) ? 'No connection. Try again when you have signal.' : String(e?.message ?? e)); }
    setSaving(false);
  };
  const save = (patch: Parameters<typeof saveStopSettings>[1]) => run(() => saveStopSettings(stopId, patch));
  const chooseShot = (s: ShotStatus) => {
    if (s === (setting?.shot_status ?? null)) return;
    run(async () => { await markShot(stopId, s, markAt ?? null); return setting ? { ...setting, shot_status: s } : null; });
  };
  const toggleLight = (l: Light) => {
    const cur = setting?.light_wanted ?? [];
    const next = cur.includes(l) ? cur.filter(x => x !== l) : [...cur, l];
    save({ light_wanted: LIGHT_CHOICES.map(c => c.key).filter(k => next.includes(k)) });
  };

  const tier = setting?.tier ?? null;
  const status = setting?.shot_status ?? null;
  const suggested = setting?.source === 'suggested';

  return (
    <View style={styles.editor}>
      <Field label="Shot">
        {STATES.map(s => <Chip key={String(s.key)} text={s.text} on={status === s.key} disabled={saving} onPress={() => chooseShot(s.key)} />)}
      </Field>
      <Field label="Tier">
        {TIER_CHOICES.map(t => <Chip key={t} text={t} on={tier === t} disabled={saving} onPress={() => save({ tier: tier === t ? null : t })} />)}
      </Field>
      <Field label="Light">
        {LIGHT_CHOICES.map(l => (
          <Chip key={l.key} text={l.text} on={(setting?.light_wanted ?? []).includes(l.key)} disabled={saving} onPress={() => toggleLight(l.key)} />
        ))}
        <Chip text="Fog is good" on={!!setting?.fog_wanted} disabled={saving} onPress={() => save({ fog_wanted: !setting?.fog_wanted })} />
        <Chip text="Fine under cloud" on={setting?.needs_peaks === false} disabled={saving}
          onPress={() => save({ needs_peaks: setting?.needs_peaks === false })} />
      </Field>
      {shots.length > 1 ? (
        <Field label="★ Shot">
          {shots.map((s, i) => {
            const on = (setting?.star_vantage_id ?? shots[0].vantage_id) === s.vantage_id;
            // repeated names numbered (round 12, R4-3)
            const nm = numberRepeats(shots.map(x => `${x.code ? `${x.code} ` : ''}${shotLabel(x.name)}`))[i];  // code first (Phil, 11 Dec 2026)
            return <Chip key={s.vantage_id} text={`${on ? '★ ' : ''}${nm}`} on={on} disabled={saving}
              onPress={() => save({ star_vantage_id: s.vantage_id })} />;
          })}
        </Field>
      ) : null}
      <View style={styles.footer}>
        {saving ? <ActivityIndicator size="small" color={colors.textSecondary} /> : null}
        {offline ? (
          <Text style={[styles.hint, { flex: 1 }]} accessibilityLabel="No signal: these are the settings saved on this phone. Changes need signal.">
            {setting || read.known ? 'No signal: these are the settings saved on this phone. Changes need signal.' : 'No signal: this stop\'s settings are not saved on this phone yet.'}
          </Text>
        ) : !setting && !read.known ? null : suggested ? (
          <>
            <Text style={[styles.hint, { flex: 1 }]}>Claude's guess. Change anything, or keep it as it is.</Text>
            <Chip text="Keep as is" on={false} disabled={saving} onPress={() => save({})} />
          </>
        ) : setting ? <Text style={[styles.hint, { flex: 1 }]}>Your settings. Plans use them from the next run.</Text>
          : <Text style={[styles.hint, { flex: 1 }]}>Not rated: pick a tier to have the planner consider it.</Text>}
      </View>
      {error ? <Text style={styles.error}>{error}</Text> : null}
    </View>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <View style={styles.field}>
      <Text style={styles.fieldLabel}>{label}</Text>
      <View style={styles.chips}>{children}</View>
    </View>
  );
}

export function Chip({ text, on, disabled, onPress }: { text: string; on: boolean; disabled?: boolean; onPress: () => void }) {
  return (
    <TouchableOpacity onPress={onPress} disabled={disabled} style={[styles.chip, on && styles.chipOn]}
      accessibilityRole="button" accessibilityState={{ selected: on, disabled }}>
      <Text style={[styles.chipText, on && styles.chipTextOn]}>{text}</Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  editor: { gap: spacing.sm, paddingBottom: spacing.xs },
  field: { flexDirection: 'row', alignItems: 'flex-start', gap: spacing.sm },
  fieldLabel: { width: 48, fontSize: 12, color: colors.textSecondary, paddingTop: 8 },
  chips: { flex: 1, flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  chip: {
    minHeight: 32, paddingHorizontal: 10, justifyContent: 'center',
    borderRadius: radius.full, borderWidth: 1, borderColor: colors.border,
  },
  chipOn: { backgroundColor: colors.accent, borderColor: colors.accent },
  chipText: { fontSize: 12, color: colors.textPrimary },
  chipTextOn: { color: colors.textInverse, fontWeight: '700' },
  footer: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  hint: { fontSize: 12, color: colors.textTertiary },
  error: { fontSize: 12, color: '#e74c3c' },
});
