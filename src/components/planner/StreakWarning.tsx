import React, { useState } from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Modal } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { colors, spacing, radius } from '../../theme';
import { clockAt } from '../../services/planner';
import { STREAK_SHEET, StreakShown, streakLine, streakSeen } from '../../services/streakPure';

// "Streak on the range" (TEST app, Phil 17 Dec 2026, backlog #49): one amber line on today's day card and today's stop
// cards while the cameras see the peaks out over a band of cloud below the tops. A tap opens one short sheet. Display
// only: T's number is shown as it is.
export function StreakLine({ streak, tz, small }: { streak: StreakShown; tz?: string | null; small?: boolean }) {
  const [open, setOpen] = useState(false);
  const insets = useSafeAreaInsets();
  const clock = (iso: string) => clockAt(new Date(iso), tz);
  const text = streakLine(streak, clock);
  return (
    <>
      <TouchableOpacity onPress={() => setOpen(true)} style={small ? styles.rowSmall : styles.row} activeOpacity={0.8}
        hitSlop={small ? { top: 6, bottom: 6 } : undefined} accessibilityRole="button" accessibilityLabel={text}>
        <Text style={small ? styles.textSmall : styles.text} numberOfLines={1}>⚠ {text} ›</Text>
      </TouchableOpacity>
      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <TouchableOpacity style={styles.dim} activeOpacity={1} onPress={() => setOpen(false)} accessibilityLabel="Close the streak note" />
        <View style={[styles.sheet, { paddingBottom: spacing.lg + insets.bottom }]}>
          <Text style={styles.title} accessibilityRole="header">Streak on the range</Text>
          <Text style={styles.body} accessibilityLabel={STREAK_SHEET}>{STREAK_SHEET}</Text>
          <Text style={styles.seen} accessibilityLabel={streakSeen(streak, clock)}>{streakSeen(streak, clock)}</Text>
          <TouchableOpacity style={styles.btn} onPress={() => setOpen(false)} accessibilityRole="button" accessibilityLabel="Close">
            <Text style={styles.btnText}>Close</Text>
          </TouchableOpacity>
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  // the look of the day card's other warning row ("Not in T's week")
  row: { backgroundColor: '#1a160b', borderWidth: 1, borderColor: '#3a2f12', borderRadius: 9, paddingHorizontal: 9, paddingVertical: 6 },
  text: { fontSize: 11, color: '#e9d39a' },
  rowSmall: { alignSelf: 'flex-start', marginTop: 2 },
  textSmall: { fontSize: 11, color: '#e0b34a', fontWeight: '600' },
  dim: { flex: 1, backgroundColor: 'rgba(0,0,0,0.55)' },
  sheet: { backgroundColor: '#141414', borderTopLeftRadius: 14, borderTopRightRadius: 14, borderTopWidth: StyleSheet.hairlineWidth, borderColor: '#333333', padding: spacing.lg, gap: spacing.sm },
  title: { fontSize: 16, fontWeight: '700', color: colors.textPrimary },
  body: { fontSize: 14, color: colors.textPrimary, lineHeight: 20 },
  seen: { fontSize: 12, color: colors.textSecondary },
  btn: { minHeight: 44, alignItems: 'center', justifyContent: 'center', borderRadius: radius.sm, borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border, marginTop: spacing.xs },
  btnText: { fontSize: 14, color: colors.textPrimary },
});
