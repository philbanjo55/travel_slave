import React, { useEffect, useState } from 'react';
import { View, Text, StyleSheet, Switch } from 'react-native';
import { colors, spacing, radius } from '../../theme';
import { Nightly, disableNightly, enableNightly, nightlyState, refreshNightly } from '../../services/plannerNotify';
import { alertWords } from '../../services/alertTime';

// "Tell me when T's new plans are in" for this trip (one trip at a time).
export default function NightlyToggle({ tripId, tripTitle, tripTz }: { tripId: string; tripTitle: string; tripTz?: string | null }) {
  const [state, setState] = useState<Nightly | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Only the trip whose alert is on passes its zone (another trip's zone must not move it).
  useEffect(() => { nightlyState().then(cur => refreshNightly(cur?.tripId === tripId ? tripTitle : undefined, cur?.tripId === tripId ? tripTz : undefined))
    .finally(() => nightlyState().then(setState)); }, [tripId, tripTz]);

  const on = state?.tripId === tripId;
  const toggle = async (v: boolean) => {
    setBusy(true); setError(null);
    try { setError(v ? await enableNightly(tripId, tripTitle, tripTz) : (await disableNightly(), null)); }
    catch (e: any) { setError(String(e?.message ?? e)); }
    setState(await nightlyState());
    setBusy(false);
  };
  return (
    <View style={styles.card}>
      <View style={styles.row}>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>Daily plan alert</Text>
          <Text style={styles.hint}>
            {alertWords(tripTz)}
            {state && !on ? ' On for another trip: switching on moves it here.' : ''}
          </Text>
        </View>
        <Switch value={on} onValueChange={toggle} disabled={busy}
          trackColor={{ true: colors.signalOk, false: colors.border }} thumbColor={colors.textPrimary} />
      </View>
      {error ? <Text style={styles.error}>{error}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: { marginTop: spacing.xl, backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, gap: 4 },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  title: { fontSize: 14, fontWeight: '600', color: colors.textPrimary },
  hint: { fontSize: 12, color: colors.textTertiary, marginTop: 2 },
  error: { fontSize: 12, color: '#e74c3c' },
});
